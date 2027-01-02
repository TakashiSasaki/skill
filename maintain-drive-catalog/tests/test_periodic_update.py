"""Offline unit tests for periodic_update_drive_catalog.py using mocked Drive transport."""
from __future__ import annotations

import argparse
from contextlib import closing
import importlib.util
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
OPS_SCRIPTS = ROOT.parent / "google-drive-catalog-ops" / "scripts"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import body_store  # noqa: E402
import inventory  # noqa: E402

_SPEC = importlib.util.spec_from_file_location(
    "periodic_update_drive_catalog",
    OPS_SCRIPTS / "periodic_update_drive_catalog.py",
)
assert _SPEC and _SPEC.loader
periodic = importlib.util.module_from_spec(_SPEC)
sys.modules["periodic_update_drive_catalog"] = periodic
_SPEC.loader.exec_module(periodic)


def _make_minimal_docx(path: Path, body_text: str) -> bytes:
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '</Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        '</Relationships>'
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:body><w:p><w:r><w:t>{body_text}</w:t></w:r></w:p></w:body></w:document>'
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)
    data = buf.getvalue()
    path.write_bytes(data)
    return data


class FakeDriveTransport:
    def __init__(self, *, root_id: str, files: list[dict], changes: list[dict] | None = None,
                 start_token: str = "tok_1", new_token: str = "tok_2",
                 exports: dict[str, bytes] | None = None,
                 media: dict[str, bytes] | None = None,
                 files_by_id: dict[str, dict] | None = None,
                 folder_children: dict[str, list[dict]] | None = None,
                 changes_http_error: int | None = None):
        self.root_id = root_id
        self.files = files
        self.changes = changes or []
        self.start_token = start_token
        self.new_token = new_token
        self.exports = exports or {}
        self.media = media or {}
        self.files_by_id = files_by_id or {f["id"]: f for f in files}
        self.folder_children = folder_children or {}
        self.changes_http_error = changes_http_error

    def get_json(self, path: str, params: dict | None = None, *, timeout: int = 60) -> dict:
        params = params or {}
        if path == "/files/root":
            return {"id": self.root_id, "name": "My Drive", "mimeType": periodic.FOLDER_MIME, "trashed": False}
        if path == "/changes/startPageToken":
            return {"startPageToken": self.start_token}
        if path == "/changes":
            if self.changes_http_error:
                raise periodic.DriveHTTPError(self.changes_http_error, "invalid")
            return {"changes": self.changes, "newStartPageToken": self.new_token}
        if path == "/files":
            q = params.get("q", "")
            if "in parents" in q:
                for fid, children in self.folder_children.items():
                    if f"'{fid}'" in q:
                        return {"files": children, "incompleteSearch": False}
                return {"files": [], "incompleteSearch": False}
            return {"files": self.files, "incompleteSearch": False}
        if path.startswith("/files/"):
            fid = path.split("/files/", 1)[1]
            if fid in self.files_by_id:
                return dict(self.files_by_id[fid])
            raise periodic.DriveHTTPError(404, "notFound")
        raise AssertionError(f"Unexpected path: {path}")

    def download_to_file(self, path: str, dest: Path, params: dict | None = None, **kwargs):
        import hashlib
        params = params or {}
        if path.endswith("/export"):
            fid = path.split("/files/", 1)[1].split("/export", 1)[0]
            data = self.exports[fid]
        else:
            fid = path.split("/files/", 1)[1]
            data = self.media[fid]
        dest.write_bytes(data)
        return len(data), hashlib.sha256(data).hexdigest()


