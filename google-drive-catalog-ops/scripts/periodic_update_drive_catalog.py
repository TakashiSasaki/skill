#!/usr/bin/env python3
"""Reusable, host-independent periodic Google Drive Catalog updater (Schema v4).

Strictly read-only against Google Drive (GET-only Drive API v3 + optional
read-only Drive MCP fallback for oversized Workspace exports).

Phases:
  0. Preflight: mount check, Schema v4 & zero open runs check, pre-update backup
     (--apply only).
  1. Inventory sync: full root-reachable My Drive BFS sweep (capturing
     changes/startPageToken beforehand) OR cursor-based incremental changes.list
     sync (auto-falling back to full if cursor is missing or HTTP 410 Gone).
  2. Subtree triage (0 LLM) & bounded delta content extraction into a 0600 JSONL
     staging file, ingested atomically via catalog.import_bodies. Includes a
     single escalation re-pass when KEEP_PROBE images yield >= 80 chars.
  3. Vocabulary sync (sync_vocabulary), deterministic unit tagging
     (unit_tagging), evidence-1.5 classification, and incremental body_index.
  4. Deep verification & run closure (finish --deep), local_fields._validate
     sweep, bounded backup rotation (--keep-backups), and cursor persistence.

Zero-PII invariant: never prints, logs, or writes filenames, folder names, paths,
Drive file IDs, descriptions, document bodies, URLs, or OAuth tokens.
"""
from __future__ import annotations

import argparse
import collections
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

DRIVE_API_BASE = "https://www.googleapis.com/drive/v3"
DRIVE_MCP_URL = "https://drivemcp.googleapis.com/mcp/v1"
FOLDER_MIME = "application/vnd.google-apps.folder"
SHORTCUT_MIME = "application/vnd.google-apps.shortcut"
TOKEN_REFRESH_SEC = 1200.0
MAX_RETRIES = 6

FILE_FIELDS = (
    "id,name,mimeType,parents,modifiedTime,createdTime,size,shared,"
    "version,headRevisionId,md5Checksum,sha1Checksum,sha256Checksum,"
    "shortcutDetails,description,trashed,driveId"
)
LIST_FIELDS = f"nextPageToken,incompleteSearch,files({FILE_FIELDS})"
CHANGES_FIELDS = (
    "nextPageToken,newStartPageToken,"
    f"changes(fileId,removed,file({FILE_FIELDS}))"
)
META_CHECK_FIELDS = "id,mimeType,modifiedTime,size,trashed"
ROOT_FIELDS = "id,name,mimeType,trashed,description,modifiedTime,createdTime,shared"

EXPORT_OOXML_MIMES = {
    "doc": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "word",
        ".docx",
    ),
    "sheet": (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "excel",
        ".xlsx",
    ),
    "slide": (
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "ppt",
        ".pptx",
    ),
}

MAX_OFFICE_BYTES = 100 * 1024 * 1024
MAX_TEXT_BYTES = 50 * 1024 * 1024
MAX_ZIP_BYTES = 128 * 1024 * 1024
MAX_TECH_BYTES = 64 * 1024 * 1024
MAX_PDF_BYTES = 250 * 1024 * 1024
MAX_IMAGE_BYTES = 50 * 1024 * 1024
RENDER_LONG_SIDE = 1500
ACTIONABLE_TRIAGE_ACTIONS = frozenset({
    "KEEP_ENTRY",
    "KEEP_SAMPLE",
    "KEEP_PROBE",
    "INDIVIDUAL_REVIEW",
    "ESCALATED_INDIVIDUAL",
})
DEFAULT_SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "maintain-drive-catalog" / "scripts"
SAFE_RUN_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
BACKUP_NAME_RE = re.compile(r"^WORK\.pre-.*\.sqlite3$")
# office_extract.extract() uses contextlib.redirect_stdout/redirect_stderr, which is not thread-safe.
_OFFICE_EXTRACT_LOCK = threading.Lock()

