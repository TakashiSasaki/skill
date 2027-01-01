#!/usr/bin/env python3
"""Deterministic, zero-LLM `unit` auto-tagging derived from subtree_triage.

Schema v4 contract (`local_fields.py`):
- `unit` is in `local_fields._SPECIAL` and MUST NOT be written into `active_tags`
  or `data["tags"]`.
- Canonical `unit` lives in:
  1. `files.find_unit` (Japanese label from `local_fields._UNITS`)
  2. `tags` (`axis='unit'`, `opt='unit.01'..'unit.06'`, FK-checked against `options`)
  3. `new_baselines.data["unit"]` (when a baseline JSON row exists)
  4. `current.search_text` (rebuilt via `local_fields.build_text`)
- Rows with manual edits (`current.revision > 0 OR current.data IS NOT NULL`)
  are NEVER modified.
- Existing non-empty `files.find_unit` values are preserved (normalizing legacy
  synonyms `'投稿の添付' -> '投稿・会話の添付'`, `'一括保存' -> '一括保存・合冊'`).
"""
from __future__ import annotations

import argparse
import collections
import json
from contextlib import closing
from pathlib import Path

import body_store as store
import local_fields as fields
import subtree_triage as st

UNIT_OPT_TO_LABEL = {
    "unit.01": "単体",
    "unit.02": "一式内の資料",
    "unit.03": "一式の部品",
    "unit.04": "投稿・会話の添付",
    "unit.05": "一括保存・合冊",
    "unit.06": "保留",
}
UNIT_LABEL_TO_OPT = {v: k for k, v in UNIT_OPT_TO_LABEL.items()}
LEGACY_UNIT_MAP = {
    "投稿の添付": "投稿・会話の添付",
    "一括保存": "一括保存・合冊",
}
ARCHIVE_EXTS = {"zip", "tar", "tgz", "gz", "7z", "rar", "mbox", "pst", "bak"}


def determine_unit(fr: st.FileRec, node: st.FolderNode | None) -> tuple[str, str]:
    """Return (unit_opt, unit_label) deterministically for one file."""
    fu = (fr.find_unit or "").strip()
    if fu:
        norm = LEGACY_UNIT_MAP.get(fu, fu)
        if norm in UNIT_LABEL_TO_OPT:
            return UNIT_LABEL_TO_OPT[norm], norm
    bk = node.bundle_kind if node else ""
    if bk in ("git_internals", "app_index_or_cache"):
        opt = "unit.03"
    elif bk in ("ide_or_code_project", "latex_project", "ebook_or_app_bundle"):
        if st._is_entry_file(fr) or fr.fmt in st.DOC_FORMATS:
            opt = "unit.02"
        else:
            opt = "unit.03"
    elif bk == "bulk_web_or_html_archive":
        opt = "unit.05" if fr.ext in ARCHIVE_EXTS else "unit.03"
    elif bk == "bulk_media_or_photo_dump":
        opt = "unit.02" if fr.fmt in st.DOC_FORMATS else "unit.05"
    elif fr.ext in ARCHIVE_EXTS:
        opt = "unit.05"
    else:
        opt = "unit.01"
    return opt, UNIT_OPT_TO_LABEL[opt]


