#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Regression tests using invented records and mocked RPCs only."""

import asyncio
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive_audit as audit  # noqa: E402
import hermes_gateway as gateway  # noqa: E402


class TempStore(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.sid = str(uuid4())

    def sql(self, path, script):
        c = sqlite3.connect(self.root / path)
        try:
            with c:
                c.executescript(script)
        finally:
            c.close()


class Hermes(TempStore):
    def setUp(self):
        super().setUp()
        self.sid = "local-example"
        self.key = "hermes:" + self.sid
        self.sql(
            "state.db",
            """
        CREATE TABLE sessions(id TEXT PRIMARY KEY, archived DEFAULT 0, pinned DEFAULT 0,
          hidden DEFAULT 0, source DEFAULT 'oneshot',started_at DEFAULT 1,ended_at DEFAULT 9,
          end_reason,turn_started_at,parent_session_id,runtime_revision DEFAULT 2,
          runtime_generation DEFAULT 4,transcript_revision,last_activity_at,handoff_state,
          title,chat_id DEFAULT 'shared',session_key);
        CREATE TABLE messages(session_id,id,role,content,tool_name,timestamp,active,
                              compacted,display_kind,tool_calls,display_order);
        CREATE TABLE session_turn_leases(conversation_id);
        CREATE TABLE session_admissions(target_session_id,status);
        CREATE TABLE async_delegations(parent_session_id,state);
        INSERT INTO sessions(id) VALUES('local-example'),('unrelated');
        INSERT INTO messages(session_id,id,role,content)
        VALUES('local-example',1,'user','do not print this');
        """,
        )

    def inspect(self):
        return gateway.inspect(self.root, self.sid)[0]

    def mutate(self, client, fp, action="archive"):
        return asyncio.run(gateway.change(client, self.root, self.sid, action, fp))

    def test_archive_recheck_restore(self):
        def reply(method, **args):
            self.assertEqual(method, "session.mutate")
            self.assertEqual(args["session_id"], self.sid)
            self.assertEqual(args["operation"], "sidebar")
            self.assertEqual(args["expected_revision"], 2)
            self.assertEqual(args["expected_generation"], 4)
            self.assertEqual(set(args["payload"]), {"archived"})
            self.sql(
                "state.db",
                "UPDATE sessions SET archived=%d WHERE id='local-example'"
                % int(args["payload"]["archived"]),
            )

        client = AsyncMock()
        client.rpc.side_effect = reply
        before = self.inspect()
        archived = self.mutate(client, before["fingerprint"])
        self.assertTrue(archived["changed"] and archived["archived"])
        self.assertFalse(self.mutate(client, archived["fingerprint"])["changed"])
        restored = self.mutate(client, archived["fingerprint"], "restore")
        self.assertFalse(restored["archived"])
        self.assertEqual(restored["sha256"], before["sha256"])
        self.assertEqual(client.rpc.await_count, 2)

    def test_blocked(self):
        with patch.dict(os.environ, {"HERMES_SESSION_ID": self.sid}):
            with self.assertRaises(audit.Refused):
                self.inspect()
        for field in (
            "pinned=1",
            "hidden=1",
            "turn_started_at=5",
            "ended_at=NULL",
            "end_reason='compression'",
            "parent_session_id='parent'",
            "source='cron'",
        ):
            with self.subTest(field=field):
                self.sql("state.db", "UPDATE sessions SET " + field + " WHERE id='local-example'")
                with self.assertRaises(audit.Refused):
                    self.inspect()
                self.sql("state.db", "REPLACE INTO sessions(id) VALUES('local-example')")

    def test_pending_or_related_work(self):
        for table, values in (
            ("session_turn_leases", "'local-example'"),
            ("session_admissions", "'local-example','queued'"),
            ("async_delegations", "'local-example',NULL"),
            ("async_delegations", "'local-example','running'"),
        ):
            with self.subTest(table=table):
                self.sql("state.db", f"INSERT INTO {table} VALUES({values})")
                with self.assertRaises(audit.Refused):
                    self.inspect()
                self.sql("state.db", f"DELETE FROM {table}")
        self.sql(
            "state.db", "UPDATE sessions SET parent_session_id='local-example' WHERE id='unrelated'"
        )
        with self.assertRaises(audit.Refused):
            self.inspect()

    def test_wrong_expect_and_content_drift(self):
        fp = self.inspect()["fingerprint"]
        client = AsyncMock()
        with self.assertRaises(audit.Refused):
            self.mutate(client, "0" * 64)
        self.sql("state.db", "UPDATE messages SET content='changed'")
        with self.assertRaises(audit.Refused):
            self.mutate(client, fp)
        client.rpc.assert_not_called()

    def test_incomplete_response_no_retry(self):
        client = AsyncMock()
        with self.assertRaises(audit.Refused):
            self.mutate(client, self.inspect()["fingerprint"])
        client.rpc.assert_awaited_once()

    def test_unrelated_change_and_lost_message(self):
        before = audit.capture(self.key, self.root)
        for cmd in (
            "UPDATE sessions SET pinned=1 WHERE id='unrelated'",
            "UPDATE sessions SET pinned=0; UPDATE messages SET active=0",
            "DELETE FROM sessions WHERE id='unrelated'",
        ):
            self.sql("state.db", cmd)
            with self.assertRaises(audit.Refused):
                audit.compare(before, audit.capture(self.key, self.root), "unchanged")
        self.sql("state.db", "DELETE FROM messages")
        with self.assertRaises(audit.Refused):
            audit.capture(self.key, self.root)

    def test_private_snapshot_and_verify_cli(self):
        artifact = self.root / "snap"
        cmd = [sys.executable, "-I", "-B", audit.__file__]

        def run(*args):
            return subprocess.run(
                cmd + list(args) + ["--root", str(self.root)], text=True, capture_output=True
            )

        r = run("capture", self.key, str(artifact))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(artifact.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("do not print", artifact.read_text() + r.stdout)
        self.assertNotIn("unrelated", artifact.read_text() + r.stdout)
        self.assertNotEqual(run("capture", self.key, str(artifact)).returncode, 0)
        self.assertEqual(
            run("verify", self.key, str(artifact), "--state", "unchanged").returncode, 0
        )
        self.assertNotEqual(
            run("verify", self.key, str(artifact), "--state", "archived").returncode, 0
        )
        self.assertNotEqual(
            run("verify", "hermes:fake", str(artifact), "--state", "active").returncode, 0
        )

    def test_read_only(self):
        with audit.reader(self.root / "state.db") as c:
            with self.assertRaises(sqlite3.OperationalError):
                c.execute("DELETE FROM messages")

    def test_uncertain_write_and_scope_change(self):
        for side_effect in ("timeout", "collateral"):
            client = AsyncMock()

            def answer(*_, **kwargs):
                if side_effect == "timeout":
                    raise TimeoutError()
                self.sql("state.db", "UPDATE sessions SET archived=1")

            client.rpc.side_effect = answer
            with self.assertRaises((TimeoutError, audit.Refused)):
                self.mutate(client, self.inspect()["fingerprint"])
            client.rpc.assert_awaited_once()

    @unittest.skipUnless(os.name == "posix", "uses a temporary POSIX launcher")
    def test_mock_hermes_process(self):
        # The child can only import the fake client's modules from the fixture.
        for name in ("hermes_bootstrap.py", "hermes_cli/__init__.py"):
            file = self.root / name
            file.parent.mkdir(exist_ok=True)
            file.touch()
        (self.root / "hermes_constants.py").write_text(
            "from pathlib import Path\ndef get_hermes_home(): return Path(__file__).parent\n"
        )
        (self.root / "hermes_cli/gateway_runtime.py").write_text(
            "from types import SimpleNamespace\n"
            "def discover_gateway_endpoint(root): return SimpleNamespace(state='ready',endpoint='mock')\n"
        )
        (self.root / "hermes_cli/gateway_client.py").write_text("""
from contextlib import asynccontextmanager
import sqlite3, os
from pathlib import Path
class Fake:
    async def rpc(self, method, **args):
        db = sqlite3.connect(Path(__file__).resolve().parents[1]/"state.db")
        with db:
            db.execute("UPDATE sessions SET archived=? WHERE id=?",
                       (args['payload']['archived'],args['session_id']))
        db.close()

@asynccontextmanager
async def connect_gateway(endpoint):
    if endpoint != 'mock':
        raise ValueError()
    yield Fake()
""")
        hermes = self.root / "hermes"
        bootstrap = (
            "import sys, runpy; sys.path.insert(0,"
            + repr(str(self.root))
            + "); import hermes_bootstrap; runpy.run_module('hermes_cli.main', run_name='__main__', alter_sys=True)"
        )
        command = [sys.executable, "-I", "-c", bootstrap]
        hermes.write_text("#!" + sys.executable + "\nprint(" + repr(json.dumps(command)) + ")\n")
        hermes.chmod(0o700)
        args = [sys.executable, "-I", "-B", gateway.__file__, self.sid]

        def run(*extra):
            result = subprocess.run(
                args + list(extra),
                text=True,
                capture_output=True,
                timeout=10,
                env={"PATH": str(self.root), "HERMES_HOME": str(self.root)},
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            return json.loads(result.stdout)

        info = run()
        self.assertEqual(info["status"], "checked")
        self.assertFalse(info["archived"])
        done = run("--apply", "archive", "--expect", info["fingerprint"])
        self.assertEqual(done["status"], "verified")
        self.assertTrue(done["archived"])
        self.assertFalse(run("--apply", "restore", "--expect", done["fingerprint"])["archived"])

    def test_launcher_boundary(self):
        cmd = [
            sys.executable,
            "-I",
            "-c",
            "import os, sys, runpy; import hermes_bootstrap; "
            "runpy.run_module('hermes_cli.main', run_name='__main__', alter_sys=True)",
        ]
        with (
            patch.object(gateway.os, "execv") as launch,
            patch.object(gateway.subprocess, "check_output", return_value=json.dumps(cmd)),
        ):
            gateway.launch(self.root, self.sid, "archive", "1" * 64)
            args = launch.call_args.args[1]
            self.assertNotIn(self.sid, args[4])
            self.assertIn(self.sid, args[4:])
        with (
            patch.object(gateway.os, "execv") as launch,
            patch.object(gateway.subprocess, "check_output", return_value='["hermes"]'),
        ):
            with self.assertRaises(audit.Refused):
                gateway.launch(self.root, self.sid, "archive", "1" * 64)
            launch.assert_not_called()


class OtherProducts(TempStore):
    def test_codex_moved_log_and_changed_body(self):
        tid = self.sid
        src = self.root / "sessions" / ("rollout-" + tid + ".jsonl")
        dst = self.root / "archived_sessions" / src.name
        for p in (src, dst):
            p.parent.mkdir()
        src.write_bytes(b'{"synthetic":true}\n')
        self.sql(
            "state_5.sqlite",
            f"""
        CREATE TABLE threads(id,archived,is_pinned,rollout_path,updated_at_ms);
        INSERT INTO threads VALUES('{tid}',0,0,'{src}',1);
        """,
        )
        key = "codex:" + tid
        before = audit.capture(key, self.root)
        src.rename(dst)
        with self.assertRaises((audit.Refused, OSError)):
            audit.capture(key, self.root)
        self.sql("state_5.sqlite", f"UPDATE threads SET archived=1,rollout_path='{dst}'")
        self.assertTrue(audit.compare(before, audit.capture(key, self.root), "archived")["changed"])
        dst.write_bytes(b"changed")
        with self.assertRaises(audit.Refused):
            audit.compare(before, audit.capture(key, self.root), "archived")

    def test_antigravity_title_fts_independence_and_home(self):
        sid = self.sid
        folder = self.root / "annotations"
        folder.mkdir()
        f = folder / (sid + ".pbtxt")
        (self.root / "conversations").mkdir()
        self.sql(
            "conversations/" + sid + ".db",
            """
            CREATE TABLE steps(idx,step_type,status,step_payload);
            INSERT INTO steps VALUES(0,14,3,X'1234');""",
        )
        self.sql(
            "conversation_summaries.db",
            f"""
            CREATE TABLE conversation_summaries(conversation_id,app_data_dir,status,
                         not_fully_idle,step_count,last_modified_time);
            INSERT INTO conversation_summaries VALUES('{sid}','{self.root.name}','IDLE',0,1,'2026');
            """,
        )
        key = "antigravity:" + sid
        f.write_text('title:"archived:true pinned:true"')
        before = audit.capture(key, self.root)
        self.assertEqual(before["flags"], [False, False])
        f.write_text("archived:true  archival_status_timestamp:{seconds:100}")
        self.assertTrue(audit.compare(before, audit.capture(key, self.root), "archived")["changed"])
        f.write_text("archived:unknown")
        with self.assertRaises(audit.Refused):
            audit.capture(key, self.root)
        f.unlink()
        self.sql(
            "conversation_summaries.db", "UPDATE conversation_summaries SET app_data_dir='wrong'"
        )
        with self.assertRaises(audit.Refused):
            audit.capture(key, self.root)

    def test_annotation_strings_and_comments(self):
        path = self.root / "demo.pbtxt"
        for text in [
            "# archived:true",
            "title: 'archived:true'",
            'title:"abc # tag" # pinned: true',
            'title:"archived:true" title2:"pinned:true"',
        ]:
            path.write_text(text)
            self.assertEqual(audit.annotations(path), [False, False])
        path.write_text("title: 'archived:true' archived:false # archived:true")
        self.assertEqual(audit.annotations(path), [False, False])
        path.write_text("archived:false archived:true")
        with self.assertRaises(audit.Refused):
            audit.annotations(path)

    def test_key_validation(self):
        for key in (
            "hermes:..",
            "codex:a",
            "other:" + self.sid,
            "antigravity:../example",
            "hermes:x y",
            "hermes:x\n",
            "hermes:--apply",
        ):
            with self.assertRaises(audit.Refused):
                audit.split_key(key)


if __name__ == "__main__":
    unittest.main()
