# SPDX-License-Identifier: MIT
"""Offline regression tests. Invented examples only, no access to the user's histories."""

import io
import json
import sqlite3
import unittest
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import conversation_triage as t


def snapshot():
    rows = [
        {"ref": "m1", "role": "user", "body": "依頼者に調査結果を返す。修正は担当外。"},
        {"ref": "m2", "role": "assistant", "body": "調査報告を返しました。"},
    ]
    return t.wrap("hermes:example", {"source": "cli", "limited": False}, rows, [])


def completed(s):
    card = t.blank(s)
    card.update(
        origin="agent",
        reviewed=True,
        personal_hold="no",
        reuse="no",
        activity="idle",
        links_checked=True,
        conflict="no",
        external_evidence="親の受付記録 J17 で同一の報告書の受領を確認",
        next="報告は親が保持。引き続き検討する事項なし",
    )
    task = card["tasks"][0]
    task.update(
        request="調査を実施して報告する",
        state="done",
        refs=[1, 2],
        finding="指定の調査結果を納品。修正は別担当",
    )
    task["checks"] = {
        k: ("ok" if k in ("delivery", "handoff") else "na") for k in t.CHECKS
    }
    return card


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.s = snapshot()
        self.c = completed(self.s)

    def label(self):
        return t.assess(self.c, self.s)["label"]

    def test_delivered_review(self):
        self.assertEqual(self.label(), "A")

    def test_missing_handoff(self):
        self.c["tasks"][0]["checks"]["handoff"] = "na"
        self.assertEqual(self.label(), "Q")

    def test_nested_deliberation(self):
        extra = deepcopy(self.c["tasks"][0])
        extra["state"] = "thinking"
        self.c["tasks"].append(extra)
        self.assertEqual(self.label(), "T")

    def test_mixed_work_retains_other_blockers(self):
        self.c.update(personal_hold="yes", reuse="yes")
        self.c["tasks"][0]["checks"].update(test="open", push="wait")
        result = t.assess(self.c, self.s)
        self.assertEqual(result["label"], "T")
        for flag in ("test", "push", "参照"):
            self.assertIn(flag, " ".join(result["why"]))

    def test_receipt_is_scoped_to_one_task(self):
        job = self.c["tasks"][0]
        job["external_evidence"] = "ジョブ甲の受領"
        other = deepcopy(job)
        other["external_evidence"] = ""
        self.c["tasks"].append(other)
        self.assertEqual(self.label(), "Q")
        other["external_evidence"] = "ジョブ乙の受領"
        self.assertEqual(self.label(), "A")

    def test_personal_thread_can_contain_agent_work(self):
        self.c.update(origin="person")
        self.c["tasks"][0].update(origin="agent")
        self.c["tasks"][0]["checks"]["handoff"] = "na"
        self.assertEqual(self.label(), "Q")

    def test_reply_must_follow_amendment(self):
        self.c.update(origin="person", external_evidence="")
        self.c["tasks"][0]["checks"]["handoff"] = "na"
        self.s["rows"] += [
            {"n": 3, "role": "user", "body": "比較も追加"},
            {"n": 4, "role": "assistant", "body": ""},
        ]
        self.c["tasks"][0]["refs"] = [1, 2, 3]
        self.assertEqual(self.label(), "Q")

    def test_pending_push(self):
        self.c["tasks"][0]["checks"]["push"] = "open"
        self.assertEqual(self.label(), "N")

    def test_wrong_memory(self):
        self.c["tasks"][0]["checks"].update(local_memory="ok", mnemosyne="open")
        self.assertEqual(self.label(), "N")

    def test_receipt_not_deployment(self):
        self.c["tasks"][0]["checks"].update(push="ok", deploy="reported")
        self.assertEqual(self.label(), "Q")

    def test_wait(self):
        self.c["tasks"][0]["state"] = "waiting"
        self.assertEqual(self.label(), "W")

    def test_reference(self):
        self.c["reuse"] = "yes"
        self.assertEqual(self.label(), "R")

    def test_pinned(self):
        self.s["meta"]["pinned"] = True
        self.assertEqual(self.label(), "R")

    def test_ongoing(self):
        self.s["meta"]["running"] = True
        self.assertNotEqual(self.label(), "A")

    def test_obsolete(self):
        self.c["revision"] = "obsolete"
        self.assertEqual(self.label(), "Q")

    def test_no_implicit_pass(self):
        self.assertEqual(t.assess(t.blank(self.s), self.s)["label"], "Q")
        for field, value in [
            ("origin", "unknown"),
            ("reviewed", False),
            ("links_checked", False),
            ("conflict", "yes"),
            ("personal_hold", "unknown"),
            ("external_evidence", ""),
        ]:
            with self.subTest(field=field):
                card = completed(self.s)
                card[field] = value
                self.assertEqual(t.assess(card, self.s)["label"], "Q")

    def test_malformed_or_partial(self):
        self.c["tasks"][0]["checks"]["typo"] = "ok"
        self.assertEqual(self.label(), "Q")
        self.c = completed(self.s)
        self.s["meta"]["missing_body"] = True
        self.assertEqual(self.label(), "Q")

    def test_check_provenance(self):
        self.c["tasks"][0]["refs"] = [2, 900]
        self.assertEqual(self.label(), "Q")
        self.c["tasks"][0]["refs"] = [1]
        self.assertEqual(self.label(), "Q")

    def test_last_update(self):
        self.s["rows"].append(
            {"n": 3, "ref": "m3", "role": "user", "body": "なお修正もお願いします。"}
        )
        self.assertEqual(self.label(), "Q")

    def test_mask(self):
        data = t.mask("a\nAPI_KEY=example\n<think>hidden</think>\nsecret: private\nb")
        self.assertNotIn("hidden", data)
        self.assertNotIn("example", data)
        self.assertNotIn("private", data)

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            json.loads(
                '{"origin":"agent","origin":"person"}', object_pairs_hook=t.unique
            )

    def test_markdown(self):
        with TemporaryDirectory() as tmp, patch.object(t, "load", return_value=self.s):
            card = Path(tmp) / "card.json"
            self.c["next"] = "完了 | 追加なし"
            card.write_text(json.dumps(self.c))
            log = io.StringIO()
            with redirect_stdout(log), redirect_stderr(io.StringIO()):
                t.check([card], True, 5)
            self.assertIn("未調査 4 件", log.getvalue())
            self.assertIn("A　整理候補", log.getvalue())
            self.assertIn("完了 \\| 追加なし", log.getvalue())
            self.assertNotIn(self.s["rows"][0]["body"], log.getvalue())

    def test_invalid_inventory(self):
        with TemporaryDirectory() as tmp:
            card = Path(tmp) / "card.json"
            card.write_text(json.dumps(self.c))
            with self.assertRaises(ValueError):
                t.check([card, card])
            with self.assertRaises(ValueError):
                t.check([card], True, 0)

    def test_stale_report(self):
        with TemporaryDirectory() as tmp, patch.object(t, "load", return_value=self.s):
            card = Path(tmp) / "card.json"
            self.c["revision"] = "older"
            card.write_text(json.dumps(self.c))
            log = io.StringIO()
            with redirect_stdout(log), redirect_stderr(io.StringIO()):
                t.check([card], True, 1)
            self.assertNotIn(self.c["next"], log.getvalue())
            self.assertIn("Q　要確認", log.getvalue())

    def test_hermes_lifecycle(self):
        with TemporaryDirectory() as tmp, patch.object(t, "HOME", Path(tmp)):
            path = t.HOME / ".hermes/state.db"
            path.parent.mkdir()
            c = sqlite3.connect(path)
            c.executescript("""
               CREATE TABLE sessions (id,source,pinned,hidden,archived,last_activity_at,
                  started_at,ended_at,end_reason,turn_started_at,parent_session_id,
                  transcript_revision,runtime_revision,session_key,title);
               CREATE TABLE messages (id,session_id,role,content,tool_name,tool_calls,
                  timestamp,display_kind,active,compacted);
               INSERT INTO sessions VALUES ('example','cli',0,0,0,10,1,10,'cli_close',NULL,
                  NULL,1,1,NULL,'終了という名前');
               INSERT INTO messages VALUES(1,'example','user','状況確認のみ',NULL,NULL,1,NULL,1,0);
               INSERT INTO messages VALUES(2,'example','assistant','報告を返した',NULL,NULL,2,NULL,1,0);
               INSERT INTO messages VALUES(3,'example','assistant','private',NULL,NULL,3,'hidden',1,0);
            """)
            c.commit()
            with t.db(path) as rc:
                self.assertEqual(rc.execute("PRAGMA query_only").fetchone()[0], 1)
                with self.assertRaises(sqlite3.OperationalError):
                    rc.execute("DELETE FROM messages")
            snap = t.load("hermes:example")
            self.assertEqual(len(snap["rows"]), 2)
            self.assertEqual(len(list(t.hermes_list())), 1)
            card = completed(snap)
            c.execute("UPDATE sessions SET title='進行中という名前'")
            c.commit()
            self.assertEqual(t.load(card["key"])["revision"], card["revision"])
            c.execute(
                "INSERT INTO messages VALUES (4,'example','user','追加依頼',NULL,NULL,15,NULL,1,0)"
            )
            c.commit()
            self.assertEqual(t.assess(card, t.load(card["key"]))["label"], "Q")
            c.execute("UPDATE sessions SET archived=1")
            c.commit()
            self.assertEqual(list(t.hermes_list()), [])
            with self.assertRaises(ValueError):
                t.load(card["key"])
            c.close()

    def test_missing_middle_request(self):
        self.s["rows"] += [
            {"n": 3, "role": "user", "body": "追加の検査も必要"},
            {"n": 4, "role": "user", "body": "先の報告は届きました"},
            {"n": 5, "role": "assistant", "body": "了解"},
        ]
        self.c["tasks"][0]["refs"] = [1, 2, 4, 5]
        self.assertEqual(self.label(), "Q")
        self.c["tasks"][0]["refs"].append(3)
        self.c["tasks"][0]["checks"]["test"] = "open"
        self.assertEqual(self.label(), "N")

    def test_empty_input(self):
        self.s["rows"] += [{"n": 3, "role": "user", "body": ""}]
        self.c["tasks"][0]["refs"].append(3)
        self.assertEqual(self.label(), "Q")

    def test_inventory_enforces_membership_before_loading(self):
        with (
            TemporaryDirectory() as tmp,
            patch.object(t, "load", return_value=self.s) as loader,
        ):
            ticket = Path(tmp) / "t.json"
            ticket.write_text(json.dumps(self.c))
            inventory = Path(tmp) / "inventory.jsonl"
            a = '{"key":"hermes:example"}\n'
            b = '{"key":"hermes:other"}\n'
            for invalid in [
                "",
                b,
                a + a,
                "{}",
                '{"key":"?"}',
                a + "NOT JSON",
                '{"key":"x","key":"hermes:example"}',
            ]:
                inventory.write_text(invalid)
                with self.assertRaises(ValueError):
                    t.check([ticket], True, inventory=inventory)
            loader.assert_not_called()
            inventory.write_text(a + b)
            output = io.StringIO()
            with redirect_stdout(output), redirect_stderr(io.StringIO()):
                t.check([ticket], True, inventory=inventory)
            self.assertIn("未調査 1 件", output.getvalue())
            loader.assert_called_once_with("hermes:example")

    def test_codex_events(self):
        with TemporaryDirectory() as tmp, patch.object(t, "HOME", Path(tmp)):
            folder = t.HOME / ".codex"
            path = folder / "sessions/example.jsonl"
            path.parent.mkdir(parents=True)
            c = sqlite3.connect(folder / "state_5.sqlite")
            c.execute(
                "CREATE TABLE threads (id,source,rollout_path,updated_at,updated_at_ms,archived,is_pinned,attached_thread_parent_id)"
            )
            c.executemany(
                "INSERT INTO threads VALUES (?,?,?,1,1000,?,0,NULL)",
                [
                    ("example", "cli", str(path), 0),
                    ("child", "subagent", str(path), 0),
                    ("archived", "cli", str(path), 1),
                ],
            )
            c.commit()
            c.close()

            def event(kind, **args):
                return (
                    json.dumps(
                        {
                            "pad": " " * 312,
                            "type": "event_msg",
                            "payload": dict(type=kind, **args),
                        }
                    )
                    + "\n"
                )

            def message(kind, body, phase="final_answer"):
                return event(
                    "item_completed",
                    item={"type": kind, "phase": phase, "content": [{"text": body}]},
                )

            path.write_text(
                event("task_started")
                + message("UserMessage", "確認して")
                + message("AgentMessage", "途中の説明", "commentary")
                + event(
                    "item_completed",
                    item={
                        "type": "CommandExecution",
                        "exit_code": 0,
                        "stdout": "private",
                    },
                )
                + message("AgentMessage", "回答")
                + event("task_complete")
            )
            self.assertEqual([x["key"] for x in t.codex_list()], ["codex:example"])
            r = t.load("codex:example")
            self.assertEqual(
                [x["role"] for x in r["rows"]], ["user", "tool", "assistant"]
            )
            self.assertNotIn("private", t.text(r))
            self.assertFalse(r["meta"]["running"])
            with path.open("a") as f:
                f.write(event("task_started"))
            current = t.load("codex:example")
            self.assertTrue(current["meta"]["running"])
            self.assertEqual(t.assess(completed(r), current)["label"], "Q")
            with self.assertRaises(ValueError):
                t.codex_path(folder / "state_5.sqlite")

    def test_antigravity_partial_and_archived(self):
        with TemporaryDirectory() as tmp, patch.object(t, "HOME", Path(tmp)):
            folder = t.HOME / ".gemini/antigravity-cli"
            sid = "00000000-0000-0000-0000-000000000001"
            path = folder / "conversations" / (sid + ".db")
            path.parent.mkdir(parents=True)
            con = sqlite3.connect(path)
            con.executescript(
                "CREATE TABLE steps (idx,step_type); INSERT INTO steps VALUES (3,14),(4,1),(7,14);"
            )
            con.close()
            c = sqlite3.connect(folder / "conversation_summaries.db")
            c.executescript(
                "CREATE TABLE conversation_summaries (conversation_id,status,last_modified_time,step_count,nesting_depth,parent_conversation_id); CREATE TABLE conversations_fts (conversation_id,archived,chunk_index,user_step_byte_offsets,user_body);"
            )
            c.execute(
                "INSERT INTO conversation_summaries VALUES (?,'IDLE',1,3,0,NULL)",
                (sid,),
            )
            c.execute(
                "INSERT INTO conversations_fts VALUES (?,0,0,'[[3,0],[7,3]]',?)",
                (sid, "甲乙".encode()),
            )
            c.commit()
            key = "antigravity:" + sid
            self.assertEqual([x["key"] for x in t.agy_list()], [key])
            r = t.load(key)
            self.assertEqual([x["body"] for x in r["rows"]], ["甲", "乙"])
            self.assertTrue(r["meta"]["limited"])
            card = completed(r)
            card.update(origin="person", external_evidence="")
            card["tasks"][0]["checks"]["handoff"] = "na"
            self.assertEqual(t.assess(card, r)["label"], "Q")
            c.execute("UPDATE conversations_fts SET user_step_byte_offsets='[[3,0]]'")
            c.commit()
            r = t.load(key)
            self.assertTrue(r["meta"]["missing_body"])
            self.assertEqual(r["meta"]["missing_steps"], [7])
            c.execute("INSERT INTO conversations_fts VALUES (?,1,1,'[]','')", (sid,))
            c.commit()
            c.close()
            self.assertEqual(list(t.agy_list()), [])
            with self.assertRaises(ValueError):
                t.load(key)

    def test_example_matches_documentation(self):
        path = Path(__file__).resolve().parent.parent / "references/example-card.json"
        self.assertEqual(json.loads(path.read_text()), self.c)


if __name__ == "__main__":
    unittest.main(verbosity=2)
