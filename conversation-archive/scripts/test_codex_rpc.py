#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Synthetic, temporary databases and a mock RPC endpoint. No real Codex process."""

import contextlib
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))
import codex_rpc as rpc


class TestStdio(unittest.TestCase):
    def test_notification_interleaved_with_replies(self):
        lines = [
            b'{"id":1,"result":{"codexHome":"fake"}}',
            b'{"method":"notification"}',
            b'{"id":2,"result":{"ok":true}}',
            b'{"id":3,"error":{"message":"sensitive"}}',
        ]
        reader, writer = os.pipe()
        with os.fdopen(writer, "wb") as stream:
            stream.write(b"\n".join(lines) + b"\n")
        with patch.object(rpc.subprocess, "Popen") as ctor, os.fdopen(reader, "rb") as stream:
            process = ctor.return_value.__enter__.return_value
            process.stdout = stream
            with rpc.server() as (call, info):
                self.assertEqual(info, {"codexHome": "fake"})
                self.assertTrue(call("thread/read", {})["ok"])
                with self.assertRaisesRegex(rpc.Refused, "failed RPC"):
                    call("thread/read", {})
            self.assertEqual(
                ctor.call_args.args[0], ["codex", "app-server", "--listen", "stdio://"]
            )
            methods = [
                json.loads(msg.args[0])["method"] for msg in process.stdin.write.call_args_list
            ]
            self.assertEqual(methods, ["initialize", "initialized", "thread/read", "thread/read"])


