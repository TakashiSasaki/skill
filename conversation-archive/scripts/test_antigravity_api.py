# SPDX-License-Identifier: MIT
"""オフライン検証。すべての接続を差し替え、実環境の変数を参照しない。"""

import importlib.util
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import UUID


spec = importlib.util.spec_from_file_location(
    "antigravity_api", Path(__file__).with_name("antigravity_api.py")
)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)
TARGET, CURRENT = (str(UUID(int=i)) for i in (1, 2))
SECRET = "mock-only-do-not-output"
ENV = {
    "ANTIGRAVITY_CONVERSATION_ID": CURRENT,
    "ANTIGRAVITY_CSRF_TOKEN": SECRET,
    "ANTIGRAVITY_LS_ADDRESS": "localhost:43210",
    "HTTP_PROXY": "http://proxy.invalid",
}


def item(**annotations):
    return {
        "id": TARGET,
        "metadata": {"createTime": "2026-01-02T03:04:05.123456789Z", "rootConversationId": TARGET},
        "state": {
            "runState": "RUN_STATE_IDLE",
            "updateTime": "2026-01-02T03:04:10Z",
            "summary": "private-summary",
        },
        "annotations": annotations,
    }


def reply(data, code=200, media="application/json", remaining=0):
    response = Mock(status=code, length=remaining)
    response.getheader.return_value = media
    response.read.return_value = data if isinstance(data, bytes) else json.dumps(data).encode()
    return response


def apply(before, action="archive"):
    return [TARGET, "--apply", action, "--expect", api.fingerprint(before)]


