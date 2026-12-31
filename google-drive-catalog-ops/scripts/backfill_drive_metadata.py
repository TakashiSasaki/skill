#!/usr/bin/python3
"""Strictly GET-only Google Drive API v3 metadata backfill (hashes, versions, descriptions).

Host-independent operational script for Schema v4 DriveCatalog SQLite databases.

Guardrails:
- Uses ONLY GET /drive/v3/files (pageSize=1000, q=trashed=false, supportsAllDrives=false).
- Never downloads file binaries (never calls alt=media) and never mutates Google Drive.
- Keeps OAuth access tokens strictly in memory (GOOGLE_ACCESS_TOKEN or `gcloud auth print-access-token`).
- Never prints, logs, or writes tokens, filenames, folder names, Drive IDs, descriptions, or URLs.
- Reuses canonical hex validation (`inventory._clean_hex`) and additive DDL from `body.sql` / `refresh.sql`.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import closing
from datetime import datetime
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DRIVE_API_BASE = "https://www.googleapis.com/drive/v3"
FIELDS = (
    "nextPageToken,files("
    "id,mimeType,modifiedTime,size,description,"
    "md5Checksum,sha1Checksum,sha256Checksum,headRevisionId,version"
    ")"
)
TOKEN_REFRESH_SEC = 1200.0
MAX_RETRIES = 6
DEFAULT_SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "maintain-drive-catalog" / "scripts"
ALLOWED_EXTENSION_DDL_TABLES = {
    "inventory_hashes",
    "inventory_descriptions",
    "derived_keywords",
    "inventory_versions",
}


def _iso_eq(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return False
    if a == b:
        return True
    try:
        return datetime.fromisoformat(a.replace("Z", "+00:00")) == datetime.fromisoformat(b.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False


def _char_bucket(length: int) -> str:
    if length <= 39:
        return "1-39"
    if length <= 199:
        return "40-199"
    if length <= 999:
        return "200-999"
    return "1000+"


def _extract_idempotent_ddl(sql_path: Path, target_names: set[str]) -> list[str]:
    """Extract CREATE TABLE/INDEX IF NOT EXISTS statements for target tables from canonical SQL."""
    text = sql_path.read_text(encoding="utf-8")
    statements: list[str] = []
    buf: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not buf and (not stripped or stripped.startswith("--")):
            continue
        buf.append(line)
        joined = "\n".join(buf)
        if sqlite3.complete_statement(joined):
            stmt = joined.strip()
            buf.clear()
            upper = " ".join(stmt.upper().split())
            if upper.startswith("CREATE TABLE IF NOT EXISTS ") or upper.startswith("CREATE INDEX IF NOT EXISTS "):
                lower = stmt.lower()
                if any(name in lower for name in target_names):
                    statements.append(stmt)
    return statements


def _ensure_canonical_ddl(db: sqlite3.Connection, scripts_dir: Path) -> None:
    body_sql = scripts_dir / "body.sql"
    refresh_sql = scripts_dir / "refresh.sql"
    stmts = _extract_idempotent_ddl(
        body_sql,
        {"inventory_hashes", "inventory_descriptions", "derived_keywords"},
    )
    if refresh_sql.is_file():
        stmts.extend(_extract_idempotent_ddl(refresh_sql, {"inventory_versions"}))
    if not stmts:
        raise RuntimeError("Canonical additive DDL could not be extracted from scripts-dir")
    for stmt in stmts:
        db.execute(stmt)


class TokenCache:
    """In-memory OAuth access token cache with periodic/401 refresh; never persists or logs tokens."""

    def __init__(self, quota_project: str = "") -> None:
        self._tok = ""
        self._ts = 0.0
        self._quota_project = quota_project.strip()

    @property
    def quota_project(self) -> str:
        return self._quota_project

    def _fetch_gcloud_token(self) -> str:
        try:
            res = subprocess.run(
                ["gcloud", "auth", "print-access-token"],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        except FileNotFoundError:
            raise RuntimeError("GOOGLE_ACCESS_TOKEN is unset and gcloud CLI is not available") from None
        except subprocess.TimeoutExpired:
            raise RuntimeError("gcloud auth print-access-token timed out") from None
        if res.returncode != 0:
            raise RuntimeError(f"gcloud auth print-access-token failed with exit code {res.returncode}") from None
        tok = res.stdout.strip()
        if not tok:
            raise RuntimeError("gcloud auth print-access-token returned empty token")
        return tok

    def get(self, force: bool = False) -> str:
        now = time.monotonic()
        if not force and self._tok and (now - self._ts) < TOKEN_REFRESH_SEC:
            return self._tok
        env_tok = os.environ.get("GOOGLE_ACCESS_TOKEN", "").strip()
        if env_tok and not force:
            self._tok = env_tok
            self._ts = now
            return self._tok
        try:
            self._tok = self._fetch_gcloud_token()
        except RuntimeError:
            if force and env_tok:
                raise RuntimeError("Drive API returned HTTP 401 and gcloud refresh is unavailable") from None
            raise
        self._ts = now
        return self._tok


def _fetch_files_page(tokens: TokenCache, page_token: str | None) -> dict:
    params: dict[str, str] = {
        "pageSize": "1000",
        "q": "trashed=false",
        "supportsAllDrives": "false",
        "fields": FIELDS,
    }
    if page_token:
        params["pageToken"] = page_token
    url = f"{DRIVE_API_BASE}/files?{urllib.parse.urlencode(params)}"
    force_auth = False
    for attempt in range(MAX_RETRIES):
        tok = tokens.get(force=force_auth)
        force_auth = False
        headers = {"Authorization": f"Bearer {tok}"}
        if tokens.quota_project:
            headers["X-Goog-User-Project"] = tokens.quota_project
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as e:
            code = e.code
            if code == 401 and attempt < MAX_RETRIES - 1:
                force_auth = True
                time.sleep(1.0)
                continue
            if code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES - 1:
                time.sleep(min(2.0 * (2**attempt), 32.0))
                continue
            raise RuntimeError(f"Drive API GET /files failed with HTTP {code}") from None
        except urllib.error.URLError as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(min(2.0 * (2**attempt), 32.0))
                continue
            raise RuntimeError(f"Drive API GET /files network error: {type(e).__name__}") from None
    raise RuntimeError("Drive API GET /files exhausted retries")


def _load_lookup_maps(
    body_store,
    db_path: Path,
) -> tuple[dict[str, tuple[int, str | None]], dict[str, str | None]]:
    with closing(body_store.connect(db_path, readonly=True)) as db:
        ver = db.execute("PRAGMA user_version").fetchone()[0]
        if ver != 4:
            raise RuntimeError(f"Expected Schema v4 database (PRAGMA user_version=4), got {ver}")
        files_map: dict[str, tuple[int, str | None]] = {}
        for row in db.execute(
            "SELECT file_key, drive_file_id, modified_utc FROM files WHERE drive_file_id IS NOT NULL"
        ):
            files_map[row["drive_file_id"]] = (int(row["file_key"]), row["modified_utc"])
        folders_map: dict[str, str | None] = {}
        for row in db.execute("SELECT folder_id, modified_utc FROM folders"):
            folders_map[row["folder_id"]] = row["modified_utc"]
    return files_map, folders_map


def _compute_post_stats_from_db(body_store, db_path: Path) -> tuple[dict[str, int], dict[str, int]]:
    with closing(body_store.connect(db_path, readonly=True)) as db:
        row = db.execute(
            """
            SELECT
              SUM(CASE WHEN lower(ih.sha256) = lower(cr.sha256) THEN 1 ELSE 0 END) AS match_count,
              SUM(CASE WHEN lower(ih.sha256) <> lower(cr.sha256) THEN 1 ELSE 0 END) AS mismatch_count
            FROM inventory_hashes ih
            JOIN files f ON f.file_key = ih.file_key
            JOIN content_sources cs ON cs.file_key = ih.file_key
            JOIN content_records cr ON cr.record_id = cs.record_id AND cr.file_key = cs.file_key
            WHERE ih.sha256 IS NOT NULL
              AND cr.sha256 IS NOT NULL
              AND length(cr.sha256) = 64
              AND cr.source_modified = f.modified_utc
            """
        ).fetchone()
        crosscheck = {
            "compared": int((row["match_count"] or 0) + (row["mismatch_count"] or 0)),
            "match": int(row["match_count"] or 0),
            "mismatch": int(row["mismatch_count"] or 0),
        }

        dup_row = db.execute(
            """
            SELECT
              COUNT(*) AS dup_sha256_groups,
              COALESCE(SUM(cnt), 0) AS dup_files_total,
              COALESCE(SUM(cnt - 1), 0) AS dup_extra_files,
              COALESCE(SUM(total_bytes - max_bytes), 0) AS dup_reclaimable_bytes
            FROM (
              SELECT
                ih.sha256,
                COUNT(*) AS cnt,
                SUM(COALESCE(f.size_bytes, 0)) AS total_bytes,
                MAX(COALESCE(f.size_bytes, 0)) AS max_bytes
              FROM inventory_hashes ih
              JOIN files f ON f.file_key = ih.file_key
              WHERE ih.sha256 IS NOT NULL
              GROUP BY ih.sha256
              HAVING COUNT(*) > 1
            )
            """
        ).fetchone()
        dup_stats = {
            "dup_sha256_groups": int(dup_row["dup_sha256_groups"] or 0),
            "dup_files_total": int(dup_row["dup_files_total"] or 0),
            "dup_extra_files": int(dup_row["dup_extra_files"] or 0),
            "dup_reclaimable_bytes": int(dup_row["dup_reclaimable_bytes"] or 0),
        }
    return crosscheck, dup_stats


def _compute_dryrun_stats(
    body_store,
    db_path: Path,
    hash_rows: list[tuple[int, str | None, str | None, str | None, str | None, str]],
) -> tuple[dict[str, int], dict[str, int]]:
    sha_by_key = {r[0]: r[3] for r in hash_rows if r[3] is not None}
    match_count = 0
    mismatch_count = 0
    dup_groups: dict[str, list[int]] = defaultdict(list)

    with closing(body_store.connect(db_path, readonly=True)) as db:
        for row in db.execute(
            """
            SELECT f.file_key, f.size_bytes, cr.sha256 AS local_sha256
            FROM files f
            LEFT JOIN content_sources cs ON cs.file_key = f.file_key
            LEFT JOIN content_records cr ON cr.record_id = cs.record_id
              AND cr.file_key = cs.file_key
              AND cr.source_modified = f.modified_utc
              AND cr.sha256 IS NOT NULL
              AND length(cr.sha256) = 64
            """
        ):
            fk = int(row["file_key"])
            drive_sha = sha_by_key.get(fk)
            if drive_sha is None:
                continue
            dup_groups[drive_sha].append(int(row["size_bytes"] or 0))
            local_sha = row["local_sha256"]
            if local_sha is not None:
                if drive_sha.lower() == str(local_sha).lower():
                    match_count += 1
                else:
                    mismatch_count += 1

    crosscheck = {
        "compared": match_count + mismatch_count,
        "match": match_count,
        "mismatch": mismatch_count,
    }
    groups = 0
    files_total = 0
    extra_files = 0
    reclaimable = 0
    for sizes in dup_groups.values():
        if len(sizes) > 1:
            groups += 1
            files_total += len(sizes)
            extra_files += len(sizes) - 1
            reclaimable += sum(sizes) - max(sizes)
    dup_stats = {
        "dup_sha256_groups": groups,
        "dup_files_total": files_total,
        "dup_extra_files": extra_files,
        "dup_reclaimable_bytes": reclaimable,
    }
    return crosscheck, dup_stats


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Strictly GET-only Google Drive API v3 metadata backfill for Schema v4 "
            "DriveCatalog SQLite databases (inventory_hashes, inventory_versions, inventory_descriptions)."
        )
    )
    parser.add_argument("--db", required=True, type=Path, help="Path to Schema v4 SQLite catalog database")
    parser.add_argument(
        "--scripts-dir",
        type=Path,
        default=DEFAULT_SCRIPTS_DIR,
        help="Path to maintain-drive-catalog/scripts directory (default: sibling maintain-drive-catalog/scripts)",
    )
    parser.add_argument("--run", required=True, help="Ingestion run ID (e.g. v4-metadata-backfill-01)")
    parser.add_argument("--out", required=True, type=Path, help="Path to aggregate zero-PII summary JSON (0600)")
    parser.add_argument(
        "--require-mount",
        type=Path,
        default=None,
        help="Optional mountpoint path verified via `mountpoint -q` (fail closed if unmounted)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Preview without writing to SQLite (default)")
    mode.add_argument("--apply", action="store_true", help="Commit metadata backfill to SQLite")
    parser.add_argument("--max-pages", type=int, default=0, help="Stop after N API pages (0 = all pages)")
    parser.add_argument(
        "--quota-project",
        default="",
        help="Optional Google Cloud quota project header (falls back to GOOGLE_CLOUD_QUOTA_PROJECT env var)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    os.umask(0o077)
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.max_pages < 0:
        raise ValueError("--max-pages must be >= 0")

    if args.require_mount is not None:
        res = subprocess.run(["mountpoint", "-q", str(args.require_mount)], check=False)
        if res.returncode != 0:
            raise RuntimeError("Required mount point is not mounted; failing closed")

    scripts_dir = args.scripts_dir.resolve()
    if not (scripts_dir / "inventory.py").is_file() or not (scripts_dir / "body.sql").is_file():
        raise RuntimeError("Invalid --scripts-dir: expected inventory.py and body.sql")

    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    import body_store  # noqa: E402
    import inventory  # noqa: E402

    apply_mode = bool(args.apply)
    quota_project = args.quota_project.strip() or os.environ.get("GOOGLE_CLOUD_QUOTA_PROJECT", "").strip()
    observed_utc = body_store.stamp()
    files_map, folders_map = _load_lookup_maps(body_store, args.db)

    hash_rows: list[tuple[int, str | None, str | None, str | None, str | None, str]] = []
    version_rows: list[tuple[int, str | None, str | None, str | None]] = []
    desc_rows: list[tuple[str, str, int | None, str | None, str, str | None, str]] = []

    counts = {
        "pages": 0,
        "drive_items_seen": 0,
        "matched_files": 0,
        "matched_files_time_ok": 0,
        "modified_drift_skipped_files": 0,
        "matched_folders": 0,
        "matched_folders_with_desc": 0,
        "unlisted_new_on_drive": 0,
        "files_with_md5": 0,
        "files_with_sha1": 0,
        "files_with_sha256": 0,
        "files_with_any_hash": 0,
        "files_without_hash": 0,
        "files_with_version": 0,
        "files_with_head_revision": 0,
        "files_with_desc": 0,
    }
    file_desc_buckets = {"1-39": 0, "40-199": 0, "200-999": 0, "1000+": 0}
    folder_desc_buckets = {"1-39": 0, "40-199": 0, "200-999": 0, "1000+": 0}

    tokens = TokenCache(quota_project=quota_project)
    page_token: str | None = None
    t0 = time.monotonic()

    while True:
        data = _fetch_files_page(tokens, page_token)
        counts["pages"] += 1
        items = data.get("files") or []
        counts["drive_items_seen"] += len(items)

        for item in items:
            did = item.get("id")
            if not did:
                continue
            mt = item.get("modifiedTime")
            md5 = inventory._clean_hex(item.get("md5Checksum"), 32, "md5Checksum")
            sha1 = inventory._clean_hex(item.get("sha1Checksum"), 40, "sha1Checksum")
            sha256 = inventory._clean_hex(item.get("sha256Checksum"), 64, "sha256Checksum")

            raw_desc = item.get("description")
            desc: str | None = None
            if isinstance(raw_desc, str) and "\x00" not in raw_desc:
                stripped = raw_desc.strip()
                if stripped:
                    desc = stripped

            raw_ver = item.get("version")
            ver_str = str(raw_ver) if raw_ver is not None and str(raw_ver) != "" else None
            raw_head = item.get("headRevisionId")
            head_str = str(raw_head) if isinstance(raw_head, str) and raw_head else None

            if did in files_map:
                counts["matched_files"] += 1
                file_key, db_mt = files_map[did]
                if not _iso_eq(mt, db_mt):
                    counts["modified_drift_skipped_files"] += 1
                    continue
                counts["matched_files_time_ok"] += 1

                if md5:
                    counts["files_with_md5"] += 1
                if sha1:
                    counts["files_with_sha1"] += 1
                if sha256:
                    counts["files_with_sha256"] += 1

                if md5 or sha1 or sha256:
                    counts["files_with_any_hash"] += 1
                    hash_rows.append((file_key, md5, sha1, sha256, db_mt, observed_utc))
                else:
                    counts["files_without_hash"] += 1

                content_hash = (
                    f"sha256Checksum:{sha256}" if sha256 else
                    f"sha1Checksum:{sha1}" if sha1 else
                    f"md5Checksum:{md5}" if md5 else None
                )
                if ver_str is not None:
                    counts["files_with_version"] += 1
                if head_str is not None:
                    counts["files_with_head_revision"] += 1
                if content_hash is not None or ver_str is not None or head_str is not None:
                    version_rows.append((file_key, content_hash, ver_str, head_str))

                if desc is not None:
                    counts["files_with_desc"] += 1
                    file_desc_buckets[_char_bucket(len(desc))] += 1
                    desc_rows.append(("file", did, file_key, None, desc, db_mt, observed_utc))

            elif did in folders_map:
                counts["matched_folders"] += 1
                db_mt = folders_map[did]
                if desc is not None:
                    counts["matched_folders_with_desc"] += 1
                    folder_desc_buckets[_char_bucket(len(desc))] += 1
                    desc_rows.append(("folder", did, None, did, desc, mt or db_mt, observed_utc))
            else:
                counts["unlisted_new_on_drive"] += 1

        if counts["pages"] % 25 == 0:
            elapsed = time.monotonic() - t0
            print(f"pages={counts['pages']} seen={counts['drive_items_seen']} elapsed={elapsed:.1f}s", flush=True)

        page_token = data.get("nextPageToken")
        if not page_token:
            break
        if args.max_pages > 0 and counts["pages"] >= args.max_pages:
            break

    if apply_mode:
        with closing(body_store.connect(args.db, readonly=False)) as db:
            db.isolation_level = None
            db.execute("BEGIN IMMEDIATE")
            try:
                _ensure_canonical_ddl(db, scripts_dir)
                body_store.start_run(db, args.run, "Drive API v3 GET-only backfill of hashes, versions, and descriptions")
                db.executemany(
                    """
                    INSERT OR REPLACE INTO inventory_hashes(
                      file_key, md5, sha1, sha256, source_modified, observed_utc
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    hash_rows,
                )
                db.executemany(
                    """
                    INSERT INTO inventory_versions(
                      file_key, event_id, content_hash, last_version, head_revision
                    ) VALUES (?, NULL, ?, ?, ?)
                    ON CONFLICT(file_key) DO UPDATE SET
                      content_hash = COALESCE(excluded.content_hash, inventory_versions.content_hash),
                      last_version = COALESCE(excluded.last_version, inventory_versions.last_version),
                      head_revision = COALESCE(excluded.head_revision, inventory_versions.head_revision)
                    """,
                    version_rows,
                )
                db.executemany(
                    """
                    INSERT OR REPLACE INTO inventory_descriptions(
                      entity_type, drive_id, file_key, folder_id, description, source_modified, observed_utc
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    desc_rows,
                )
                fk_err = db.execute("PRAGMA foreign_key_check").fetchone()
                if fk_err is not None:
                    raise RuntimeError("PRAGMA foreign_key_check failed")
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

        crosscheck, dup_stats = _compute_post_stats_from_db(body_store, args.db)
    else:
        crosscheck, dup_stats = _compute_dryrun_stats(body_store, args.db, hash_rows)

    summary = {
        "mode": "apply" if apply_mode else "dry-run",
        "run_id": args.run,
        "observed_utc": observed_utc,
        "elapsed_seconds": round(time.monotonic() - t0, 2),
        "db_totals": {
            "files_in_db": len(files_map),
            "folders_in_db": len(folders_map),
        },
        "counts": counts,
        "queued_or_written": {
            "inventory_hashes": len(hash_rows),
            "inventory_versions_updates": len(version_rows),
            "inventory_descriptions": len(desc_rows),
        },
        "local_sha256_crosscheck": crosscheck,
        "duplicate_binary_stats": dup_stats,
        "description_char_buckets": {
            "files": file_desc_buckets,
            "folders": folder_desc_buckets,
        },
    }

    out_path = args.out.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(out_path, 0o600)
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    if crosscheck["mismatch"] > 0:
        print(f"ERROR: local_sha256_crosscheck mismatch={crosscheck['mismatch']} > 0", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, sqlite3.Error, ValueError, RuntimeError) as exc:
        print(f"backfill_drive_metadata: {type(exc).__name__}: {str(exc)[:180]}", file=sys.stderr)
        raise SystemExit(2)