class TestCodex(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.home / "thread-writer-locks").mkdir()
        self.tid, self.current = str(uuid4()), str(uuid4())
        self.enterContext(
            patch.dict(os.environ, CODEX_HOME=str(self.home), CODEX_THREAD_ID=self.current)
        )
        self.enterContext(patch.object(rpc.subprocess, "Popen", side_effect=AssertionError))
        self.enterContext(patch.object(rpc, "server", self.server))
        self.info = {"codexHome": str(self.home), "userAgent": "fixture/1.2.3 (test)"}
        self.turn = {"id": "turn", "error": None, "status": "completed"}
        self.thread = {
            "id": self.tid,
            "ephemeral": False,
            "parentThreadId": None,
            "forkedFromId": None,
            "status": {"type": "idle"},
            "turns": [self.turn],
        }
        self.calls = []
        self.fault = None
        self.sql(
            "state_5",
            "CREATE TABLE threads(id,archived,updated_at_ms,rollout_path,"
            "archived_at,is_pinned,thread_source,attached_thread_parent_id,history_mode)",
        )
        self.sql("state_5", "CREATE TABLE thread_spawn_edges(parent_thread_id,child_thread_id)")
        self.sql("queue_1", "CREATE TABLE queued_items(thread_id)")
        self.sql("goals_1", "CREATE TABLE thread_goals(thread_id,status)")
        self.sql("goals_1", "CREATE TABLE thread_goal_continuation_deferrals(thread_id)")
        self.sql(
            "thread_history_1",
            "CREATE TABLE thread_turns(thread_id,turn_id,status,"
            "completed_at,final_agent_item_id,rollout_ordinal)",
        )
        self.sql(
            "thread_history_1",
            "INSERT INTO thread_turns VALUES (?,'turn','completed',2,3,1)",
            self.tid,
        )
        self.state(False)

    def sql(self, db, sql, *params):
        with contextlib.closing(sqlite3.connect(self.home / (db + ".sqlite"))) as conn:
            conn.execute(sql, params)
            conn.commit()

    def state(self, archived):
        path = self.home / ("archived_sessions" if archived else "sessions") / (self.tid + ".jsonl")
        path.parent.mkdir(exist_ok=True)
        if "path" in self.thread:
            Path(self.thread["path"]).rename(path)
        else:
            path.write_bytes(b"synthetic test data")
        self.thread["path"] = str(path)
        self.sql("state_5", "DELETE FROM threads")
        self.sql(
            "state_5",
            "INSERT INTO threads VALUES (?,?,5,?,?,0,'user',NULL,'paginated')",
            self.tid,
            archived,
            str(path),
            10 if archived else None,
        )

    @contextlib.contextmanager
    def server(self):
        yield self.request, self.info

    def request(self, method, params):
        self.calls.append(method)
        self.assertEqual(params["threadId"], self.tid)
        if method == "thread/read":
            self.assertTrue(params["includeTurns"])
            return {"thread": self.thread}
        self.assertIn(method, ("thread/archive", "thread/unarchive"))
        if self.fault != "unchanged":
            self.state(method == "thread/archive")
        if self.fault == "lost":
            raise TimeoutError("sensitive diagnostic")
        if self.fault == "corrupted":
            Path(self.thread["path"]).write_bytes(b"changed")
        return {} if method == "thread/archive" else {"thread": self.thread}

    def invoke(self, *args, code=0):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            rc = rpc.main([self.tid, *args])
        self.assertEqual(rc, code, output.getvalue())
        self.assertNotIn("sensitive", output.getvalue())
        return json.loads(output.getvalue())

    def test_preview_archive_restore(self):
        first = self.invoke()
        self.assertEqual(first["status"], "checked")
        self.assertFalse(first["archived"])
        self.assertEqual(self.calls, ["thread/read"])
        result = self.invoke("--apply", "archive", "--expect", first["fingerprint"])
        self.assertTrue(result["archived"])
        self.assertEqual(self.calls[-3:], ["thread/read", "thread/archive", "thread/read"])
        self.invoke("--apply", "restore", "--expect", first["fingerprint"], code=2)
        result = self.invoke("--apply", "restore", "--expect", result["fingerprint"])
        self.assertFalse(result["archived"])
        self.assertEqual(self.calls[-3:], ["thread/read", "thread/unarchive", "thread/read"])

    def test_invalid_commands_and_current(self):
        for args in (
            ["--apply", "archive"],
            ["--expect", "1" * 64],
            ["--current-thread", self.tid],
            ["--apply", "archive", "--apply", "restore", "--expect", "1" * 64],
        ):
            self.invoke(*args, code=2)
        os.environ["CODEX_THREAD_ID"] = self.tid
        self.invoke("--current-thread", self.current, code=2)
        del os.environ["CODEX_THREAD_ID"]
        self.invoke(code=2)
        self.assertEqual(self.calls, [])

    def test_stale_or_unsafe(self):
        args = ["--apply", "archive", "--expect", self.invoke()["fingerprint"]]
        for obj, key, value in [
            (self.info, "userAgent", "fixture/2.0.0 (test)"),
            (self.info, "codexHome", str(self.home.parent)),
            (self.thread, "id", self.current),
            (self.thread, "parentThreadId", self.current),
            (self.thread, "status", {"type": "active"}),
            (self.thread, "turns", []),
            (self.turn, "status", "interrupted"),
            (self.turn, "status", "inProgress"),
            (self.turn, "status", "failed"),
            (self.turn, "id", "different"),
        ]:
            with patch.dict(obj, {key: value}):
                self.invoke(*args, code=2)
        Path(self.thread["path"]).write_bytes(b"edited")
        self.invoke(*args, code=2)
        self.assertEqual(set(self.calls), {"thread/read"})

    def test_relations_and_pending(self):
        for db, sql in [
            ("state_5", "INSERT INTO thread_spawn_edges VALUES (?, 'child')"),
            ("state_5", "INSERT INTO thread_spawn_edges VALUES ('parent', ?)"),
            ("state_5", "UPDATE threads SET attached_thread_parent_id='parent' WHERE id=?"),
            ("state_5", "INSERT INTO threads VALUES ('child',1,1,'file',1,0,'user',?,'paginated')"),
            ("state_5", "UPDATE threads SET is_pinned=1 WHERE id=?"),
            ("state_5", "DELETE FROM threads WHERE id=?"),
            ("queue_1", "INSERT INTO queued_items VALUES (?)"),
            ("goals_1", "INSERT INTO thread_goals VALUES (?, 'paused')"),
            ("thread_history_1", "UPDATE thread_turns SET status='inProgress' WHERE thread_id=?"),
        ]:
            with self.subTest(sql=sql):
                path = self.home / (db + ".sqlite")
                initial = path.read_bytes()
                self.sql(db, sql, self.tid)
                self.invoke(code=2)
                path.write_bytes(initial)

    def test_writer_lock_and_missing_schema(self):
        lock = self.home / "thread-writer-locks" / (self.tid + ".lock")
        lock.touch()
        self.invoke(code=2)
        lock.unlink()
        (self.home / "queue_1.sqlite").unlink()
        self.invoke(code=2)
        self.assertFalse((self.home / "queue_1.sqlite").exists())
        self.assertEqual(self.calls, [])

    def test_no_retry_on_uncertainty(self):
        for fault in ("lost", "corrupted", "unchanged"):
            self.state(False)
            self.fault = fault
            fp = self.invoke()["fingerprint"]
            self.calls.clear()
            result = self.invoke("--apply", "archive", "--expect", fp, code=3)
            self.assertEqual(result["status"], "unverified")
            self.assertEqual(self.calls.count("thread/archive"), 1)
            self.assertNotIn("thread/unarchive", self.calls)


if __name__ == "__main__":
    unittest.main()