# Subprocess helper executed inside optional --onnx-python venv for Tier 3.2 rescue.
_RAPIDOCR_HELPER = r"""
import json, os, sys
from pathlib import Path

for k in ("OMP_THREAD_LIMIT", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.pop(k, None)

import numpy as np
from PIL import Image
from rapidocr import LangRec, OCRVersion, RapidOCR

scripts_dir = sys.argv[1]
mode = sys.argv[2]
input_path = sys.argv[3]
sys.path.insert(0, scripts_dir)
import cjk_jp_norm

engine = RapidOCR(params={
    "Rec.ocr_version": OCRVersion.PP_OCRv6,
    "Rec.lang_type": LangRec.CH,
    "Rec.model_type": "small",
})

def ocr_img(img):
    arr = np.array(img.convert("RGB"))
    res = engine(arr)
    txts = list(getattr(res, "txts", None) or [])
    scores = list(getattr(res, "scores", None) or [])
    raw = "\n".join(str(t) for t in txts if str(t).strip()).strip()
    conf = round(100.0 * (sum(float(s) for s in scores) / len(scores)), 1) if scores else None
    norm, replaced = cjk_jp_norm.normalize_sc_to_jp(raw)
    return norm, (raw if replaced > 0 else ""), conf, replaced

if mode == "image":
    with Image.open(input_path) as im:
        im.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        norm, raw, conf, replaced = ocr_img(im)
    print(json.dumps({
        "text": norm, "source_text": raw, "confidence": conf,
        "cjk_norm_replaced": replaced, "engine": "rapidocr-ppocrv6-small"
    }, ensure_ascii=False))
elif mode == "pdf_pages":
    pages_dir = Path(input_path)
    out = {}
    for p in sorted(pages_dir.glob("p_*.png")):
        pno = int(p.stem.split("_", 1)[1])
        with Image.open(p) as im:
            norm, raw, conf, replaced = ocr_img(im)
        out[str(pno)] = {
            "text": norm, "source_text": raw, "confidence": conf,
            "cjk_norm_replaced": replaced
        }
    print(json.dumps({"pages": out, "engine": "rapidocr-ppocrv6-small"}, ensure_ascii=False))
"""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _iso_eq(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return False
    if a == b:
        return True
    try:
        return (
            datetime.fromisoformat(a.replace("Z", "+00:00"))
            == datetime.fromisoformat(b.replace("Z", "+00:00"))
        )
    except (TypeError, ValueError):
        return False


def _sanitize_json_obj(v: object) -> object:
    if isinstance(v, str):
        try:
            v.encode("utf-8")
            return v
        except UnicodeEncodeError:
            return "".join(
                f"\\u{ord(ch):04x}" if 0xD800 <= ord(ch) <= 0xDFFF else ch for ch in v
            )
    if isinstance(v, dict):
        return {str(_sanitize_json_obj(k)): _sanitize_json_obj(val) for k, val in v.items()}
    if isinstance(v, list):
        return [_sanitize_json_obj(x) for x in v]
    return v


def _clean_drive_item(raw: dict, *, parent_override: str | None = None, is_root: bool = False) -> dict:
    """Sanitize a Drive API item dict so inventory.normalize accepts it cleanly."""
    item = dict(raw)
    for drop_k in ("trashed", "driveId", "drive_id"):
        if not item.get(drop_k):
            item.pop(drop_k, None)
    if "shared" in item and item["shared"] is not None:
        item["shared"] = 1 if item["shared"] else 0
    name = item.get("name")
    if not isinstance(name, str) or not name or "\x00" in name:
        item["name"] = "(untitled)"
    if is_root:
        item["parents"] = []
    elif parent_override is not None:
        item["parents"] = [parent_override]
    return item


def _write_json_0600(path: Path, data: object) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.parent / f".{path.name}.tmp.{os.getpid()}"
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


class DriveHTTPError(RuntimeError):
    def __init__(self, status: int, reason: str = "") -> None:
        super().__init__(f"Drive API HTTP {status}" + (f" ({reason})" if reason else ""))
        self.status = status
        self.reason = reason


class TokenCache:
    """In-memory OAuth access token cache; never logs or persists tokens."""

    def __init__(self, quota_project: str = "") -> None:
        self._lock = threading.Lock()
        self._tok = ""
        self._ts = 0.0
        self._quota_project = quota_project.strip()
        self._proj_checked = bool(self._quota_project)

    def _gcloud_cmd(self, args: list[str]) -> str:
        try:
            res = subprocess.run(
                args, capture_output=True, text=True, timeout=30, check=False
            )
        except FileNotFoundError:
            raise RuntimeError("GOOGLE_ACCESS_TOKEN is unset and gcloud CLI is unavailable") from None
        except subprocess.TimeoutExpired:
            raise RuntimeError("gcloud CLI command timed out") from None
        if res.returncode != 0:
            raise RuntimeError(f"gcloud command failed with exit code {res.returncode}") from None
        return res.stdout.strip()

    @property
    def quota_project(self) -> str:
        with self._lock:
            if not self._proj_checked:
                self._proj_checked = True
                env_p = os.environ.get("GOOGLE_CLOUD_QUOTA_PROJECT", "").strip()
                if env_p:
                    self._quota_project = env_p
                else:
                    try:
                        p = self._gcloud_cmd(["gcloud", "config", "get-value", "project"])
                        if p and p != "(unset)":
                            self._quota_project = p
                    except RuntimeError:
                        pass
            return self._quota_project

    def get(self, force: bool = False) -> str:
        with self._lock:
            now = time.monotonic()
            if not force and self._tok and (now - self._ts) < TOKEN_REFRESH_SEC:
                return self._tok
            env_tok = os.environ.get("GOOGLE_ACCESS_TOKEN", "").strip()
            if env_tok and not force:
                self._tok = env_tok
                self._ts = now
                return self._tok
            try:
                tok = self._gcloud_cmd(["gcloud", "auth", "print-access-token"])
            except RuntimeError:
                if force and env_tok:
                    raise RuntimeError("Drive API returned HTTP 401 and gcloud refresh is unavailable") from None
                raise
            if not tok:
                raise RuntimeError("Empty access token returned by gcloud")
            self._tok = tok
            self._ts = now
            return self._tok


class DriveTransport:
    """Strictly GET-only Google Drive API v3 transport (+ read-only MCP fallback)."""

    def __init__(self, tokens: TokenCache) -> None:
        self.tokens = tokens
        self._mcp_lock = threading.Lock()
        self._mcp_sid: str | None = None
        self._mcp_id = 0

    def _headers(self, force_auth: bool = False, extra: dict[str, str] | None = None) -> dict[str, str]:
        h = {"Authorization": f"Bearer {self.tokens.get(force=force_auth)}"}
        proj = self.tokens.quota_project
        if proj:
            h["X-Goog-User-Project"] = proj
        if extra:
            h.update(extra)
        return h

    def _extract_error_reason(self, err: urllib.error.HTTPError) -> str:
        try:
            body = json.loads(err.read().decode("utf-8", errors="replace"))
            errors = (body.get("error") or {}).get("errors") or []
            if errors and isinstance(errors[0], dict):
                return str(errors[0].get("reason") or "")[:64]
            return str((body.get("error") or {}).get("status") or "")[:64]
        except Exception:
            return ""

    def get_json(self, path: str, params: dict[str, str] | None = None, *, timeout: int = 60) -> dict:
        if not path.startswith("/"):
            raise ValueError("API path must start with '/'")
        url = f"{DRIVE_API_BASE}{path}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        force_auth = False
        for attempt in range(MAX_RETRIES):
            req = urllib.request.Request(url, headers=self._headers(force_auth=force_auth), method="GET")
            force_auth = False
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    return json.loads(resp.read().decode("utf-8", errors="replace"))
            except urllib.error.HTTPError as e:
                reason = self._extract_error_reason(e)
                if e.code == 401 and attempt < MAX_RETRIES - 1:
                    force_auth = True
                    time.sleep(1.0)
                    continue
                if e.code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES - 1:
                    time.sleep(min(2.0 * (2 ** attempt), 32.0))
                    continue
                raise DriveHTTPError(e.code, reason) from None
            except urllib.error.URLError as e:
                if attempt < MAX_RETRIES - 1:
                    time.sleep(min(2.0 * (2 ** attempt), 32.0))
                    continue
                raise RuntimeError(f"Drive API network error: {type(e).__name__}") from None
        raise RuntimeError("Drive API exhausted retries")

    def download_to_file(
        self,
        path: str,
        dest: Path,
        params: dict[str, str] | None = None,
        *,
        max_bytes: int = MAX_PDF_BYTES,
        timeout: int = 120,
    ) -> tuple[int, str]:
        """Stream GET response to dest, returning (bytes_written, sha256_hex)."""
        if not path.startswith("/"):
            raise ValueError("API path must start with '/'")
        url = f"{DRIVE_API_BASE}{path}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        force_auth = False
        for attempt in range(MAX_RETRIES):
            req = urllib.request.Request(url, headers=self._headers(force_auth=force_auth), method="GET")
            force_auth = False
            h = hashlib.sha256()
            total = 0
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp, dest.open("wb") as fh:
                    while True:
                        chunk = resp.read(256 * 1024)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > max_bytes:
                            raise DriveHTTPError(413, "sizeLimitExceeded")
                        h.update(chunk)
                        fh.write(chunk)
                return total, h.hexdigest()
            except DriveHTTPError:
                dest.unlink(missing_ok=True)
                raise
            except urllib.error.HTTPError as e:
                dest.unlink(missing_ok=True)
                reason = self._extract_error_reason(e)
                if e.code == 401 and attempt < MAX_RETRIES - 1:
                    force_auth = True
                    time.sleep(1.0)
                    continue
                if e.code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES - 1:
                    time.sleep(min(2.0 * (2 ** attempt), 32.0))
                    continue
                raise DriveHTTPError(e.code, reason) from None
            except urllib.error.URLError as e:
                dest.unlink(missing_ok=True)
                if attempt < MAX_RETRIES - 1:
                    time.sleep(min(2.0 * (2 ** attempt), 32.0))
                    continue
                raise RuntimeError(f"Drive download network error: {type(e).__name__}") from None
        raise RuntimeError("Drive download exhausted retries")

    def mcp_read_file_content(self, file_id: str, *, timeout: int = 45) -> str:
        """Read-only Drive MCP fallback for oversized Workspace exports (no URLs returned)."""
        with self._mcp_lock:
            if not self._mcp_sid:
                self._mcp_id += 1
                init_body = json.dumps({
                    "jsonrpc": "2.0",
                    "id": self._mcp_id,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-03-26",
                        "capabilities": {},
                        "clientInfo": {"name": "drive-catalog-periodic-update", "version": "1.0"},
                    },
                }).encode("utf-8")
                req = urllib.request.Request(
                    DRIVE_MCP_URL,
                    data=init_body,
                    headers=self._headers(extra={
                        "Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream",
                    }),
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    sid = resp.headers.get("Mcp-Session-Id") or resp.headers.get("mcp-session-id")
                    if sid:
                        self._mcp_sid = sid
                    resp.read()
            self._mcp_id += 1
            sid = self._mcp_sid
            rid = self._mcp_id

        call_body = json.dumps({
            "jsonrpc": "2.0",
            "id": rid,
            "method": "tools/call",
            "params": {"name": "read_file_content", "arguments": {"fileId": file_id}},
        }).encode("utf-8")
        extra_h = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if sid:
            extra_h["Mcp-Session-Id"] = sid
        req = urllib.request.Request(
            DRIVE_MCP_URL, data=call_body, headers=self._headers(extra=extra_h), method="POST"
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
        res = payload.get("result") or {}
        if res.get("isError"):
            raise RuntimeError("Drive MCP read_file_content returned error")
        sc = res.get("structuredContent") or {}
        return str(sc.get("fileContent") or "")


def _list_folder_children(transport: DriveTransport, folder_id: str) -> list[dict]:
    items: list[dict] = []
    pt: str | None = None
    safe_fid = folder_id.replace("'", "\\'")
    while True:
        params: dict[str, str] = {
            "pageSize": "1000",
            "q": f"'{safe_fid}' in parents and trashed = false",
            "supportsAllDrives": "false",
            "fields": LIST_FIELDS,
        }
        if pt:
            params["pageToken"] = pt
        data = transport.get_json("/files", params)
        if data.get("incompleteSearch"):
            raise RuntimeError("Drive API returned incompleteSearch=true during folder listing")
        items.extend(data.get("files") or [])
        pt = data.get("nextPageToken")
        if not pt:
            break
    return items


def build_full_inventory_manifest(
    transport: DriveTransport,
    db: sqlite3.Connection,
    manifest_path: Path,
    *,
    inventory_mod,
) -> tuple[dict, str]:
    """Perform a full root-reachable My Drive BFS sweep and write a sealed JSONL manifest."""
    roots = [r[0] for r in db.execute("SELECT folder_id FROM folders WHERE parent_id IS NULL")]
    if len(roots) != 1:
        raise ValueError(f"Expected exactly 1 root folder in DB, got {len(roots)}")
    db_root_id = roots[0]
    db_root_title = (
        db.execute("SELECT title FROM folders WHERE folder_id = ?", (db_root_id,)).fetchone()[0]
        or "マイドライブ"
    )
    db_folder_children = {
        r[0]: int(r[1] or 0)
        for r in db.execute("SELECT folder_id, indexed_children FROM folders")
    }

    # Verify live root matches DB root before scanning.
    root_obj = transport.get_json(f"/files/root", {"fields": ROOT_FIELDS})
    if root_obj.get("trashed"):
        raise RuntimeError("Google Drive root folder reports trashed=true")
    if root_obj.get("id") != db_root_id:
        raise ValueError("Live Google Drive root ID does not match catalog DB root folder_id")

    # Capture startPageToken BEFORE enumerating files so no concurrent edit is missed.
    tok_res = transport.get_json("/changes/startPageToken", {"supportsAllDrives": "false"})
    pre_scan_token = str(tok_res.get("startPageToken") or "")
    if not pre_scan_token:
        raise RuntimeError("Drive API /changes/startPageToken did not return a token")

    observed_utc = _utc_now_iso()
    by_id: dict[str, dict] = {}
    children_by_parent: dict[str, dict[str, dict]] = collections.defaultdict(dict)
    pages = 0
    pt: str | None = None
    while True:
        params: dict[str, str] = {
            "pageSize": "1000",
            "q": "trashed = false",
            "supportsAllDrives": "false",
            "fields": LIST_FIELDS,
        }
        if pt:
            params["pageToken"] = pt
        data = transport.get_json("/files", params)
        if data.get("incompleteSearch"):
            raise RuntimeError("Drive API returned incompleteSearch=true during full sweep")
        pages += 1
        for raw in data.get("files") or []:
            did = raw.get("id")
            if not did or raw.get("trashed") or raw.get("driveId") or raw.get("drive_id"):
                continue
            by_id[did] = raw
            for p in raw.get("parents") or []:
                children_by_parent[p][did] = raw
        pt = data.get("nextPageToken")
        if not pt:
            break

    # BFS from root_id strictly along folder edges (never traverse shortcuts).
    root_clean = _clean_drive_item(
        {
            **root_obj,
            "id": db_root_id,
            "name": root_obj.get("name") or db_root_title,
            "mimeType": FOLDER_MIME,
        },
        is_root=True,
    )
    by_id[db_root_id] = root_clean

    reachable_folders: set[str] = {db_root_id}
    folder_parents_seen: dict[str, set[str]] = collections.defaultdict(set)
    queue: collections.deque[str] = collections.deque([db_root_id])
    extra_folder_queries = 0

    while queue:
        fid = queue.popleft()
        fobj = by_id.get(fid) or {}
        seen_children = children_by_parent.get(fid, {})
        expected_n = db_folder_children.get(fid, 0)
        is_shared = bool(fobj.get("shared"))
        # Shared folder completeness check: verify children via explicit parent query
        # when a shared folder appears under-populated vs DB or newly discovered empty.
        if fid != db_root_id and is_shared and (
            len(seen_children) < expected_n or (fid not in db_folder_children and len(seen_children) == 0)
        ):
            extra_folder_queries += 1
            for child in _list_folder_children(transport, fid):
                cid = child.get("id")
                if not cid or child.get("trashed") or child.get("driveId") or child.get("drive_id"):
                    continue
                by_id[cid] = child
                children_by_parent[fid][cid] = child
            seen_children = children_by_parent.get(fid, {})

        for cid, cobj in seen_children.items():
            if cid == db_root_id:
                continue
            folder_parents_seen[cid].add(fid)
            if cobj.get("mimeType") == FOLDER_MIME and cid not in reachable_folders:
                reachable_folders.add(cid)
                queue.append(cid)

    # Emit root + all reachable items, enforcing unique reachable parent.
    rows: list[dict] = [root_clean]
    emitted_ids: set[str] = {db_root_id}
    multi_parent_narrowed = 0
    for cid in sorted(folder_parents_seen):
        if cid in emitted_ids:
            continue
        raw = by_id[cid]
        raw_parents = list(raw.get("parents") or [])
        reach_parents = sorted(p for p in raw_parents if p in reachable_folders)
        if not reach_parents:
            reach_parents = sorted(folder_parents_seen[cid])
        if len(reach_parents) > 1:
            raise ValueError("Ambiguous multiple reachable parents detected in full inventory")
        chosen_parent = reach_parents[0]
        if len(raw_parents) > 1:
            multi_parent_narrowed += 1
        sanitized = _clean_drive_item(raw, parent_override=chosen_parent)
        inventory_mod.guard_envelope(sanitized)
        inventory_mod.normalize(sanitized)
        rows.append(sanitized)
        emitted_ids.add(cid)

    if manifest_path.exists():
        manifest_path.unlink()
    proof = inventory_mod.write_manifest(
        manifest_path,
        rows,
        db_root_id,
        complete=True,
        observed_at=observed_utc,
        pages=pages,
        folders=len(reachable_folders),
        extra_shared_folder_queries=extra_folder_queries,
        multi_parent_narrowed=multi_parent_narrowed,
        collector="drive-api-v3-full-v1",
    )
    os.chmod(manifest_path, 0o600)
    return proof, pre_scan_token


def build_incremental_inventory_manifest(
    transport: DriveTransport,
    db: sqlite3.Connection,
    manifest_path: Path,
    start_page_token: str,
    *,
    inventory_mod,
) -> tuple[dict | None, str, list[int], dict]:
    """Fetch changes since start_page_token, returning (proof_or_none, new_token, not_seen_keys, stats)."""
    roots = [r[0] for r in db.execute("SELECT folder_id FROM folders WHERE parent_id IS NULL")]
    if len(roots) != 1:
        raise ValueError(f"Expected exactly 1 root folder in DB, got {len(roots)}")
    db_root_id = roots[0]

    db_files = {
        r[0]: int(r[1])
        for r in db.execute("SELECT drive_file_id, file_key FROM files")
    }
    db_folders = {
        r[0]: r[1] for r in db.execute("SELECT folder_id, parent_id FROM folders")
    }

    changes: list[dict] = []
    pt: str | None = start_page_token
    new_start_token = ""
    pages = 0
    while pt:
        data = transport.get_json(
            "/changes",
            {
                "pageToken": pt,
                "includeRemoved": "true",
                "supportsAllDrives": "false",
                "pageSize": "1000",
                "fields": CHANGES_FIELDS,
            },
        )
        pages += 1
        changes.extend(data.get("changes") or [])
        pt = data.get("nextPageToken")
        if data.get("newStartPageToken"):
            new_start_token = str(data["newStartPageToken"])
    if not new_start_token:
        raise RuntimeError("Drive API /changes did not return newStartPageToken")

    observed_utc = _utc_now_iso()
    folder_parents: dict[str, str | None] = dict(db_folders)
    folder_meta_cache: dict[str, dict] = {}
    items_to_emit: dict[str, dict] = {}
    removed_or_outside_files: set[str] = set()
    removed_or_outside_folders: set[str] = set()

    # Keep latest change entry per fileId.
    latest_by_id: dict[str, dict] = {}
    for ch in changes:
        fid = ch.get("fileId")
        if fid:
            latest_by_id[fid] = ch

    def _prime_folder_parent(did: str, fobj: dict) -> None:
        if did == db_root_id:
            folder_parents[did] = None
            return
        if fobj.get("trashed") or fobj.get("driveId") or fobj.get("drive_id"):
            folder_parents[did] = None
            return
        ps = list(fobj.get("parents") or [])
        folder_parents[did] = ps[0] if ps else None

    for did, ch in latest_by_id.items():
        fobj = ch.get("file") or {}
        if fobj.get("mimeType") == FOLDER_MIME and not ch.get("removed"):
            _prime_folder_parent(did, fobj)
            folder_meta_cache[did] = fobj

    def _resolve_chain(start_id: str) -> tuple[bool, list[str]]:
        """Return (reachable_from_root, newly_discovered_folder_ids)."""
        chain: list[str] = []
        seen: set[str] = set()
        cur: str | None = start_id
        while cur and cur not in seen:
            if cur == db_root_id:
                return True, chain
            seen.add(cur)
            if cur not in folder_parents:
                try:
                    fobj = transport.get_json(f"/files/{cur}", {"fields": FILE_FIELDS})
                except DriveHTTPError as e:
                    if e.status in (403, 404):
                        folder_parents[cur] = None
                        return False, chain
                    raise
                if fobj.get("trashed") or fobj.get("driveId") or fobj.get("drive_id"):
                    folder_parents[cur] = None
                    return False, chain
                ps = list(fobj.get("parents") or [])
                folder_parents[cur] = ps[0] if ps else None
                if fobj.get("mimeType") == FOLDER_MIME:
                    folder_meta_cache[cur] = fobj
                    chain.append(cur)
            cur = folder_parents.get(cur)
        return False, chain

    new_reachable_folders: collections.deque[str] = collections.deque()

    for did, ch in latest_by_id.items():
        removed = bool(ch.get("removed"))
        fobj = ch.get("file") or {}
        if did == db_root_id:
            continue
        if removed or fobj.get("trashed") or fobj.get("driveId") or fobj.get("drive_id"):
            if did in db_files:
                removed_or_outside_files.add(did)
            if did in db_folders:
                removed_or_outside_folders.add(did)
            continue

        ps = list(fobj.get("parents") or [])
        if not ps:
            if did in db_files:
                removed_or_outside_files.add(did)
            if did in db_folders:
                removed_or_outside_folders.add(did)
            continue

        reachable = False
        chosen_parent: str | None = None
        for p in ps:
            ok, new_ancestors = _resolve_chain(p)
            if ok:
                reachable = True
                chosen_parent = p
                for anc_id in reversed(new_ancestors):
                    if anc_id not in db_folders and anc_id not in items_to_emit:
                        anc_raw = folder_meta_cache[anc_id]
                        anc_p = folder_parents.get(anc_id)
                        if anc_p:
                            items_to_emit[anc_id] = _clean_drive_item(anc_raw, parent_override=anc_p)
                break

        if not reachable or not chosen_parent:
            if did in db_files:
                removed_or_outside_files.add(did)
            if did in db_folders:
                removed_or_outside_folders.add(did)
            continue

        sanitized = _clean_drive_item(fobj, parent_override=chosen_parent)
        items_to_emit[did] = sanitized
        if fobj.get("mimeType") == FOLDER_MIME and did not in db_folders:
            new_reachable_folders.append(did)

    # Recursively list descendants of any newly added reachable folders.
    visited_new_folders: set[str] = set()
    while new_reachable_folders:
        nfid = new_reachable_folders.popleft()
        if nfid in visited_new_folders:
            continue
        visited_new_folders.add(nfid)
        for child in _list_folder_children(transport, nfid):
            cid = child.get("id")
            if not cid or child.get("trashed") or child.get("driveId") or child.get("drive_id"):
                continue
            items_to_emit[cid] = _clean_drive_item(child, parent_override=nfid)
            if child.get("mimeType") == FOLDER_MIME and cid not in db_folders:
                new_reachable_folders.append(cid)

    # Expand removed/outside folders to include all their known DB descendants.
    children_map: dict[str, list[str]] = collections.defaultdict(list)
    for fid, pid in db_folders.items():
        if pid is not None:
            children_map[pid].append(fid)
    all_gone_folders = set(removed_or_outside_folders)
    fq = collections.deque(removed_or_outside_folders)
    while fq:
        gf = fq.popleft()
        for sub in children_map.get(gf, []):
            if sub not in all_gone_folders:
                all_gone_folders.add(sub)
                fq.append(sub)

    not_seen_keys: set[int] = {db_files[did] for did in removed_or_outside_files if did in db_files}
    if all_gone_folders:
        gone_list = list(all_gone_folders)
        for i in range(0, len(gone_list), 500):
            chunk = gone_list[i : i + 500]
            marks = ",".join("?" for _ in chunk)
            for (fk,) in db.execute(f"SELECT file_key FROM files WHERE parent_id IN ({marks})", chunk):
                not_seen_keys.add(int(fk))

    stats = {
        "pages": pages,
        "changes_seen": len(changes),
        "unique_ids_changed": len(latest_by_id),
        "emitted_items": len(items_to_emit),
        "new_folders_traversed": len(visited_new_folders),
        "not_seen_marked": len(not_seen_keys),
    }

    if not items_to_emit:
        return None, new_start_token, sorted(not_seen_keys), stats

    # Order folders before files so inventory._folder_plan resolves every parent cleanly.
    ordered = sorted(
        items_to_emit.values(),
        key=lambda r: (0 if r.get("mimeType") == FOLDER_MIME else 1, r["id"]),
    )
    for row in ordered:
        inventory_mod.guard_envelope(row)
        inventory_mod.normalize(row)

    if manifest_path.exists():
        manifest_path.unlink()
    proof = inventory_mod.write_manifest(
        manifest_path,
        ordered,
        db_root_id,
        complete=False,
        observed_at=observed_utc,
        pages=pages,
        changes_seen=len(changes),
        collector="drive-api-v3-changes-v1",
    )
    os.chmod(manifest_path, 0o600)
    return proof, new_start_token, sorted(not_seen_keys), stats


def _is_clean_pdf_page(s: str) -> bool:
    if not s:
        return False
    non_ws = comb = indic_ar = pua = ipa_ext = lat1 = fffd = 0
    for ch in s:
        if ch.isspace():
            continue
        non_ws += 1
        cp = ord(ch)
        if 0x0300 <= cp <= 0x036F:
            comb += 1
        elif 0x0590 <= cp <= 0x0DFF:
            indic_ar += 1
        elif 0xE000 <= cp <= 0xF8FF:
            pua += 1
        elif 0x0250 <= cp <= 0x02FF:
            ipa_ext += 1
        elif 0x00C0 <= cp <= 0x00FF or cp in (0x2020, 0x2021, 0x2026, 0x2030, 0x2039, 0x203A):
            lat1 += 1
        elif cp == 0xFFFD:
            fffd += 1
    if non_ws == 0:
        return False
    d = float(non_ws)
    return (
        (comb + indic_ar + pua + ipa_ext) / d < 0.05
        and lat1 / d < 0.04
        and fffd / d < 0.12
    )


def _run_onnx_rescue(onnx_python: Path, scripts_dir: Path, mode: str, target: Path) -> dict | None:
    if not onnx_python or not onnx_python.is_file():
        return None
    env = dict(os.environ)
    for k in ("OMP_THREAD_LIMIT", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        env.pop(k, None)
    try:
        res = subprocess.run(
            [str(onnx_python), "-c", _RAPIDOCR_HELPER, str(scripts_dir), mode, str(target)],
            capture_output=True,
            text=True,
            timeout=300,
            env=env,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if res.returncode != 0 or not res.stdout.strip():
        return None
    try:
        return json.loads(res.stdout.strip().splitlines()[-1])
    except json.JSONDecodeError:
        return None


def _extract_pdf_local(
    pdf_path: Path,
    scripts_dir: Path,
    *,
    tessdata_dir: Path | None = None,
    onnx_python: Path | None = None,
) -> dict:
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz  # type: ignore[no-redef]
    from PIL import Image

    fitz.TOOLS.mupdf_display_errors(False)
    fitz.TOOLS.mupdf_display_warnings(False)

    os.environ["OMP_THREAD_LIMIT"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"

    doc = fitz.open(str(pdf_path))
    pages_total = len(doc)
    text_pages: dict[int, str] = {}
    ocr_targets: list[int] = []
    blank_pages: list[int] = []
    try:
        for idx in range(pages_total):
            pno = idx + 1
            page = doc[idx]
            txt = (page.get_text("text") or "").replace("\x00", "").strip()
            if _is_clean_pdf_page(txt):
                text_pages[pno] = txt
                continue
            non_ws = len("".join(txt.split()))
            has_img = bool(page.get_images(full=False))
            has_draw = len(page.get_drawings()) > 10
            if non_ws == 0 and not has_img and not has_draw:
                blank_pages.append(pno)
            else:
                ocr_targets.append(pno)

        ocr_pages: dict[int, tuple[str, float | None, str, str]] = {}
        raw_ocr_sources: list[str] = []
        ocr_engine_tag = ""
        if ocr_targets:
            import tesserocr
            from tesserocr import OEM, PSM, PyTessBaseAPI

            tess_opts = {"path": str(tessdata_dir)} if tessdata_dir else {}
            with tempfile.TemporaryDirectory(prefix="pdf_ocr_") as td:
                tdp = Path(td)
                png_paths: dict[int, Path] = {}
                with PyTessBaseAPI(lang="jpn+eng", oem=OEM.LSTM_ONLY, psm=PSM.AUTO, **tess_opts) as api:
                    api.SetVariable("preserve_interword_spaces", "1")
                    for i, pno in enumerate(ocr_targets, 1):
                        page = doc[pno - 1]
                        rect = page.rect
                        scale = RENDER_LONG_SIDE / max(rect.width, rect.height, 1.0)
                        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), colorspace=fitz.csGRAY, alpha=False)
                        img = Image.frombytes("L", (pix.width, pix.height), pix.samples)
                        api.SetPageSegMode(PSM.AUTO)
                        api.SetImage(img)
                        api.SetSourceResolution(180)
                        api.Recognize()
                        t1 = (api.GetUTF8Text() or "").strip()
                        c1 = float(api.MeanTextConf())
                        api.Clear()
                        if c1 < 60 or not t1:
                            api.SetPageSegMode(PSM.AUTO_OSD)
                            api.SetImage(img)
                            api.SetSourceResolution(180)
                            api.Recognize()
                            t2 = (api.GetUTF8Text() or "").strip()
                            c2 = float(api.MeanTextConf())
                            api.Clear()
                            if (t2 and c2 > c1) or not t1:
                                t1, c1 = t2, c2
                        if c1 < 40 and onnx_python and onnx_python.is_file():
                            p_file = tdp / f"p_{pno:05d}.png"
                            img.save(p_file, compress_level=1)
                            png_paths[pno] = p_file
                        ocr_pages[pno] = (t1, round(c1, 1) if t1 else None, "", "tesserocr")
                        if i % 20 == 0:
                            fitz.TOOLS.store_shrink(100)
                if png_paths:
                    rescue = _run_onnx_rescue(onnx_python, scripts_dir, "pdf_pages", tdp)  # type: ignore[arg-type]
                    if rescue and isinstance(rescue.get("pages"), dict):
                        ocr_engine_tag = str(rescue.get("engine") or "rapidocr-ppocrv6-small")
                        for pno_s, info in rescue["pages"].items():
                            pno = int(pno_s)
                            rt = str(info.get("text") or "").strip()
                            rc = info.get("confidence")
                            rs = str(info.get("source_text") or "")
                            prev_t, prev_c, _, _ = ocr_pages.get(pno, ("", None, "", ""))
                            if rt and (prev_c is None or (rc is not None and rc > prev_c) or len(rt) > len(prev_t)):
                                ocr_pages[pno] = (rt, rc, rs, ocr_engine_tag)
                                if rs:
                                    raw_ocr_sources.append(f"[page {pno}]\n{rs}")
    finally:
        doc.close()

    chunks: list[str] = []
    page_map: list[list] = []
    confidence: dict[str, float] = {}
    scores: list[float] = []
    for pno in range(1, pages_total + 1):
        if pno in text_pages:
            t = text_pages[pno]
            chunks.append(t)
            page_map.append([pno, "text", len(t)])
        elif pno in ocr_pages:
            t, c, _, _ = ocr_pages[pno]
            if t:
                chunks.append(t)
                page_map.append([pno, "ocr", len(t)])
                if c is not None:
                    confidence[str(pno)] = c
                    scores.append(c)
            else:
                blank_pages.append(pno)

    body = "\n\f\n".join(chunks)
    if text_pages and ocr_pages:
        method = "pdf-mixed"
    elif ocr_pages and not text_pages:
        method = "pdf-ocr"
    else:
        method = "pdf-text"

    res: dict = {
        "method": method,
        "text": body,
        "status": "ok" if body.strip() else "empty",
        "scope": f"全{pages_total}ページ処理（文字層{len(text_pages)}・OCR{len(ocr_pages)}・空白{len(blank_pages)}）",
        "error": "",
        "pages": pages_total,
        "page_map": page_map,
        "extra": {
            "blank_pages": sorted(set(blank_pages)),
            "ocr_engine": ocr_engine_tag or ("tesserocr-jpn+eng" if ocr_pages else "pymupdf"),
        },
    }
    if scores:
        res["ocr_confidence"] = round(sum(scores) / len(scores), 1)
        res["confidence"] = confidence
    if raw_ocr_sources:
        res["source_text"] = "\n\f\n".join(raw_ocr_sources)
    return res


def _extract_one_item(
    rec: dict,
    transport: DriveTransport,
    tmp_dir: Path,
    scripts_dir: Path,
    *,
    tessdata_dir: Path | None,
    onnx_python: Path | None,
) -> dict:
    """Extract one file strictly read-only and return a validated catalog packet."""
    fk = int(rec["file_key"])
    fid = str(rec["drive_file_id"])
    fmt = str(rec["format_code"])
    ext = (rec.get("extension") or "").lower().lstrip(".")
    mime = str(rec.get("mime_type") or "")
    db_mod = str(rec.get("modified_utc") or "")
    expected_size = int(rec["size_bytes"]) if rec.get("size_bytes") is not None else None
    collected_at = _utc_now_iso()

    def _base_err(status: str, method: str, scope: str, err: str) -> dict:
        return {
            "drive_file_id": fid,
            "key": fk,
            "modified": db_mod,
            "collected_at": collected_at,
            "input": "Drive",
            "method": method,
            "status": status,
            "scope": scope,
            "error": err,
            "chars": 0,
            "text": "",
        }

    try:
        meta = transport.get_json(f"/files/{fid}", {"fields": META_CHECK_FIELDS})
    except DriveHTTPError as e:
        st = "missing" if e.status == 404 else ("denied" if e.status in (401, 403) else "error")
        return _base_err(st, "drive-meta", f"取得失敗 HTTP {e.status}", f"HTTP {e.status}")
    except Exception as exc:
        return _base_err("error", "drive-meta", "メタデータ取得失敗", type(exc).__name__)

    if meta.get("trashed"):
        return _base_err("missing", "drive-meta", "ゴミ箱に移動済み", "trashed")
    live_mod = str(meta.get("modifiedTime") or db_mod)
    if not _iso_eq(live_mod, db_mod):
        return {
            **_base_err("changed", "drive-meta", "更新日時不一致", "modifiedTime mismatch"),
            "modified": live_mod,
        }

    tmp_file = tmp_dir / f"item_{fk}_{threading.get_ident()}.{ext or 'bin'}"
    try:
        if fmt in EXPORT_OOXML_MIMES:
            export_mime, office_kind, ooxml_ext = EXPORT_OOXML_MIMES[fmt]
            tmp_file = tmp_dir / f"item_{fk}_{threading.get_ident()}{ooxml_ext}"
            sys.path.insert(0, str(scripts_dir / "office"))
            import office_extract  # noqa: E402

            try:
                transport.download_to_file(
                    f"/files/{fid}/export",
                    tmp_file,
                    {"mimeType": export_mime},
                    max_bytes=MAX_OFFICE_BYTES,
                )
                with _OFFICE_EXTRACT_LOCK:
                    ex = office_extract.extract(tmp_file, office_kind)
                extra = dict(ex.get("extra") or {})
                # IMPORTANT: Never store exported OOXML sha256 in top-level pkt["sha256"].
                # Keep content_records.sha256 strictly for raw downloaded binary digests.
                export_sha = extra.pop("sha256", None)
                if export_sha:
                    extra["export_sha256"] = export_sha
                extra["export_mime"] = export_mime
                txt = str(ex.get("text") or "")
                return {
                    "drive_file_id": fid,
                    "key": fk,
                    "modified": db_mod,
                    "collected_at": collected_at,
                    "input": "Drive",
                    "method": f"drive-export-{office_kind}",
                    "status": str(ex.get("status") or "error"),
                    "scope": str(ex.get("scope") or "Google Workspace OOXML書き出し抽出"),
                    "error": str(ex.get("error") or ""),
                    "chars": len(txt),
                    "text": txt,
                    "extra": extra,
                    "metadata": {
                        "id": str(meta.get("id") or fid),
                        "mimeType": str(meta.get("mimeType") or mime),
                        "modifiedTime": live_mod,
                        "size": meta.get("size"),
                    },
                }
            except DriveHTTPError as e:
                if e.status not in (403, 413):
                    return _base_err("error", f"drive-export-{office_kind}", f"書き出し失敗 HTTP {e.status}", f"HTTP {e.status}")
                # Fallback 1: plain text export for docs/slides
                if fmt in ("doc", "slide"):
                    try:
                        txt_tmp = tmp_dir / f"item_{fk}_{threading.get_ident()}.txt"
                        try:
                            transport.download_to_file(
                                f"/files/{fid}/export",
                                txt_tmp,
                                {"mimeType": "text/plain"},
                                max_bytes=MAX_TEXT_BYTES,
                            )
                            txt = txt_tmp.read_text(encoding="utf-8-sig", errors="replace")
                        finally:
                            txt_tmp.unlink(missing_ok=True)
                        return {
                            "drive_file_id": fid,
                            "key": fk,
                            "modified": db_mod,
                            "collected_at": collected_at,
                            "input": "Drive",
                            "method": "drive-export-text",
                            "status": "ok" if txt.strip() else "empty",
                            "scope": "Google Workspace text/plain書き出し（OOXML上限代替）",
                            "error": "",
                            "chars": len(txt),
                            "text": txt,
                        }
                    except Exception:
                        pass
                # Fallback 2: read-only Drive MCP read_file_content
                txt = transport.mcp_read_file_content(fid)
                status = ("partial" if len(txt) >= 39_000 else "ok") if txt.strip() else "empty"
                return {
                    "drive_file_id": fid,
                    "key": fk,
                    "modified": db_mod,
                    "collected_at": collected_at,
                    "input": "Drive",
                    "method": "drive-mcp-text",
                    "status": status,
                    "scope": "Drive MCP read_file_content（OOXML書き出し上限代替）",
                    "error": "",
                    "chars": len(txt),
                    "text": txt,
                }

        # Non-native files: download raw binary via alt=media and keep raw sha256.
        max_b = (
            MAX_PDF_BYTES if fmt == "pdf" else
            MAX_ZIP_BYTES if fmt == "zip" else
            MAX_OFFICE_BYTES if fmt in ("word", "excel", "ppt") else
            MAX_TECH_BYTES if ext in ("eps", "ps", "dvi") else
            MAX_IMAGE_BYTES if fmt == "image" else
            MAX_TEXT_BYTES
        )
        if expected_size is not None and expected_size > max_b:
            return _base_err("error", "drive-download", "サイズ上限超過", "sizeLimitExceeded")
        _, sha = transport.download_to_file(
            f"/files/{fid}", tmp_file, {"alt": "media"}, max_bytes=max_b
        )

        if fmt in ("word", "excel", "ppt"):
            sys.path.insert(0, str(scripts_dir / "office"))
            import office_extract  # noqa: E402
            with _OFFICE_EXTRACT_LOCK:
                res = office_extract.extract(tmp_file, fmt, expected_sha256=sha)
        elif fmt == "pdf":
            res = _extract_pdf_local(
                tmp_file, scripts_dir, tessdata_dir=tessdata_dir, onnx_python=onnx_python
            )
        elif fmt == "image":
            import picture  # noqa: E402
            res = picture.read_image(tmp_file, lang="jpn+eng", engine="api", tessdata=tessdata_dir)
            conf = res.get("ocr_confidence")
            if (conf is None or conf < 40) and onnx_python and onnx_python.is_file():
                rescue = _run_onnx_rescue(onnx_python, scripts_dir, "image", tmp_file)
                if rescue:
                    rt = str(rescue.get("text") or "").strip()
                    rc = rescue.get("confidence")
                    rs = str(rescue.get("source_text") or "")
                    prev_t = str(res.get("text") or "").strip()
                    if rt and (conf is None or (rc is not None and rc > conf) or len(rt) > len(prev_t)):
                        res["text"] = rt
                        res["ocr_confidence"] = rc
                        res["status"] = "ok"
                        extra = dict(res.get("extra") or {})
                        extra["ocr_engine"] = str(rescue.get("engine") or "rapidocr-ppocrv6-small")
                        if rescue.get("cjk_norm_replaced"):
                            extra["cjk_norm_replaced"] = int(rescue["cjk_norm_replaced"])
                        res["extra"] = extra
                        if rs:
                            res["source_text"] = rs
        elif fmt == "zip":
            import text_formats  # noqa: E402
            res = text_formats.archive(tmp_file.read_bytes())
        elif ext in ("eps", "ps", "dvi"):
            import technical  # noqa: E402
            raw_b = tmp_file.read_bytes()
            res = technical.dvi(raw_b) if ext == "dvi" else technical.postscript(raw_b)
        elif fmt in ("text", "code", "data", "other"):
            import text_formats  # noqa: E402
            res = text_formats.parse_bytes(tmp_file.read_bytes(), ext, mime)
        else:
            return _base_err("unsupported", "unsupported", "未対応形式", "unsupported format")

        txt = str(res.get("text") or "")
        pkt = {
            "drive_file_id": fid,
            "key": fk,
            "modified": db_mod,
            "collected_at": collected_at,
            "sha256": sha,
            "input": "Drive",
            "method": str(res.get("method") or fmt),
            "status": str(res.get("status") or "error"),
            "scope": str(res.get("scope") or "自動抽出"),
            "error": str(res.get("error") or ""),
            "chars": len(txt),
            "text": txt,
            "metadata": {
                "id": str(meta.get("id") or fid),
                "mimeType": str(meta.get("mimeType") or mime),
                "modifiedTime": live_mod,
                "size": meta.get("size"),
            },
        }
        for opt_k in ("source_text", "ocr_confidence", "confidence", "pages", "page_map", "extra"):
            if opt_k in res and res[opt_k] is not None and res[opt_k] != "":
                pkt[opt_k] = res[opt_k]
        return pkt
    except DriveHTTPError as e:
        st = "missing" if e.status == 404 else ("denied" if e.status in (401, 403) else "error")
        return _base_err(st, "drive-download", f"取得失敗 HTTP {e.status}", f"HTTP {e.status}")
    except Exception as exc:
        return _base_err("error", fmt, "抽出中に例外発生", type(exc).__name__)
    finally:
        tmp_file.unlink(missing_ok=True)


def _select_delta_candidates(
    db: sqlite3.Connection,
    triage_plan_path: Path,
    *,
    inventory_mod,
    exclude_keys: set[int] | None = None,
) -> tuple[list[dict], dict[str, int], dict[str, int]]:
    """Select refresh/changed items + actionable triaged pending items not yet extracted at current version."""
    exclude = exclude_keys or set()
    triage_actions: dict[int, str] = {}
    if triage_plan_path.is_file():
        with triage_plan_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                s = line.strip()
                if not s:
                    continue
                obj = json.loads(s)
                if obj.get("action") in ACTIONABLE_TRIAGE_ACTIONS:
                    triage_actions[int(obj["file_key"])] = str(obj["action"])

    candidates: list[dict] = []
    by_fmt: collections.Counter[str] = collections.Counter()
    by_state: collections.Counter[str] = collections.Counter()

    sql = """
        SELECT f.file_key, f.drive_file_id, f.title, f.extension, f.mime_type,
               f.modified_utc, f.size_bytes, f.format_code,
               coalesce(q.state, 'unplanned') AS q_state,
               r.source_modified AS cur_src_mod,
               r.extraction_state AS cur_ext_state
        FROM files f
        LEFT JOIN inventory_status v USING(file_key)
        LEFT JOIN content_queue q USING(file_key)
        LEFT JOIN content_sources s USING(file_key)
        LEFT JOIN content_records r ON r.file_key = s.file_key AND r.record_id = s.record_id
        WHERE coalesce(v.availability, 'listed') = 'listed'
          AND coalesce(q.state, 'unplanned') IN ('refresh', 'changed', 'pending')
        ORDER BY f.file_key
    """
    for row in db.execute(sql):
        fk = int(row["file_key"])
        if fk in exclude:
            continue
        q_state = str(row["q_state"])
        if q_state == "pending" and fk not in triage_actions:
            continue
        if inventory_mod.plan_row(row["title"], row["format_code"], row["size_bytes"])[0] != "pending":
            continue
        if (
            row["cur_src_mod"]
            and _iso_eq(row["cur_src_mod"], row["modified_utc"])
            and row["cur_ext_state"] in ("ok", "empty", "structure")
        ):
            continue
        rec = dict(row)
        rec["_triage_action"] = triage_actions.get(fk, q_state)
        candidates.append(rec)
        by_fmt[str(row["format_code"])] += 1
        by_state[q_state] += 1

    return candidates, dict(by_fmt), dict(by_state)


def _extract_batch(
    candidates: list[dict],
    transport: DriveTransport,
    staged_path: Path,
    scripts_dir: Path,
    *,
    inventory_mod,
    workers: int,
    tessdata_dir: Path | None,
    onnx_python: Path | None,
) -> tuple[dict[str, int], list[tuple[int, str, int]]]:
    """Extract candidates with bounded concurrency into staged_path (0600)."""
    outcomes: collections.Counter[str] = collections.Counter()
    ingested_meta: list[tuple[int, str, int]] = []
    tmp_dir = Path(tempfile.mkdtemp(prefix="drive_periodic_"))
    os.chmod(tmp_dir, 0o700)
    io_lock = threading.Lock()
    try:
        with staged_path.open("a", encoding="utf-8", newline="\n") as fh, ThreadPoolExecutor(
            max_workers=workers
        ) as pool:
            futs = [
                pool.submit(
                    _extract_one_item,
                    rec,
                    transport,
                    tmp_dir,
                    scripts_dir,
                    tessdata_dir=tessdata_dir,
                    onnx_python=onnx_python,
                )
                for rec in candidates
            ]
            for fut in as_completed(futs):
                pkt = _sanitize_json_obj(fut.result())
                inventory_mod.identifier(pkt["drive_file_id"])
                inventory_mod.timestamp(pkt["modified"])
                inventory_mod.timestamp(pkt["collected_at"])
                if "metadata" in pkt:
                    inventory_mod.guard_envelope(pkt["metadata"])
                inventory_mod.guard_envelope(pkt)
                with io_lock:
                    fh.write(json.dumps(pkt, ensure_ascii=False, allow_nan=False) + "\n")
                    fh.flush()
                    outcomes[str(pkt.get("status") or "error")] += 1
                    ingested_meta.append((
                        int(pkt["key"]),
                        str(pkt.get("method") or ""),
                        int(pkt.get("chars") or 0),
                    ))
        os.chmod(staged_path, 0o600)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return dict(outcomes), ingested_meta


def rotate_backups(backup_dir: Path, keep_backups: int) -> dict:
    """Keep the newest keep_backups WORK.pre-*.sqlite3 files and delete older ones."""
    if keep_backups < 1:
        raise ValueError("--keep-backups must be >= 1")
    if not backup_dir.is_dir():
        return {"kept": 0, "pruned": 0}
    candidates = sorted(
        (p for p in backup_dir.iterdir() if p.is_file() and not p.is_symlink() and BACKUP_NAME_RE.match(p.name)),
        key=lambda p: (p.stat().st_mtime, p.name),
        reverse=True,
    )
    to_prune = candidates[keep_backups:]
    for p in to_prune:
        p.unlink()
    return {"kept": min(len(candidates), keep_backups), "pruned": len(to_prune)}


def _validate_manual_rows(db: sqlite3.Connection, local_fields_mod) -> int:
    tokens = local_fields_mod.load_tokens(db)
    checked = 0
    for (raw_data,) in db.execute("SELECT data FROM current WHERE data IS NOT NULL"):
        local_fields_mod._validate(json.loads(raw_data), tokens)
        checked += 1
    return checked


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="Strictly read-only periodic Google Drive Catalog updater (Schema v4)."
    )
    ap.add_argument("--db", required=True, type=Path, help="Canonical Schema v4 SQLite catalog path")
    ap.add_argument("--work-dir", required=True, type=Path, help="Private run working directory (0700)")
    ap.add_argument("--backup-dir", type=Path, default=None, help="Pre-update backup directory (0700)")
    ap.add_argument(
        "--scripts-dir",
        type=Path,
        default=DEFAULT_SCRIPTS_DIR,
        help="Path to maintain-drive-catalog/scripts",
    )
    ap.add_argument("--run", required=True, help="Unique ingestion run ID")
    ap.add_argument(
        "--inventory-mode",
        choices=("full", "incremental"),
        default="incremental",
        help="Inventory sweep mode (incremental falls back to full if cursor missing or HTTP 410)",
    )
    ap.add_argument(
        "--cursor-file",
        type=Path,
        default=None,
        help="Private JSON file storing Drive changes startPageToken (0600)",
    )
    ap.add_argument("--keep-backups", type=int, default=2, help="Number of newest WORK.pre-*.sqlite3 backups to retain")
    ap.add_argument("--require-mount", type=Path, default=None, help="Fail closed unless mountpoint -q succeeds")
    ap.add_argument("--onnx-python", type=Path, default=None, help="Optional isolated venv python for Tier 3.2 RapidOCR rescue")
    ap.add_argument("--tessdata", type=Path, default=None, help="Optional explicit tessdata directory")
    ap.add_argument("--workers", type=int, choices=(1, 2), default=2, help="Bounded extraction worker count")
    ap.add_argument(
        "--max-not-seen-ratio",
        type=float,
        default=0.05,
        help="Abort full inventory if not_seen exceeds max(50, listed * ratio) unless --allow-mass-not-seen",
    )
    ap.add_argument("--allow-mass-not-seen", action="store_true", help="Override mass not_seen safety abort")
    ap.add_argument("--quota-project", default="", help="Optional X-Goog-User-Project override")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Preview inventory and delta counts only (default)")
    mode.add_argument("--apply", action="store_true", help="Backup, apply inventory, extract, classify, index, verify")
    return ap


def run_periodic_update(
    args: argparse.Namespace,
    *,
    transport: DriveTransport | None = None,
) -> dict:
    """Execute the periodic update pipeline (callable directly from unit tests with mock transport)."""
    os.umask(0o077)
    t0 = time.monotonic()

    if not SAFE_RUN_RE.match(args.run):
        raise ValueError("Invalid --run identifier")
    if args.keep_backups < 1:
        raise ValueError("--keep-backups must be >= 1")
    if not 0.0 <= args.max_not_seen_ratio <= 1.0:
        raise ValueError("--max-not-seen-ratio must be within [0.0, 1.0]")

    if args.require_mount is not None:
        res = subprocess.run(["mountpoint", "-q", str(args.require_mount)], check=False)
        if res.returncode != 0:
            raise RuntimeError("Required mount point is not mounted; failing closed")

    scripts_dir = args.scripts_dir.resolve()
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    import body_index  # noqa: E402
    import body_store  # noqa: E402
    import catalog  # noqa: E402
    import evidence_v15  # noqa: E402
    import inventory  # noqa: E402
    import local_fields  # noqa: E402
    import subtree_triage  # noqa: E402
    import sync_vocabulary  # noqa: E402
    import unit_tagging  # noqa: E402

    db_path = args.db.resolve()
    work_dir = args.work_dir.resolve()
    work_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(work_dir, 0o700)
    apply_mode = bool(args.apply)

    versions_path = scripts_dir.parent / "assets" / "VERSIONS.json"
    versions = json.loads(versions_path.read_text(encoding="utf-8"))
    if versions.get("schema_version") != 4:
        raise ValueError("VERSIONS.json schema_version mismatch (expected 4)")

    # Phase 0: Preflight
    with closing(body_store.connect(db_path, readonly=True)) as db:
        ver = db.execute("PRAGMA user_version").fetchone()[0]
        if ver != 4:
            raise ValueError(f"Expected Schema v4 database, got user_version={ver}")
        open_runs = db.execute("SELECT COUNT(*) FROM ingestion_runs WHERE state != 'closed'").fetchone()[0]
        if open_runs:
            raise RuntimeError(f"Refusing to start: {open_runs} open ingestion run(s) exist")
        pre_verify = catalog.verify(db, deep=False)
        existing_listed = int(pre_verify["visibility"].get("listed", 0))

    backup_info: dict = {"created": False}
    if apply_mode and args.backup_dir is not None:
        bdir = args.backup_dir.resolve()
        bdir.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(bdir, 0o700)
        backup_path = bdir / f"WORK.pre-{args.run}.sqlite3"
        if not backup_path.exists():
            copied = catalog.copy_db(db_path, backup_path)
            os.chmod(backup_path, 0o600)
            backup_info = {"created": True, "bytes": copied["bytes"]}
        else:
            backup_info = {"created": False, "already_exists": True}

    if transport is None:
        tokens = TokenCache(quota_project=args.quota_project)
        transport = DriveTransport(tokens)

    # Phase 1: Inventory sync (incremental with fallback to full)
    requested_mode = args.inventory_mode
    effective_mode = requested_mode
    cursor_token_in = ""
    fallback_reason = ""
    if effective_mode == "incremental":
        if args.cursor_file is None or not args.cursor_file.is_file():
            effective_mode = "full"
            fallback_reason = "cursor_missing"
        else:
            cursor_data = json.loads(args.cursor_file.read_text(encoding="utf-8"))
            cursor_token_in = str(cursor_data.get("startPageToken") or "").strip()
            if not cursor_token_in:
                effective_mode = "full"
                fallback_reason = "cursor_empty"

    inv_stats: dict = {}
    new_cursor_token = ""
    not_seen_keys_inc: list[int] = []
    manifest_path = work_dir / f"inventory_{args.run}_{effective_mode}.jsonl"

    if effective_mode == "incremental":
        try:
            with closing(body_store.connect(db_path, readonly=True)) as db:
                proof, new_cursor_token, not_seen_keys_inc, inc_meta = build_incremental_inventory_manifest(
                    transport, db, manifest_path, cursor_token_in, inventory_mod=inventory
                )
            inv_stats["incremental_meta"] = inc_meta
        except DriveHTTPError as e:
            if e.status == 410:
                effective_mode = "full"
                fallback_reason = "cursor_expired_410"
                manifest_path = work_dir / f"inventory_{args.run}_full.jsonl"
            else:
                raise

    if effective_mode == "full":
        with closing(body_store.connect(db_path, readonly=True)) as db:
            proof, new_cursor_token = build_full_inventory_manifest(
                transport, db, manifest_path, inventory_mod=inventory
            )
        inv_stats["proof"] = {
            k: proof[k]
            for k in ("count", "folders", "pages", "extra_shared_folder_queries", "multi_parent_narrowed", "complete", "observed_at")
            if k in proof
        }

    # Preview inventory application first (always rolls back).
    if manifest_path.is_file() and (effective_mode == "full" or proof is not None):
        with closing(body_store.connect(db_path, readonly=False)) as db:
            preview_facts = inventory.apply_inventory(
                db, args.run, manifest_path, full=(effective_mode == "full"), preview=True
            )
        inv_stats["preview_facts"] = preview_facts
        if effective_mode == "full":
            not_seen = int(preview_facts.get("not_seen", 0))
            limit_not_seen = max(50, int(existing_listed * args.max_not_seen_ratio))
            if not_seen > limit_not_seen and not args.allow_mass_not_seen:
                raise RuntimeError(
                    f"Mass not_seen guardrail triggered: not_seen={not_seen} > limit={limit_not_seen}"
                )
    else:
        inv_stats["preview_facts"] = {"unchanged": 0, "new": 0, "changed": 0}

    if not apply_mode:
        triage_plan_path = work_dir / f"triage_plan_{args.run}.jsonl"
        triage_report = subtree_triage.evaluate(
            db_path, mode="safe", probe_from_db=True, emit_plan_path=triage_plan_path
        )
        with closing(body_store.connect(db_path, readonly=True)) as db:
            cands, by_fmt, by_state = _select_delta_candidates(
                db, triage_plan_path, inventory_mod=inventory
            )
        summary = {
            "mode": "dry-run",
            "run_id": args.run,
            "requested_inventory_mode": requested_mode,
            "effective_inventory_mode": effective_mode,
            "fallback_reason": fallback_reason,
            "observed_utc": _utc_now_iso(),
            "elapsed_seconds": round(time.monotonic() - t0, 2),
            "inventory": inv_stats,
            "delta_candidates_before_inventory_commit": {
                "total": len(cands),
                "by_format": by_fmt,
                "by_queue_state": by_state,
            },
            "triage_actionable_pending": triage_report.get("plan_items_emitted", 0),
            "not_seen_incremental_candidates": len(not_seen_keys_inc),
        }
        _write_json_0600(work_dir / f"summary_{args.run}_dryrun.json", summary)
        return summary

    # --apply: Commit inventory sweep
    with closing(body_store.connect(db_path, readonly=False)) as db:
        if manifest_path.is_file() and (effective_mode == "full" or proof is not None):
            inv_stats["applied_facts"] = inventory.apply_inventory(
                db, args.run, manifest_path, full=(effective_mode == "full"), preview=False
            )
        else:
            with db:
                body_store.start_run(db, args.run, "Periodic incremental Drive catalog update")
            inv_stats["applied_facts"] = {"noop": 1}

        if effective_mode == "incremental" and not_seen_keys_inc:
            with db:
                db.executemany(
                    "INSERT OR REPLACE INTO inventory_status VALUES(?,?,'not_seen','差分更新でゴミ箱または対象外を確認')",
                    [(k, args.run) for k in not_seen_keys_inc],
                )
            inv_stats["applied_facts"]["not_seen_marked"] = len(not_seen_keys_inc)

    # Phase 2: Subtree triage & delta extraction (plus 1 escalation re-pass for KEEP_PROBE hits)
    triage_plan_path = work_dir / f"triage_plan_{args.run}.jsonl"
    staged_path = work_dir / f"content_staged_{args.run}.jsonl"
    extraction_stats: dict = {"pass1": {}, "pass2": {}, "import_counts": {}}
    processed_keys: set[int] = set()

    for pass_name in ("pass1", "pass2"):
        subtree_triage.evaluate(
            db_path, mode="safe", probe_from_db=True, emit_plan_path=triage_plan_path
        )
        with closing(body_store.connect(db_path, readonly=True)) as db:
            cands, by_fmt, by_state = _select_delta_candidates(
                db, triage_plan_path, inventory_mod=inventory, exclude_keys=processed_keys
            )
        if not cands:
            extraction_stats[pass_name] = {"candidates": 0}
            break
        pass_staged = work_dir / f"content_staged_{args.run}_{pass_name}.jsonl"
        if pass_staged.exists():
            pass_staged.unlink()
        outcomes, ingested_meta = _extract_batch(
            cands,
            transport,
            pass_staged,
            scripts_dir,
            inventory_mod=inventory,
            workers=args.workers,
            tessdata_dir=args.tessdata,
            onnx_python=args.onnx_python,
        )
        # Merge into combined staging record for audit provenance.
        with staged_path.open("a", encoding="utf-8") as out_fh, pass_staged.open("r", encoding="utf-8") as in_fh:
            shutil.copyfileobj(in_fh, out_fh)
        os.chmod(staged_path, 0o600)
        with closing(body_store.connect(db_path, readonly=False)) as db:
            imp_counts = catalog.import_bodies(db, pass_staged, args.run, preview=False)
        extraction_stats[pass_name] = {
            "candidates": len(cands),
            "by_format": by_fmt,
            "by_queue_state": by_state,
            "outcomes": outcomes,
            "import_counts": imp_counts,
        }
        processed_keys.update(int(c["file_key"]) for c in cands)
        probe_hits = any(
            c["_triage_action"] == "KEEP_PROBE"
            and any(fk == int(c["file_key"]) and chars >= 80 for fk, _, chars in ingested_meta)
            for c in cands
        )
        if pass_name == "pass1" and not probe_hits:
            break

    # Phase 3: Vocabulary sync, deterministic unit tagging, evidence-1.5, incremental body_index
    with closing(body_store.connect(db_path, readonly=False)) as db:
        vocab_res = sync_vocabulary.sync_vocabulary(db, apply=True)
    unit_res = unit_tagging.apply_unit_tagging(db_path, apply=True)
    with closing(body_store.connect(db_path, readonly=False)) as db:
        classify_res = evidence_v15.assess(db, args.run, preview=False)
        index_build = body_index.build(db)
        index_verify = body_index.verify(db)
        if index_verify.get("pending", 0) != 0:
            raise RuntimeError(f"search_index.pending={index_verify['pending']} after build")
        manual_checked = _validate_manual_rows(db, local_fields)

    # Phase 4: Deep verification & run closure (avoid catalog.main stdout reconfiguration inside callers)
    with closing(body_store.connect(db_path, readonly=False)) as db:
        finish_result = catalog.verify(db, deep=True)
        with db:
            updated = db.execute(
                "UPDATE ingestion_runs SET state='closed',finish_utc=?,facts_json=? WHERE run_id=? AND state='open'",
                (body_store.stamp(), body_store.dumps(finish_result), args.run),
            ).rowcount
            if updated != 1:
                raise RuntimeError("Run missing or already closed during finish")
    if finish_result.get("verified") != "deep":
        raise RuntimeError("finish --deep did not return verified=deep")

    # Persist changes cursor ONLY after finish --deep succeeds.
    cursor_saved = False
    if args.cursor_file is not None and new_cursor_token:
        _write_json_0600(
            args.cursor_file.resolve(),
            {
                "startPageToken": new_cursor_token,
                "saved_utc": _utc_now_iso(),
                "run_id": args.run,
                "inventory_mode": effective_mode,
            },
        )
        cursor_saved = True

    rotation_info: dict = {}
    if args.backup_dir is not None:
        rotation_info = rotate_backups(args.backup_dir.resolve(), args.keep_backups)

    summary = {
        "mode": "apply",
        "run_id": args.run,
        "requested_inventory_mode": requested_mode,
        "effective_inventory_mode": effective_mode,
        "fallback_reason": fallback_reason,
        "observed_utc": _utc_now_iso(),
        "elapsed_seconds": round(time.monotonic() - t0, 2),
        "backup": backup_info,
        "backup_rotation": rotation_info,
        "cursor_saved": cursor_saved,
        "inventory": inv_stats,
        "extraction": extraction_stats,
        "vocabulary_sync": vocab_res,
        "unit_tagging": unit_res,
        "classification": classify_res,
        "search_index_build": index_build,
        "search_index_verify": index_verify,
        "manual_rows_validated": manual_checked,
        "finish_verify": finish_result,
    }
    _write_json_0600(work_dir / f"summary_{args.run}.json", summary)
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = _build_parser()
    args = ap.parse_args(argv)
    summary = run_periodic_update(args)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, sqlite3.Error, ValueError, RuntimeError) as exc:
        print(f"periodic_update_drive_catalog: {type(exc).__name__}: {str(exc)[:220]}", file=sys.stderr)
        raise SystemExit(2)
