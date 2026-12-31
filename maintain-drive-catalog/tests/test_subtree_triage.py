"""Synthetic unit tests for subtree_triage.py (0.2.0)."""
from __future__ import annotations

import contextlib
import io
import json
import os
import sqlite3
import stat
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import subtree_triage as st


def _make_fixture_db(
    path: Path,
    *,
    include_content_tables: bool = False,
    db_probes: dict[str, tuple[int, str]] | None = None,
) -> dict[str, int]:
    """Build a synthetic zero-PII catalog fixture covering all 7 bundle kinds."""
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE folders(
            folder_id TEXT PRIMARY KEY,
            parent_id TEXT,
            title TEXT NOT NULL,
            depth INTEGER NOT NULL,
            shared INTEGER DEFAULT 0
        );
        CREATE TABLE files(
            file_key INTEGER PRIMARY KEY,
            parent_id TEXT,
            title TEXT,
            format_code TEXT,
            extension TEXT,
            size_bytes INTEGER,
            find_unit TEXT
        );
        CREATE TABLE content_queue(
            file_key INTEGER PRIMARY KEY,
            state TEXT NOT NULL
        );
        CREATE TABLE active_kinds(
            file_key INTEGER,
            kind TEXT NOT NULL
        );
        CREATE TABLE current(
            file_key INTEGER PRIMARY KEY,
            status TEXT
        );
        """
    )
    if include_content_tables:
        conn.executescript(
            """
            CREATE TABLE content_records(
                record_id INTEGER PRIMARY KEY,
                file_key INTEGER NOT NULL,
                extraction_state TEXT NOT NULL,
                chars INTEGER NOT NULL
            );
            CREATE TABLE content_sources(
                file_key INTEGER PRIMARY KEY,
                record_id INTEGER NOT NULL
            );
            """
        )

    folders = [
        ("root", None, "My Drive", 0),
        # 1. Git internals
        ("repo", "root", "myrepo", 1),
        ("git_dir", "repo", ".git", 2),
        ("git_objs", "git_dir", "objects", 3),
        ("git_hooks", "git_dir", "hooks", 3),
        # 2. App index/cache
        ("cache_dir", "root", "app_data", 1),
        # 3. Eclipse/Java project (ide_or_code_project)
        ("java_proj", "root", "eclipse_app", 1),
        ("java_src", "java_proj", "src", 2),
        ("java_set", "java_proj", ".settings", 2),
        # 4. Visual Studio solution (ide_or_code_project + bin/obj SKIP override)
        ("vs_sol", "root", "MySolution", 1),
        ("vs_proj", "vs_sol", "App", 2),
        ("vs_bin", "vs_proj", "bin", 3),
        ("vs_obj", "vs_proj", "obj", 3),
        # 5. LaTeX project (latex_project)
        ("tex_dir", "root", "paper", 1),
        # 6. Ebook / app bundle (ebook_or_app_bundle)
        ("ebook_dir", "root", "ebook_shelf", 1),
        # 7. Bulk HTML archive (bulk_web_or_html_archive: 200 html)
        ("html_dump", "root", "saved_pages", 1),
        # 8. Bulk media/photo dump (bulk_media_or_photo_dump: 50 jpg)
        ("photo_dump", "root", "camera_roll", 1),
        # 9. Second bulk media dump for mixed probe scenarios (25 jpg)
        ("photo_dump_2", "root", "trip_photos", 1),
        # 10. Small receipt folder (4 jpg -> stays INDIVIDUAL_REVIEW)
        ("receipts", "root", "receipts_2026", 1),
    ]
    conn.executemany(
        "INSERT INTO folders(folder_id,parent_id,title,depth) VALUES(?,?,?,?)",
        folders,
    )

    fk = 1
    key_by_name: dict[str, int] = {}

    def add(pid: str, title: str, fmt: str, ext: str, size: int = 50000, q: str = "pending", kind: str | None = None) -> int:
        nonlocal fk
        conn.execute(
            "INSERT INTO files VALUES(?,?,?,?,?,?,NULL)",
            (fk, pid, title, fmt, ext, size),
        )
        conn.execute("INSERT INTO content_queue VALUES(?,?)", (fk, q))
        conn.execute("INSERT INTO current VALUES(?,?)", (fk, "未分類"))
        if kind:
            conn.execute("INSERT INTO active_kinds VALUES(?,?)", (fk, kind))
        cur = fk
        key_by_name[f"{pid}/{title}"] = cur
        fk += 1
        return cur

    # 1. Git internals
    for i in range(5):
        add("git_objs", f"{i:038x}", "other", "", 500, "deferred")
    for name in ("pre-commit.sample", "post-update.sample", "applypatch-msg.sample"):
        add("git_hooks", name, "code", "sample", 400, "deferred")

    # 2. App index/cache (12 v1_indexcache files)
    for i in range(12):
        add("cache_dir", f"idx_{i}.v1_indexcache", "other", "v1_indexcache", 2000, "deferred")

    # 3. Eclipse/Java project
    add("java_proj", ".project", "data", "project", 800, "pending")
    add("java_proj", ".classpath", "data", "classpath", 600, "pending")
    add("java_proj", "README.md", "text", "md", 1200, "ok")
    add("java_proj", "spec.pdf", "pdf", "pdf", 90000, "ok", kind="report01")
    add("java_src", "Main.java", "code", "java", 3000, "deferred")
    add("java_set", "org.eclipse.jdt.core.prefs", "data", "prefs", 500, "pending")

    # 4. Visual Studio solution
    add("vs_sol", "MySolution.sln", "data", "sln", 1000, "pending")
    add("vs_proj", "App.csproj", "data", "csproj", 1200, "pending")
    add("vs_proj", "Program.cs", "code", "cs", 2000, "deferred")
    add("vs_bin", "App.dll", "other", "dll", 15000, "deferred")
    add("vs_obj", "project.assets.json", "data", "json", 1200, "deferred")

    # 5. LaTeX project
    add("tex_dir", "main.tex", "text", "tex", 8000, "ok")
    add("tex_dir", "main.aux", "other", "aux", 1200, "deferred")
    add("tex_dir", "main.bbl", "other", "bbl", 2200, "deferred")
    add("tex_dir", "main.pdf", "pdf", "pdf", 120000, "ok", kind="pub02")

    # 6. Ebook / app bundle (6 ebook files + README + protected PDF)
    add("ebook_dir", "README.txt", "text", "txt", 900, "pending")
    add("ebook_dir", "errata.pdf", "pdf", "pdf", 45000, "pending", kind="pub01")
    for i in range(6):
        add("ebook_dir", f"book_{i:02d}.epub", "other", "epub", 350000, "deferred")

    # 7. Bulk HTML archive (200 html + index.html)
    add("html_dump", "index.html", "code", "html", 5000, "pending")
    for i in range(199):
        add("html_dump", f"page_{i:03d}.html", "code", "html", 4000, "pending")

    # 8. Bulk photo dump 1 (50 IMG_*.jpg)
    for i in range(50):
        add("photo_dump", f"IMG_{i:04d}.jpg", "image", "jpg", 300000, "pending")

    # 9. Bulk photo dump 2 (25 DSC_*.jpg)
    for i in range(25):
        add("photo_dump_2", f"DSC_{i:04d}.jpg", "image", "jpg", 280000, "pending")

    # 10. Small receipt folder (4 jpg)
    for i in range(4):
        add("receipts", f"receipt_{i}.jpg", "image", "jpg", 250000, "pending", kind="transaction02")

    if include_content_tables and db_probes:
        rid = 1
        for label, (chars, state) in db_probes.items():
            f_key = key_by_name[label]
            conn.execute(
                "INSERT INTO content_records(record_id,file_key,extraction_state,chars) VALUES(?,?,?,?)",
                (rid, f_key, state, chars),
            )
            conn.execute("INSERT INTO content_sources(file_key,record_id) VALUES(?,?)", (f_key, rid))
            if state in ("ok", "partial", "empty", "structure"):
                conn.execute("UPDATE content_queue SET state=? WHERE file_key=?", (state, f_key))
            rid += 1

    conn.commit()
    conn.close()
    return key_by_name


class SubtreeTriageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        self.db_path = self.tmp_path / "fixture.sqlite3"
        self.keys = _make_fixture_db(self.db_path, include_content_tables=False)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_all_seven_bundle_kinds_and_receipt_preservation(self) -> None:
        folders, files = st.load_catalog_readonly(self.db_path)
        roots = st.compute_rollups(folders)
        br = st.classify_folders(folders, roots, mode="safe")
        actions = st.assign_file_actions(folders, protect_docs=True)

        # 1. git_internals
        self.assertEqual(folders["git_dir"].bundle_kind, "git_internals")
        self.assertEqual(folders["git_dir"].policy, st.POLICY_SKIP)
        self.assertEqual(folders["git_objs"].policy, st.POLICY_SKIP)
        self.assertEqual(folders["git_hooks"].policy, st.POLICY_SKIP)
        # 2. app_index_or_cache
        self.assertEqual(folders["cache_dir"].bundle_kind, "app_index_or_cache")
        self.assertEqual(folders["cache_dir"].policy, st.POLICY_SKIP)
        # 3. ide_or_code_project (Eclipse + VS with bin/obj SKIP override)
        self.assertEqual(folders["java_proj"].bundle_kind, "ide_or_code_project")
        self.assertEqual(folders["java_proj"].policy, st.POLICY_MANIFEST)
        self.assertEqual(folders["java_set"].policy, st.POLICY_MANIFEST)
        self.assertEqual(folders["vs_sol"].policy, st.POLICY_MANIFEST)
        self.assertEqual(folders["vs_bin"].policy, st.POLICY_SKIP)
        self.assertEqual(folders["vs_obj"].policy, st.POLICY_SKIP)
        # 4. latex_project
        self.assertEqual(folders["tex_dir"].bundle_kind, "latex_project")
        self.assertEqual(folders["tex_dir"].policy, st.POLICY_MANIFEST)
        # 5. ebook_or_app_bundle
        self.assertEqual(folders["ebook_dir"].bundle_kind, "ebook_or_app_bundle")
        self.assertEqual(folders["ebook_dir"].policy, st.POLICY_MANIFEST)
        # 6. bulk_web_or_html_archive
        self.assertEqual(folders["html_dump"].bundle_kind, "bulk_web_or_html_archive")
        self.assertEqual(folders["html_dump"].policy, st.POLICY_SAMPLE)
        # 7. bulk_media_or_photo_dump (safe mode -> PROBE_SAMPLE)
        self.assertEqual(folders["photo_dump"].bundle_kind, "bulk_media_or_photo_dump")
        self.assertEqual(folders["photo_dump"].policy, st.POLICY_PROBE_SAMPLE)
        self.assertEqual(folders["photo_dump_2"].bundle_kind, "bulk_media_or_photo_dump")
        self.assertEqual(folders["photo_dump_2"].policy, st.POLICY_PROBE_SAMPLE)

        by_title = {f.title_l: actions[f.file_key][0] for f in files}
        self.assertEqual(by_title["readme.md"], st.ACT_KEEP_ENTRY)
        self.assertEqual(by_title["spec.pdf"], st.ACT_KEEP_ENTRY)
        self.assertEqual(by_title[".project"], st.ACT_KEEP_ENTRY)
        self.assertEqual(by_title["main.java"], st.ACT_DEFER_COMPONENT)
        self.assertEqual(by_title["org.eclipse.jdt.core.prefs"], st.ACT_DEFER_COMPONENT)
        self.assertEqual(by_title["mysolution.sln"], st.ACT_KEEP_ENTRY)
        self.assertEqual(by_title["program.cs"], st.ACT_DEFER_COMPONENT)
        self.assertEqual(by_title["app.dll"], st.ACT_SKIP)
        self.assertEqual(by_title["main.tex"], st.ACT_KEEP_ENTRY)
        self.assertEqual(by_title["main.pdf"], st.ACT_KEEP_ENTRY)
        self.assertEqual(by_title["main.aux"], st.ACT_DEFER_COMPONENT)
        self.assertEqual(by_title["readme.txt"], st.ACT_KEEP_ENTRY)
        self.assertEqual(by_title["errata.pdf"], st.ACT_KEEP_ENTRY)
        self.assertEqual(by_title["book_00.epub"], st.ACT_DEFER_COMPONENT)
        self.assertEqual(by_title["index.html"], st.ACT_KEEP_ENTRY)

        html_kept = [f for f in files if f.parent_id == "html_dump" and actions[f.file_key][0] in st.KEEP_ACTIONS]
        self.assertEqual(len(html_kept), 6)  # index.html + K=5

        # Small receipt folder (< bulk_media_min) stays INDIVIDUAL_REVIEW
        self.assertEqual(folders["receipts"].policy, st.POLICY_INDIVIDUAL)
        for i in range(4):
            self.assertEqual(by_title[f"receipt_{i}.jpg"], st.ACT_INDIVIDUAL)

        # Confirm all 7 bundle kinds are present in bundle_roots
        self.assertEqual(
            {bk for bk, _ in br.values()},
            {
                "git_internals",
                "app_index_or_cache",
                "ide_or_code_project",
                "latex_project",
                "ebook_or_app_bundle",
                "bulk_web_or_html_archive",
                "bulk_media_or_photo_dump",
            },
        )

    def test_safe_vs_aggressive_mode_for_bulk_media(self) -> None:
        # Safe mode: PROBE_SAMPLE with K=5 KEEP_PROBE and 45 DEFER_UNTIL_PROBE
        folders_s, files_s = st.load_catalog_readonly(self.db_path)
        st.classify_folders(folders_s, st.compute_rollups(folders_s), mode="safe")
        act_s = st.assign_file_actions(folders_s, probe_min_count=5)
        self.assertEqual(folders_s["photo_dump"].policy, st.POLICY_PROBE_SAMPLE)
        photo_acts_s = [act_s[f.file_key][0] for f in files_s if f.parent_id == "photo_dump"]
        self.assertEqual(photo_acts_s.count(st.ACT_KEEP_PROBE), 5)
        self.assertEqual(photo_acts_s.count(st.ACT_DEFER_UNTIL_PROBE), 45)

        # Aggressive mode: direct SAMPLE_ONLY with K=3 KEEP_SAMPLE and 47 DEFER_BULK_SAMPLE
        folders_a, files_a = st.load_catalog_readonly(self.db_path)
        st.classify_folders(folders_a, st.compute_rollups(folders_a), mode="aggressive")
        act_a = st.assign_file_actions(folders_a, media_sample_k=3)
        self.assertEqual(folders_a["photo_dump"].policy, st.POLICY_SAMPLE)
        photo_acts_a = [act_a[f.file_key][0] for f in files_a if f.parent_id == "photo_dump"]
        self.assertEqual(photo_acts_a.count(st.ACT_KEEP_SAMPLE), 3)
        self.assertEqual(photo_acts_a.count(st.ACT_DEFER_BULK_SAMPLE), 47)

        # Aggressive report without probes omits probe_summary; safe report includes it
        rep_a = st.evaluate(self.db_path, mode="aggressive")
        self.assertNotIn("probe_summary", rep_a)
        rep_s = st.evaluate(self.db_path, mode="safe")
        self.assertIn("probe_summary", rep_s)
        self.assertEqual(rep_s["probe_summary"]["folders_by_policy"][st.POLICY_PROBE_SAMPLE], 2)
        self.assertEqual(rep_s["probe_summary"]["pending_by_action"][st.ACT_KEEP_PROBE], 10)
        self.assertEqual(rep_s["probe_summary"]["pending_by_action"][st.ACT_DEFER_UNTIL_PROBE], 65)

    def test_probe_from_db_graceful_skip_when_tables_missing(self) -> None:
        # Minimal fixture has no content_sources/content_records tables
        rep = st.evaluate(self.db_path, mode="safe", probe_from_db=True)
        self.assertEqual(rep["probe_summary"]["db_probes_loaded"], 0)
        self.assertEqual(rep["probe_summary"]["folders_by_policy"][st.POLICY_PROBE_SAMPLE], 2)

    def test_probe_from_db_escalation_and_confirmed_defer(self) -> None:
        db2 = self.tmp_path / "fixture_db_probes.sqlite3"
        # photo_dump: 1 image with chars=120 (>= 80) -> ESCALATED_INDIVIDUAL
        # photo_dump_2: 5 images with chars < 80 (plus 1 error ignored) -> CONFIRMED_MEDIA_DEFER
        probes_spec = {
            "photo_dump/IMG_0000.jpg": (120, "ok"),
            "photo_dump_2/DSC_0000.jpg": (0, "empty"),
            "photo_dump_2/DSC_0001.jpg": (12, "ok"),
            "photo_dump_2/DSC_0002.jpg": (5, "ok"),
            "photo_dump_2/DSC_0003.jpg": (0, "empty"),
            "photo_dump_2/DSC_0004.jpg": (40, "ok"),
            "photo_dump_2/DSC_0005.jpg": (500, "error"),  # error state must NOT trigger escalation
        }
        _make_fixture_db(db2, include_content_tables=True, db_probes=probes_spec)

        rep = st.evaluate(db2, mode="safe", probe_from_db=True, probe_doc_chars=80, probe_min_count=5)
        ps = rep["probe_summary"]
        self.assertEqual(ps["db_probes_loaded"], 6)  # excludes error record
        self.assertEqual(ps["folders_by_policy"][st.POLICY_ESCALATED_INDIVIDUAL], 1)
        self.assertEqual(ps["folders_by_policy"][st.POLICY_CONFIRMED_MEDIA_DEFER], 1)
        self.assertEqual(ps["folders_by_policy"][st.POLICY_PROBE_SAMPLE], 0)
        # 49 remaining pending images in photo_dump escalated; 20 remaining pending images in photo_dump_2 confirmed deferred
        self.assertEqual(ps["pending_by_action"][st.ACT_ESCALATED_INDIVIDUAL], 49)
        self.assertEqual(ps["pending_by_action"][st.ACT_CONFIRMED_MEDIA_DEFER], 20)
        self.assertEqual(ps["pending_by_action"][st.ACT_KEEP_PROBE], 0)

    def test_probe_from_db_partial_probed_reduces_remaining_quota(self) -> None:
        db3 = self.tmp_path / "fixture_partial_probes.sqlite3"
        # Only 2 non-doc images probed in photo_dump -> still PROBE_SAMPLE, needs K=3 more unprobed pending
        probes_spec = {
            "photo_dump/IMG_0000.jpg": (0, "empty"),
            "photo_dump/IMG_0001.jpg": (10, "ok"),
        }
        _make_fixture_db(db3, include_content_tables=True, db_probes=probes_spec)

        folders, files = st.load_catalog_readonly(db3)
        st.classify_folders(folders, st.compute_rollups(folders), mode="safe")
        probes = st.load_probes_from_db(db3, probe_doc_chars=80)
        actions = st.assign_file_actions(folders, probe_min_count=5, probes=probes)

        self.assertEqual(folders["photo_dump"].policy, st.POLICY_PROBE_SAMPLE)
        photo_acts = [actions[f.file_key][0] for f in files if f.parent_id == "photo_dump"]
        self.assertEqual(photo_acts.count(st.ACT_ALREADY_PROBED), 2)
        self.assertEqual(photo_acts.count(st.ACT_KEEP_PROBE), 3)
        self.assertEqual(photo_acts.count(st.ACT_DEFER_UNTIL_PROBE), 45)

    def test_probe_results_jsonl_doc_like_and_chars_forms(self) -> None:
        probe_file = self.tmp_path / "probes.jsonl"
        lines = [
            # photo_dump escalated via explicit doc_like: true
            json.dumps({"file_key": self.keys["photo_dump/IMG_0003.jpg"], "doc_like": True}),
            # photo_dump_2 confirmed media defer via 5 chars < 80 entries
            json.dumps({"file_key": self.keys["photo_dump_2/DSC_0000.jpg"], "chars": 0}),
            json.dumps({"file_key": self.keys["photo_dump_2/DSC_0001.jpg"], "chars": 25}),
            json.dumps({"file_key": self.keys["photo_dump_2/DSC_0002.jpg"], "chars": 79}),
            json.dumps({"file_key": self.keys["photo_dump_2/DSC_0003.jpg"], "doc_like": False}),
            json.dumps({"file_key": self.keys["photo_dump_2/DSC_0004.jpg"], "chars": 10}),
        ]
        probe_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        rep = st.evaluate(
            self.db_path,
            mode="safe",
            probe_results_path=probe_file,
            probe_doc_chars=80,
            probe_min_count=5,
        )
        ps = rep["probe_summary"]
        self.assertEqual(ps["external_probes_loaded"], 6)
        self.assertEqual(ps["folders_by_policy"][st.POLICY_ESCALATED_INDIVIDUAL], 1)
        self.assertEqual(ps["folders_by_policy"][st.POLICY_CONFIRMED_MEDIA_DEFER], 1)
        self.assertEqual(ps["pending_by_action"][st.ACT_ESCALATED_INDIVIDUAL], 50)
        self.assertEqual(ps["pending_by_action"][st.ACT_CONFIRMED_MEDIA_DEFER], 20)
        self.assertEqual(ps["pending_by_action"][st.ACT_ALREADY_PROBED], 5)

        # Also test chars >= threshold triggering escalation
        probe_file_2 = self.tmp_path / "probes_chars.jsonl"
        probe_file_2.write_text(
            json.dumps({"file_key": self.keys["photo_dump_2/DSC_0002.jpg"], "chars": 80}) + "\n",
            encoding="utf-8",
        )
        rep2 = st.evaluate(
            self.db_path,
            mode="safe",
            probe_results_path=probe_file_2,
            probe_doc_chars=80,
            probe_min_count=5,
        )
        self.assertEqual(rep2["probe_summary"]["folders_by_policy"][st.POLICY_ESCALATED_INDIVIDUAL], 1)
        self.assertEqual(rep2["probe_summary"]["folders_by_policy"][st.POLICY_PROBE_SAMPLE], 1)

    def test_emit_plan_zero_pii_and_determinism(self) -> None:
        plan1 = self.tmp_path / "plan1.jsonl"
        plan2 = self.tmp_path / "plan2.jsonl"
        r1 = st.evaluate(self.db_path, mode="safe", emit_plan_path=plan1)
        r2 = st.evaluate(self.db_path, mode="safe", emit_plan_path=plan2)

        r1.pop("elapsed_sec")
        r2.pop("elapsed_sec")
        self.assertEqual(r1, r2)

        raw_plan_1 = plan1.read_text(encoding="utf-8")
        raw_plan_2 = plan2.read_text(encoding="utf-8")
        self.assertEqual(raw_plan_1, raw_plan_2)
        self.assertEqual(stat.S_IMODE(os.stat(plan1).st_mode), 0o600)

        rows = [json.loads(line) for line in raw_plan_1.splitlines() if line.strip()]
        self.assertEqual(len(rows), r1["plan_items_emitted"])
        self.assertEqual(len(rows), r1["pending_impact"]["keep_total"])
        expected_keys = {"file_key", "action", "bundle_kind", "policy", "format_code", "queue_state"}
        for row in rows:
            self.assertEqual(set(row.keys()), expected_keys)
            self.assertEqual(row["queue_state"], "pending")
            self.assertIn(row["action"], st.PLAN_ACTIONS)
            self.assertNotIn(row["action"], st.SKIP_OR_DEFER_ACTIONS)
            self.assertNotEqual(row["action"], st.ACT_ALREADY_PROBED)

        # Ensure report and plan contain zero filenames/folder names/paths
        combined = json.dumps(r1, ensure_ascii=False) + "\n" + raw_plan_1
        for forbidden in (
            "receipt_0.jpg",
            "IMG_0000.jpg",
            "DSC_0000.jpg",
            "MySolution.sln",
            "eclipse_app",
            "camera_roll",
            "trip_photos",
            "ebook_shelf",
            "book_00.epub",
            "main.tex",
            str(self.tmp_path),
        ):
            self.assertNotIn(forbidden, combined)

        # High-value audit preserves 100% of synthetic transaction*/pub*/report*
        self.assertEqual(r1["high_value_audit"]["transaction*"]["recall_pct"], 100.0)
        self.assertEqual(r1["high_value_audit"]["pub*"]["recall_pct"], 100.0)
        self.assertEqual(r1["high_value_audit"]["report*"]["recall_pct"], 100.0)

    def test_cli_require_mount_fails_closed(self) -> None:
        with self.assertRaises(RuntimeError):
            st.main([
                "--db",
                str(self.db_path),
                "--require-mount",
                str(self.tmp_path / "not_a_mount"),
            ])

    def test_combined_db_and_external_probes_via_cli(self) -> None:
        db4 = self.tmp_path / "fixture_combined.sqlite3"
        # 3 non-doc probes from DB + 2 non-doc probes from JSONL -> 5 total -> CONFIRMED_MEDIA_DEFER
        keys = _make_fixture_db(
            db4,
            include_content_tables=True,
            db_probes={
                "photo_dump_2/DSC_0000.jpg": (0, "empty"),
                "photo_dump_2/DSC_0001.jpg": (10, "ok"),
                "photo_dump_2/DSC_0002.jpg": (20, "ok"),
            },
        )
        ext_path = self.tmp_path / "ext_probes.jsonl"
        ext_path.write_text(
            "\n".join([
                json.dumps({"file_key": keys["photo_dump_2/DSC_0003.jpg"], "chars": 5}),
                json.dumps({"file_key": keys["photo_dump_2/DSC_0004.jpg"], "doc_like": False}),
                json.dumps({"file_key": keys["photo_dump/IMG_0002.jpg"], "chars": 95}),
            ]) + "\n",
            encoding="utf-8",
        )
        out_json = self.tmp_path / "report.json"
        plan_jsonl = self.tmp_path / "plan.jsonl"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = st.main([
                "--db", str(db4),
                "--mode", "safe",
                "--probe-from-db",
                "--probe-results", str(ext_path),
                "--emit-plan", str(plan_jsonl),
                "--out", str(out_json),
            ])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(buf.getvalue())["version"], st.VERSION)
        self.assertEqual(stat.S_IMODE(os.stat(out_json).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(plan_jsonl).st_mode), 0o600)
        rep = json.loads(out_json.read_text(encoding="utf-8"))
        ps = rep["probe_summary"]
        self.assertEqual(ps["db_probes_loaded"], 3)
        self.assertEqual(ps["external_probes_loaded"], 3)
        self.assertEqual(ps["merged_probes_total"], 6)
        self.assertEqual(ps["folders_by_policy"][st.POLICY_ESCALATED_INDIVIDUAL], 1)
        self.assertEqual(ps["folders_by_policy"][st.POLICY_CONFIRMED_MEDIA_DEFER], 1)
        self.assertEqual(ps["folders_by_policy"][st.POLICY_PROBE_SAMPLE], 0)


if __name__ == "__main__":
    unittest.main()