def apply_unit_tagging(db_path: Path, *, apply: bool = False, source: str = st.VERSION) -> dict:
    """Assign deterministic `unit` across all non-manual files. Zero-PII aggregate output."""
    folders, files = st.load_catalog_readonly(db_path)
    roots = st.compute_rollups(folders)
    st.classify_folders(folders, roots)

    planned: list[tuple[int, str, str, str]] = []
    unit_counts: collections.Counter[str] = collections.Counter()
    for fr in files:
        node = folders.get(fr.parent_id)
        opt, label = determine_unit(fr, node)
        planned.append((fr.file_key, opt, label, (fr.find_unit or "").strip()))
        unit_counts[opt] += 1

    stats = collections.Counter()
    now = store.stamp()
    with closing(store.connect(db_path, readonly=not apply)) as con:
        tokens = fields.load_tokens(con)
        manual_keys = {
            r[0]
            for r in con.execute("SELECT file_key FROM current WHERE revision > 0 OR data IS NOT NULL")
        }
        existing_unit_tags = {
            r[0] for r in con.execute("SELECT DISTINCT file_key FROM tags WHERE axis = 'unit'")
        }
        baseline_rows = {
            r[0]: r[1] for r in con.execute("SELECT file_key, data FROM new_baselines")
        }

        if apply:
            con.execute("BEGIN IMMEDIATE")
        try:
            files_updates: list[tuple[str, int]] = []
            tag_inserts: list[tuple] = []
            baseline_updates: list[tuple[str, int]] = []
            refresh_keys: list[int] = []

            for fk, opt, label, old_fu in planned:
                if fk in manual_keys:
                    stats["skipped_manual"] += 1
                    continue
                changed = False
                if old_fu != label:
                    if not old_fu or old_fu in LEGACY_UNIT_MAP:
                        files_updates.append((label, fk))
                        stats["files_find_unit_updated"] += 1
                        changed = True
                if fk not in existing_unit_tags:
                    tag_inserts.append((fk, "unit", opt, "", 0, "自動候補", source, now))
                    existing_unit_tags.add(fk)
                    stats["tags_inserted"] += 1
                raw_b = baseline_rows.get(fk)
                if raw_b is not None:
                    data = json.loads(raw_b)
                    if data.get("unit") != label:
                        data["unit"] = label
                        fields._validate(data, tokens)
                        baseline_updates.append((store.dumps(data), fk))
                        stats["baselines_updated"] += 1
                        changed = True
                if changed:
                    refresh_keys.append(fk)

            if apply:
                if files_updates:
                    con.executemany("UPDATE files SET find_unit = ? WHERE file_key = ?", files_updates)
                if tag_inserts:
                    con.executemany(
                        """INSERT INTO tags(file_key, axis, opt, value, position, status, source, checked_at)
                           VALUES(?, ?, ?, ?, ?, ?, ?, ?)""",
                        tag_inserts,
                    )
                if baseline_updates:
                    con.executemany("UPDATE new_baselines SET data = ? WHERE file_key = ?", baseline_updates)
                if refresh_keys:
                    BATCH = 500
                    for i in range(0, len(refresh_keys), BATCH):
                        chunk = refresh_keys[i : i + BATCH]
                        ph = ",".join("?" for _ in chunk)
                        rows = con.execute(
                            f"""SELECT f.*, c.data AS c_data, b.data AS b_data
                                FROM files f JOIN current c USING(file_key)
                                LEFT JOIN new_baselines b USING(file_key)
                                WHERE f.file_key IN ({ph}) AND c.revision = 0 AND c.data IS NULL""",
                            chunk,
                        ).fetchall()
                        search_updates = []
                        for row in rows:
                            saved = row["b_data"]
                            data = json.loads(saved) if saved is not None else fields.original(con, row)
                            txt = fields.build_text(fields.static_text(row), data, tokens)
                            search_updates.append((txt, row["file_key"]))
                        if search_updates:
                            con.executemany("UPDATE current SET search_text = ? WHERE file_key = ?", search_updates)
                            stats["search_text_refreshed"] += len(search_updates)
                # Invariant check: unit must never appear in active_tags
                bad = con.execute("SELECT COUNT(*) FROM active_tags WHERE axis = 'unit'").fetchone()[0]
                if bad:
                    raise ValueError(f"Schema violation: active_tags contains {bad} unit rows")
                con.commit()
        except BaseException:
            if apply and con.in_transaction:
                con.rollback()
            raise

    return {
        "total_files": len(planned),
        "applied": apply,
        "source": source,
        "unit_distribution": {
            k: {"label": UNIT_OPT_TO_LABEL[k], "count": unit_counts[k]}
            for k in sorted(UNIT_OPT_TO_LABEL)
        },
        "changes": dict(stats),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Deterministic unit auto-tagging from subtree_triage.")
    ap.add_argument("--db", required=True, type=Path)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true", help="Read-only preview (default)")
    mode.add_argument("--apply", action="store_true", help="Apply updates to DB")
    args = ap.parse_args(argv)
    res = apply_unit_tagging(args.db, apply=args.apply)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