class PeriodicUpdateTests(unittest.TestCase):
    def _seed_db(self, db_path: Path, root_id: str = "ROOT_ID_1") -> None:
        inventory.create(db_path)
        with tempfile.NamedTemporaryFile("wb", suffix=".jsonl", delete=False) as tf:
            manifest = Path(tf.name)
        manifest.unlink()
        try:
            inventory.write_manifest(
                manifest,
                [
                    {"id": root_id, "name": "マイドライブ", "mimeType": periodic.FOLDER_MIME},
                    {
                        "id": "OLD_FILE_1",
                        "name": "existing.txt",
                        "parents": [root_id],
                        "mimeType": "text/plain",
                        "modifiedTime": "2026-12-30T00:00:00Z",
                        "size": "12",
                        "shared": 0,
                    },
                    {
                        "id": "OLD_FILE_2",
                        "name": "gone.txt",
                        "parents": [root_id],
                        "mimeType": "text/plain",
                        "modifiedTime": "2026-12-30T00:00:00Z",
                        "size": "12",
                        "shared": 0,
                    },
                ],
                root_id,
                complete=True,
                observed_at="2026-12-31T00:00:00+00:00",
            )
            with closing(body_store.connect(db_path)) as db:
                inventory.apply_inventory(db, "SEED_01", manifest, full=True, preview=False)
                with db:
                    db.execute("UPDATE ingestion_runs SET state='closed' WHERE run_id='SEED_01'")
        finally:
            manifest.unlink(missing_ok=True)

    def _make_args(self, tmp: Path, **overrides) -> argparse.Namespace:
        defaults = dict(
            db=tmp / "WORK.sqlite3",
            work_dir=tmp / "work",
            backup_dir=tmp / "backups",
            scripts_dir=SCRIPTS,
            run="PERIODIC_TEST_01",
            inventory_mode="full",
            cursor_file=tmp / "cursor.json",
            keep_backups=2,
            require_mount=None,
            onnx_python=None,
            tessdata=None,
            workers=1,
            max_not_seen_ratio=0.05,
            allow_mass_not_seen=False,
            quota_project="",
            dry_run=False,
            apply=True,
        )
        defaults.update(overrides)
        return argparse.Namespace(**defaults)

    def test_full_sweep_filters_scope_extracts_export_and_rotates_backups(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            db_path = tmp / "WORK.sqlite3"
            bdir = tmp / "backups"
            bdir.mkdir(mode=0o700)
            self._seed_db(db_path)

            # Seed 2 older backups to verify --keep-backups 2 prunes the oldest.
            old_b1 = bdir / "WORK.pre-old1.sqlite3"
            old_b2 = bdir / "WORK.pre-old2.sqlite3"
            old_b1.write_bytes(b"1")
            old_b2.write_bytes(b"2")
            os.utime(old_b1, (1000, 1000))
            os.utime(old_b2, (2000, 2000))

            docx_bytes = _make_minimal_docx(tmp / "sample.docx", "2027年1月2日 請求書 合計 10000円")
            fake = FakeDriveTransport(
                root_id="ROOT_ID_1",
                files=[
                    {
                        "id": "OLD_FILE_1",
                        "name": "existing.txt",
                        "parents": ["ROOT_ID_1"],
                        "mimeType": "text/plain",
                        "modifiedTime": "2026-12-30T00:00:00Z",
                        "size": "12",
                        "shared": False,
                    },
                    {
                        "id": "DOC_NEW_1",
                        "name": "sample_doc",
                        "parents": ["ROOT_ID_1"],
                        "mimeType": "application/vnd.google-apps.document",
                        "modifiedTime": "2027-01-02T01:00:00Z",
                        "shared": False,
                    },
                    {
                        "id": "SHORTCUT_1",
                        "name": "shortcut_to_ext",
                        "parents": ["ROOT_ID_1"],
                        "mimeType": periodic.SHORTCUT_MIME,
                        "modifiedTime": "2027-01-02T01:00:00Z",
                        "shortcutDetails": {"targetId": "EXT_FOLDER", "targetMimeType": periodic.FOLDER_MIME},
                    },
                    {
                        "id": "EXT_SHARED_FILE",
                        "name": "outside_root.txt",
                        "parents": ["EXT_FOLDER"],
                        "mimeType": "text/plain",
                        "modifiedTime": "2027-01-02T01:00:00Z",
                        "shared": True,
                    },
                    {
                        "id": "DRIVE_FILE_TD",
                        "name": "shared_drive.txt",
                        "parents": ["ROOT_ID_1"],
                        "driveId": "TEAM_DRIVE_1",
                        "mimeType": "text/plain",
                        "modifiedTime": "2027-01-02T01:00:00Z",
                    },
                    {
                        "id": "TRASHED_FILE",
                        "name": "trash.txt",
                        "parents": ["ROOT_ID_1"],
                        "trashed": True,
                        "mimeType": "text/plain",
                        "modifiedTime": "2027-01-02T01:00:00Z",
                    },
                ],
                exports={"DOC_NEW_1": docx_bytes},
                media={"OLD_FILE_1": b"hello world!"},
            )

            summary = periodic.run_periodic_update(self._make_args(tmp), transport=fake)
            self.assertEqual(summary["finish_verify"]["verified"], "deep")
            self.assertEqual(summary["search_index_verify"]["pending"], 0)
            self.assertTrue(summary["cursor_saved"])
            self.assertEqual(summary["backup_rotation"], {"kept": 2, "pruned": 1})
            self.assertFalse(old_b1.exists())
            self.assertTrue(old_b2.exists())

            with closing(body_store.connect(db_path, readonly=True)) as db:
                ids = {r[0] for r in db.execute("SELECT drive_file_id FROM files")}
                self.assertIn("DOC_NEW_1", ids)
                self.assertNotIn("EXT_SHARED_FILE", ids)
                self.assertNotIn("DRIVE_FILE_TD", ids)
                self.assertNotIn("TRASHED_FILE", ids)

                # OLD_FILE_2 disappeared -> marked not_seen
                avail = db.execute(
                    "SELECT v.availability FROM files f JOIN inventory_status v USING(file_key) WHERE f.drive_file_id='OLD_FILE_2'"
                ).fetchone()[0]
                self.assertEqual(avail, "not_seen")

                # Exported Google Doc MUST NOT store OOXML sha256 in content_records.sha256
                doc_rec = db.execute(
                    "SELECT r.sha256, r.chars FROM files f JOIN content_sources s USING(file_key) "
                    "JOIN content_records r USING(file_key, record_id) WHERE f.drive_file_id='DOC_NEW_1'"
                ).fetchone()
                self.assertIsNone(doc_rec[0])
                self.assertGreater(doc_rec[1], 10)

                # unit MUST NOT appear in active_tags
                unit_active = db.execute("SELECT COUNT(*) FROM active_tags WHERE axis='unit'").fetchone()[0]
                self.assertEqual(unit_active, 0)
                unit_tags = db.execute("SELECT COUNT(*) FROM tags WHERE axis='unit'").fetchone()[0]
                self.assertEqual(unit_tags, len(ids))

    def test_mass_not_seen_guard_aborts(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            db_path = tmp / "WORK.sqlite3"
            inventory.create(db_path)
            manifest = tmp / "seed.jsonl"
            rows = [{"id": "ROOT_ID_1", "name": "マイドライブ", "mimeType": periodic.FOLDER_MIME}]
            for idx in range(60):
                rows.append({
                    "id": f"F_{idx}",
                    "name": f"f_{idx}.txt",
                    "parents": ["ROOT_ID_1"],
                    "mimeType": "text/plain",
                    "modifiedTime": "2026-12-30T00:00:00Z",
                    "size": "5",
                })
            inventory.write_manifest(
                manifest, rows, "ROOT_ID_1", complete=True, observed_at="2026-12-31T00:00:00+00:00"
            )
            with closing(body_store.connect(db_path)) as db:
                inventory.apply_inventory(db, "SEED_MASS", manifest, full=True, preview=False)
                with db:
                    db.execute("UPDATE ingestion_runs SET state='closed' WHERE run_id='SEED_MASS'")

            fake = FakeDriveTransport(root_id="ROOT_ID_1", files=[])
            with self.assertRaises(RuntimeError) as ctx:
                periodic.run_periodic_update(self._make_args(tmp, apply=False), transport=fake)
            self.assertIn("Mass not_seen guardrail", str(ctx.exception))

    def test_incremental_changes_new_folder_modify_and_trash(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            db_path = tmp / "WORK.sqlite3"
            self._seed_db(db_path)
            cursor_file = tmp / "cursor.json"
            cursor_file.write_text(json.dumps({"startPageToken": "tok_init"}), encoding="utf-8")

            fake = FakeDriveTransport(
                root_id="ROOT_ID_1",
                files=[],
                changes=[
                    {
                        "fileId": "NEW_FOLDER",
                        "removed": False,
                        "file": {
                            "id": "NEW_FOLDER",
                            "name": "sub",
                            "parents": ["ROOT_ID_1"],
                            "mimeType": periodic.FOLDER_MIME,
                            "modifiedTime": "2027-01-02T02:00:00Z",
                        },
                    },
                    {
                        "fileId": "OLD_FILE_1",
                        "removed": False,
                        "file": {
                            "id": "OLD_FILE_1",
                            "name": "existing.txt",
                            "parents": ["ROOT_ID_1"],
                            "mimeType": "text/plain",
                            "modifiedTime": "2027-01-02T02:05:00Z",
                            "size": "15",
                        },
                    },
                    {
                        "fileId": "OLD_FILE_2",
                        "removed": True,
                    },
                ],
                folder_children={
                    "NEW_FOLDER": [
                        {
                            "id": "CHILD_TXT",
                            "name": "note.txt",
                            "parents": ["NEW_FOLDER"],
                            "mimeType": "text/plain",
                            "modifiedTime": "2027-01-02T02:01:00Z",
                            "size": "11",
                        }
                    ]
                },
                files_by_id={
                    "OLD_FILE_1": {
                        "id": "OLD_FILE_1",
                        "mimeType": "text/plain",
                        "modifiedTime": "2027-01-02T02:05:00Z",
                        "trashed": False,
                    },
                    "CHILD_TXT": {
                        "id": "CHILD_TXT",
                        "mimeType": "text/plain",
                        "modifiedTime": "2027-01-02T02:01:00Z",
                        "trashed": False,
                    },
                },
                media={
                    "OLD_FILE_1": b"updated content",
                    "CHILD_TXT": b"child notes",
                },
                new_token="tok_after",
            )

            summary = periodic.run_periodic_update(
                self._make_args(tmp, inventory_mode="incremental", cursor_file=cursor_file, run="INC_01"),
                transport=fake,
            )
            self.assertEqual(summary["effective_inventory_mode"], "incremental")
            self.assertEqual(summary["finish_verify"]["verified"], "deep")
            saved_cursor = json.loads(cursor_file.read_text(encoding="utf-8"))
            self.assertEqual(saved_cursor["startPageToken"], "tok_after")

            with closing(body_store.connect(db_path, readonly=True)) as db:
                ids = {r[0] for r in db.execute("SELECT drive_file_id FROM files")}
                self.assertIn("CHILD_TXT", ids)
                avail_old2 = db.execute(
                    "SELECT v.availability FROM files f JOIN inventory_status v USING(file_key) WHERE f.drive_file_id='OLD_FILE_2'"
                ).fetchone()[0]
                self.assertEqual(avail_old2, "not_seen")
                raw_sha = db.execute(
                    "SELECT r.sha256 FROM files f JOIN content_sources s USING(file_key) "
                    "JOIN content_records r USING(file_key, record_id) WHERE f.drive_file_id='CHILD_TXT'"
                ).fetchone()[0]
                self.assertIsNotNone(raw_sha)


if __name__ == "__main__":
    unittest.main()