class AntigravityTest(unittest.TestCase):
    def run_cli(self, args, responses, code, **overrides):
        captured = io.StringIO()
        with (
            patch.dict(api.os.environ, {**ENV, **overrides}, clear=True),
            patch.object(api.http.client, "HTTPConnection") as connect,
            redirect_stdout(captured),
            redirect_stderr(captured),
        ):
            http = connect.return_value
            http.getresponse.side_effect = responses
            self.assertEqual(api.main(args), code)
        self.assertNotIn(SECRET, captured.getvalue())
        self.assertNotIn("private-summary", captured.getvalue())
        result = json.loads(captured.getvalue())
        self.assertEqual(connect.call_count, len(responses))
        self.assertEqual(http.close.call_count, len(responses))
        self.assertEqual(http.request.call_count, len(responses))
        self.assertEqual(http.getresponse.call_count, len(responses))
        expected_host = (
            "::1" if overrides.get("ANTIGRAVITY_LS_ADDRESS", "").startswith("[") else "127.0.0.1"
        )
        for call in connect.call_args_list:
            self.assertEqual(call.args, (expected_host, 43210))
            self.assertGreater(call.kwargs["timeout"], 0)
        for i, call in enumerate(http.request.call_args_list):
            method, path, raw, headers = call.args
            rpc = "UpdateConversation" if i == 1 else "GetConversation"
            self.assertEqual((method, path), ("POST", "/product.v1.ConversationService/" + rpc))
            self.assertEqual(headers["x-antigravity-csrf-token"], SECRET)
            self.assertEqual(headers["Connect-Protocol-Version"], "1")
            self.assertEqual(headers["Content-Type"], "application/json")
            body = {"conversationId": TARGET}
            if i == 1:
                body["annotations"] = {"archived": "archive" in args}
            self.assertEqual(json.loads(raw), body)
        return result

    def test_default_check_and_archive_restore(self):
        fresh, saved = item(), item(archived=True)
        checked = self.run_cli([TARGET], [reply(fresh)], 0)
        self.assertEqual(checked["status"], "checked")
        self.assertEqual(checked["fingerprint"], api.fingerprint(fresh))
        saved_result = self.run_cli(apply(fresh), [reply(fresh), reply(saved), reply(saved)], 0)
        self.assertTrue(saved_result["archived"])
        self.assertEqual(saved_result["fingerprint"], api.fingerprint(saved))
        restored = self.run_cli(
            apply(saved, "restore"),
            [reply(saved), reply(item(archived=False)), reply(fresh)],
            0,
            ANTIGRAVITY_LS_ADDRESS="[::1]:43210",
        )
        self.assertFalse(restored["archived"])
        self.assertEqual(restored["status"], "verified")

    def test_no_op_preserves_flags(self):
        for value, action in [(True, "archive"), (False, "restore")]:
            data = item(archived=value, tags=["tag"], title="demo")
            result = self.run_cli(apply(data, action), [reply(data)], 0)
            self.assertEqual(result["status"], "unchanged")

    def test_exactly_one_target_and_action(self):
        args = apply(item())
        for wrong in (
            [],
            [TARGET[:8]],
            [CURRENT],
            [TARGET, CURRENT],
            [TARGET, SECRET],
            args[:3],
            [TARGET, *args[3:]],
            args + args[1:3],
            args + args[3:],
            args[:-1] + ["unknown"],
            [TARGET, "--apply", "delete"],
        ):
            self.run_cli(wrong, [], 2)

    def test_only_authorized_local_environment(self):
        for key in (
            "ANTIGRAVITY_LS_ADDRESS",
            "ANTIGRAVITY_CONVERSATION_ID",
            "ANTIGRAVITY_CSRF_TOKEN",
        ):
            self.run_cli([TARGET], [], 2, **{key: ""})
        self.run_cli([TARGET], [], 2, ANTIGRAVITY_CSRF_TOKEN=SECRET + "\n")
        for host in (
            "example.invalid:80",
            "0.0.0.0:80",
            "127.0.0.1:65536",
            "localhost:0",
            "localhost:80@evil.invalid",
            "127.0.0.1:80/",
            "localhost:80\r\nX:1",
        ):
            self.run_cli([TARGET], [], 2, ANTIGRAVITY_LS_ADDRESS=host)

    def test_unsafe_or_unknown_target(self):
        variants = [item(pinned=True), item(pinned=0), item(archived="false"), item(extra=True)]
        for key, value in (
            ("id", CURRENT),
            ("metadata", {}),
            ("annotations", None),
            ("state", {}),
            ("error", "permission denied"),
        ):
            variants.append({**item(), key: value})
        for state in ("RUN_STATE_RUNNING", "RUN_STATE_CANCELLING", "", "other"):
            data = item()
            data["state"]["runState"] = state
            variants.append(data)
        for data in variants:
            result = self.run_cli([TARGET], [reply(data)], 2)
            self.assertEqual(result["status"], "refused")

    def test_child_out_of_scope(self):
        for field in ("parentConversationId", "rootConversationId"):
            child = item()
            child["metadata"][field] = CURRENT
            result = self.run_cli(apply(child), [reply(child)], 2)
            self.assertEqual(result["reason"], "related_conversation")

    def test_stale_approval(self):
        later = item()
        later["state"]["updateTime"] = "2026-01-02T03:05:10Z"
        for changed in (item(title="changed"), item(archived=True), later):
            result = self.run_cli(apply(item()), [reply(changed)], 2)
            self.assertEqual(result["reason"], "stale_fingerprint")

    def test_refuse_errors_and_redirection_without_disclosure(self):
        duplicate = json.dumps(item())[:-1] + ', "annotations": {}}'
        for error in [
            reply(item(), 307),
            reply(SECRET, 403),
            reply(item(), 200, "text/html"),
            reply(duplicate.encode()),
            reply(b"{"),
            reply(b"x" * 1048577),
            reply(item(), remaining=1),
            api.http.client.BadStatusLine(SECRET),
        ]:
            self.run_cli(apply(item()), [error], 2)

    def test_uncertain_write_never_retried(self):
        saved = item(archived=True)
        for tail in (
            [TimeoutError(SECRET)],
            [reply(saved, 307)],
            [reply(item())],
            [reply(saved), reply(item())],
            [reply(saved), reply(item(archived=True, title="new"))],
            [reply(saved), reply({**saved, "id": CURRENT})],
            [reply(saved), reply(item(archived=True, pinned=True))],
        ):
            result = self.run_cli(apply(item()), [reply(item()), *tail], 3)
            self.assertEqual(result["status"], "unverified")


if __name__ == "__main__":
    unittest.main()
