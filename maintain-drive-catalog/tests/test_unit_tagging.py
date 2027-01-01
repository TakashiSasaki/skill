"""Unit tests for deterministic unit auto-tagging (`scripts/unit_tagging.py`)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import body_store as store
import inventory
import local_fields as fields
import unit_tagging


class UnitTaggingTests(unittest.TestCase):
    def _seed_db(self, db: Path):
        inventory.create(db)
        with closing(store.connect(db, readonly=False)) as con:
            tokens = fields.load_tokens(con)
            con.execute(
                "INSERT INTO folders VALUES('root',NULL,'マイドライブ','マイドライブ',0,0,'2027-01-01T00:00:00+00:00','2027-01-01T00:00:00+00:00',1,1)"
            )
            con.execute(
                "INSERT INTO folders VALUES('gitf','root','.git','マイドライブ / .git',0,1,'2027-01-01T00:00:00+00:00','2027-01-01T00:00:00+00:00',1,1)"
            )
            con.execute(
                "INSERT INTO folders VALUES('proj','root','myproj','マイドライブ / myproj',0,1,'2027-01-01T00:00:00+00:00','2027-01-01T00:00:00+00:00',1,1)"
            )
            rows = [
                # 1: standalone doc
                (1, "d1", "root", "notes.pdf", "pdf", "pdf", "", "", "未分類"),
                # 2: git internal object
                (2, "d2", "gitf", "a" * 40, "other", "", "", "", "未分類"),
                # 3: legacy find_unit synonym -> normalized
                (3, "d3", "root", "pack.bin", "other", "bin", "", "一括保存", "未分類"),
                # 4: project entry file
                (4, "d4", "proj", "README.md", "text", "md", "", "", "未分類"),
                # 5: project source file
                (5, "d5", "proj", "app.py", "code", "py", "", "", "未分類"),
                # 6: archive outside bundle
                (6, "d6", "root", "backup.zip", "zip", "zip", "", "", "未分類"),
                # 7: manual edit row (must NOT be overwritten)
                (7, "d7", "root", "manual.pdf", "pdf", "pdf", "", "", "調査候補"),
            ]
            # Extra files inside gitf/objects and proj so subtree_triage classifies bundles cleanly
            con.execute(
                "INSERT INTO folders VALUES('gitobj','gitf','objects','マイドライブ / .git / objects',0,2,'2027-01-01T00:00:00+00:00','2027-01-01T00:00:00+00:00',1,1)"
            )
            con.execute(
                "INSERT INTO folders VALUES('gitab','gitobj','ab','マイドライブ / .git / objects / ab',0,3,'2027-01-01T00:00:00+00:00','2027-01-01T00:00:00+00:00',1,1)"
            )
            for fk, did, pid, title, fc, ext, pk, fu, st in rows:
                con.execute(
                    """INSERT INTO files(file_key,drive_file_id,parent_id,title,path,mime_type,modified_utc,created_utc,size_bytes,shared,initial_status,format_code,extension,find_unit)
                       VALUES(?,?,?,?,?,?,?,?,100,0,?,?,?,?)""",
                    (fk, did, pid, title, "マイドライブ", "application/octet-stream", "2027-01-01T00:00:00+00:00", "2027-01-01T00:00:00+00:00", st, fc, ext, fu),
                )
                con.execute("INSERT INTO current(file_key,status,topic,search_text) VALUES(?,?,'','')", (fk, st))
            # Add .project marker to proj
            con.execute(
                """INSERT INTO files(file_key,drive_file_id,parent_id,title,path,mime_type,modified_utc,created_utc,size_bytes,shared,initial_status,format_code,extension,find_unit)
                   VALUES(8,'d8','proj','.project','マイドライブ','text/xml','2027-01-01T00:00:00+00:00','2027-01-01T00:00:00+00:00',50,0,'未分類','code','project','')"""
            )
            con.execute("INSERT INTO current(file_key,status,topic,search_text) VALUES(8,'未分類','','')")
            # Mark file 7 as manually edited
            con.execute("UPDATE current SET revision=1, data='{}' WHERE file_key=7")
            # Seed a git hex object in gitab
            con.execute(
                """INSERT INTO files(file_key,drive_file_id,parent_id,title,path,mime_type,modified_utc,created_utc,size_bytes,shared,initial_status,format_code,extension,find_unit)
                   VALUES(9,'d9','gitab','%s','マイドライブ','application/octet-stream','2027-01-01T00:00:00+00:00','2027-01-01T00:00:00+00:00',50,0,'未分類','other','','')"""
                % ("b" * 38)
            )
            con.execute("INSERT INTO current(file_key,status,topic,search_text) VALUES(9,'未分類','','')")
            con.commit()

    def test_unit_tagging_preview_apply_and_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "u.sqlite3"
            self._seed_db(db)

            prev = unit_tagging.apply_unit_tagging(db, apply=False)
            self.assertFalse(prev["applied"])
            with closing(store.connect(db, readonly=True)) as con:
                self.assertEqual(con.execute("SELECT COUNT(*) FROM tags WHERE axis='unit'").fetchone()[0], 0)

            res1 = unit_tagging.apply_unit_tagging(db, apply=True)
            self.assertTrue(res1["applied"])
            self.assertEqual(res1["changes"]["skipped_manual"], 1)

            with closing(store.connect(db, readonly=True)) as con:
                fu = dict(con.execute("SELECT file_key, find_unit FROM files").fetchall())
                self.assertEqual(fu[1], "単体")
                self.assertEqual(fu[3], "一括保存・合冊")
                self.assertEqual(fu[4], "一式内の資料")
                self.assertEqual(fu[5], "一式の部品")
                self.assertEqual(fu[6], "一括保存・合冊")
                self.assertEqual(fu[7], "")  # manual row untouched
                # unit must NEVER enter active_tags
                self.assertEqual(con.execute("SELECT COUNT(*) FROM active_tags WHERE axis='unit'").fetchone()[0], 0)
                # tags(axis='unit') populated for all non-manual files
                self.assertEqual(con.execute("SELECT COUNT(*) FROM tags WHERE axis='unit'").fetchone()[0], 8)
                self.assertIsNone(con.execute("PRAGMA foreign_key_check").fetchone())

            # Second run must be a no-op
            res2 = unit_tagging.apply_unit_tagging(db, apply=True)
            self.assertEqual(res2["changes"].get("files_find_unit_updated", 0), 0)
            self.assertEqual(res2["changes"].get("tags_inserted", 0), 0)


if __name__ == "__main__":
    unittest.main()
