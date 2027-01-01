"""Unit tests for vocabulary.json 1.1.0, VERSIONS.json, and sync_vocabulary.py."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
ASSETS = ROOT / "assets"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import body_store as store
import inventory
import sync_vocabulary


class VocabularyV11Tests(unittest.TestCase):
    def test_manifest_and_sha256_match(self):
        vocab_bytes = (ASSETS / "vocabulary.json").read_bytes()
        vocab = json.loads(vocab_bytes.decode("utf-8"))
        versions = json.loads((ASSETS / "VERSIONS.json").read_text(encoding="utf-8"))

        self.assertEqual(versions["vocabulary_version"], "1.1.0")
        self.assertEqual(versions["vocabulary_sha256"], hashlib.sha256(vocab_bytes).hexdigest())
        self.assertEqual(versions["active_rule_set"], "evidence-1.5")
        self.assertIn("evidence-1.4", versions["rule_set_compatibility"])
        self.assertIn("evidence-1.5", versions["rule_set_compatibility"])

        kind_ids = [k[0] for k in vocab["kinds"]]
        kind_names = [k[3] for k in vocab["kinds"]]
        self.assertEqual(len(kind_ids), 168)
        self.assertEqual(len(kind_ids), len(set(kind_ids)))
        self.assertEqual(len(kind_names), len(set(kind_names)))
        for expected in ("plan06", "notice09", "transaction12", "note05", "note06", "dataset06"):
            self.assertIn(expected, kind_ids)

    def test_rollup_map_and_axis_tiers_complete(self):
        vocab = json.loads((ASSETS / "vocabulary.json").read_text(encoding="utf-8"))
        pairs = {f"{k[1]}/{k[2]}" for k in vocab["kinds"]}
        self.assertEqual(set(vocab["rollup_map"].keys()), pairs)
        self.assertLess(len(set(vocab["rollup_map"].values())), len(pairs))

        all_axes = {a[0] for a in vocab["axes"]}
        tiers = vocab["axis_tiers"]
        covered = (
            set(tiers["tier1_core_auto"]["axes"])
            | set(tiers["tier2_semi_auto_keyword"]["axes"])
            | set(tiers["tier3_manual_dormant"]["axes"])
        )
        self.assertEqual(covered, all_axes)
        self.assertEqual(len(all_axes), 27)
        self.assertEqual(set(tiers["tier3_manual_dormant"]["demoted_from_auto"]), {"fill", "contents"})

    def test_fresh_db_init_and_idempotent_sync(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "fresh.sqlite3"
            inventory.create(db)
            with closing(store.connect(db, readonly=False)) as con:
                self.assertEqual(con.execute("SELECT COUNT(*) FROM kinds").fetchone()[0], 168)
                res1 = sync_vocabulary.sync_vocabulary(con, apply=True)
                self.assertEqual(res1["inserted"]["kinds"], 0)
                self.assertEqual(
                    con.execute("SELECT value FROM settings WHERE name='vocabulary_version'").fetchone()[0],
                    "1.1.0",
                )
                # Simulate older DB missing one v1.1 kind and verify sync restores it
                con.execute("DELETE FROM aliases WHERE kind='plan06'")
                con.execute("DELETE FROM kinds WHERE kind='plan06'")
                con.commit()
                self.assertEqual(con.execute("SELECT COUNT(*) FROM kinds").fetchone()[0], 167)
                res_prev = sync_vocabulary.sync_vocabulary(con, apply=False)
                self.assertEqual(res_prev["inserted"]["kinds"], 1)
                self.assertEqual(con.execute("SELECT COUNT(*) FROM kinds").fetchone()[0], 167)
                res_apply = sync_vocabulary.sync_vocabulary(con, apply=True)
                self.assertEqual(res_apply["inserted"]["kinds"], 1)
                self.assertEqual(con.execute("SELECT COUNT(*) FROM kinds").fetchone()[0], 168)


if __name__ == "__main__":
    unittest.main()
