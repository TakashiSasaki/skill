#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""別の Antigravity 会話から、指定した一件の保管状態を確認・変更する。"""

import argparse
import hashlib
import http.client
import json
import os
import re
from datetime import datetime
from uuid import UUID


class Refused(Exception):
    """外部の文字列を含まない固定の理由コードだけを返す。"""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused("invalid_arguments")


def arguments(argv):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("id", metavar="UUID")
    parser.add_argument("--apply", choices=("archive", "restore"), action="append")
    parser.add_argument("--expect", metavar="SHA256", action="append")
    args = parser.parse_args(argv)
    if args.apply or args.expect:
        if (
            len(args.apply or []) != 1
            or len(args.expect or []) != 1
            or not re.fullmatch("[a-f0-9]{64}", args.expect[0])
        ):
            raise Refused("require_one_action_and_fingerprint")
        return args.id, args.apply[0], args.expect[0]
    return args.id, "check", None


def valid_id(value):
    try:
        parsed = UUID(value)
        return parsed.int != 0 and str(parsed) == value
    except (ValueError, AttributeError):
        return False


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise Refused("duplicate_key")
    return result


class Conversation:
    """接続先と対象を一度だけ決定する。認証情報は子プロセスに渡さない。"""

    def __init__(self, target):
        current = os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "")
        if not valid_id(target) or not valid_id(current) or current == target:
            raise Refused("invalid_or_current_id")
        address = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "")
        match = re.fullmatch(r"(127\.0\.0\.1|localhost|\[::1\]):([1-9][0-9]{0,4})", address)
        if not match or int(match[2]) > 65535:
            raise Refused("invalid_loopback_address")
        self.host = "::1" if match[1] == "[::1]" else "127.0.0.1"
        self.port = int(match[2])
        self.token = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "")
        if not re.fullmatch(r"[!-~]{1,1024}", self.token):
            raise Refused("invalid_session")
        self.target = target
        self.attempted = False

    def request(self, archived=None):
        body = {"conversationId": self.target}
        method = "GetConversation"
        if archived is not None:
            if not isinstance(archived, bool) or self.attempted:
                raise Refused("invalid_or_repeated_update")
            method = "UpdateConversation"
            body["annotations"] = {"archived": archived}
        headers = {
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": self.token,
        }
        # 数値のループバックへ直結。環境の HTTP プロキシとリダイレクトは使わない。
        conn = http.client.HTTPConnection(self.host, self.port, timeout=5)
        try:
            conn.set_debuglevel(0)
            if archived is not None:
                self.attempted = True
            conn.request(
                "POST",
                "/product.v1.ConversationService/" + method,
                json.dumps(body).encode(),
                headers,
            )
            response = conn.getresponse()
            if response.status != 200:
                raise Refused("http_failure")
            media = response.getheader("Content-Type", "").split(";", 1)[0]
            if media.strip().lower() != "application/json":
                raise Refused("unexpected_content_type")
            limit = 1024 * 1024
            raw = response.read(limit + 1)
            if len(raw) > limit or response.length not in (None, 0):
                raise Refused("invalid_length")
        finally:
            conn.close()
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
        validate(data, self.target)
        return data


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,9})?Z", value
    ):
        raise Refused("invalid_version")
    try:
        datetime.strptime(value[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        raise Refused("invalid_version") from None


def validate(data, target):
    # 同梱の conversations スキルが定義する Conversation のみ受理する。
    if not isinstance(data, dict) or data.keys() != {"id", "metadata", "annotations", "state"}:
        raise Refused("unexpected_response")
    if data["id"] != target:
        raise Refused("different_id")
    meta, ann, state = data["metadata"], data["annotations"], data["state"]
    for part, fields in (
        (
            meta,
            {
                "createTime",
                "projectId",
                "environmentId",
                "parentConversationId",
                "rootConversationId",
                "tags",
            },
        ),
        (ann, {"title", "tags", "archived", "pinned", "starred", "conversationGroupId"}),
        (state, {"summary", "runState", "updateTime"}),
    ):
        if not isinstance(part, dict) or part.keys() - fields:
            raise Refused("unknown_schema")
        for name, value in part.items():
            if name == "tags":
                valid = isinstance(value, list) and all(isinstance(t, str) for t in value)
            elif name in ("archived", "pinned", "starred"):
                valid = isinstance(value, bool)
            else:
                valid = isinstance(value, str)
            if not valid:
                raise Refused("unexpected_field_type")
    if meta.get("parentConversationId") or meta.get("rootConversationId", target) != target:
        raise Refused("related_conversation")
    timestamp(meta.get("createTime"))
    timestamp(state.get("updateTime"))
    if state.get("runState") != "RUN_STATE_IDLE":
        raise Refused("not_idle")
    if ann.get("pinned", False):
        raise Refused("pinned")


def fingerprint(data):
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def verify_change(before, after, desired):
    # false が省略される応答を許す。その他の差は独立確認が済むまで保留する。
    left, right = dict(before["annotations"]), dict(after["annotations"])
    left.pop("archived", None)
    if (
        right.pop("archived", False) != desired
        or left != right
        or before["metadata"] != after["metadata"]
        or before["state"] != after["state"]
    ):
        raise Refused("unexpected_change")


def execute(client, action, expected):
    if action not in ("check", "archive", "restore"):
        raise Refused("invalid_action")
    before = client.request()
    original = before["annotations"].get("archived", False)
    final, status = before, "checked"
    if action != "check":
        if fingerprint(before) != expected:
            raise Refused("stale_fingerprint")
        desired = action == "archive"
        status = "unchanged"
        if original != desired:
            updated = client.request(desired)
            verify_change(before, updated, desired)
            final = client.request()
            verify_change(before, final, desired)
            status = "verified"
    return {
        "status": status,
        "id": final["id"],
        "before_archived": original,
        "archived": final["annotations"].get("archived", False),
        "run_state": final["state"]["runState"],
        "pinned": final["annotations"].get("pinned", False),
        "fingerprint": fingerprint(final),
    }


def main(argv=None):
    client = None
    try:
        target, action, expected = arguments(argv)
        client = Conversation(target)
        result = execute(client, action, expected)
    except (
        Refused,
        OSError,
        http.client.HTTPException,
        ValueError,
        RecursionError,
        KeyboardInterrupt,
    ) as exc:
        # HTTP エラー、応答本文、例外の詳細には認証情報が含まれうる。
        uncertain = client is not None and client.attempted
        print(
            json.dumps(
                {
                    "status": "unverified" if uncertain else "refused",
                    "reason": str(exc) if isinstance(exc, Refused) else "request_failed",
                }
            )
        )
        return 3 if uncertain else 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
