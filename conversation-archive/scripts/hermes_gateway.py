#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Preview a closed, standalone Hermes session. Apply only through a running Gateway."""

import argparse
import asyncio
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid

# -I excludes the script directory. Only load our sibling from this trusted package.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive_audit as audit  # noqa: E402


def inspect(root, sid):
    key = "hermes:" + sid
    audit.split_key(key)
    audit.require(sid != os.getenv("HERMES_SESSION_ID"), "依頼用の会話です")
    with audit.reader(root / "state.db") as c:
        records = audit.hermes(c, sid)
        sample = audit.evidence(root, key, records)
        row = records[2]
        audit.require(not any(sample["flags"][1:]), "固定または非表示です")
        audit.require(
            row["ended_at"] is not None
            and row["turn_started_at"] is None
            and row["handoff_state"] in (None, "done", "completed")
            and row["end_reason"] != "compression",
            "終了した単独の会話に限ります",
        )
        audit.require(
            row["source"] not in ("cron", "kanban", "subagent")
            and row["title"] not in ("Bot chat", "Bot Chat")
            and not row["parent_session_id"],
            "特殊な会話または子会話です",
        )
        for sql in (
            "SELECT 1 FROM sessions WHERE parent_session_id=?",
            "SELECT 1 FROM session_turn_leases WHERE conversation_id=?",
            "SELECT 1 FROM session_admissions WHERE target_session_id=? AND status IS NOT 'terminal'",
            "SELECT 1 FROM async_delegations WHERE parent_session_id=? AND (state IS NULL OR state NOT IN ('completed','error'))",
        ):
            audit.require(c.execute(sql, (sid,)).fetchone() is None, "関連会話または処理があります")
        revision, generation = row["runtime_revision"], row["runtime_generation"]
        audit.require(type(revision) is int and type(generation) is int, "会話の版を確認できません")
    state = root / "sessions" / "sessions.json"
    if state.exists():
        entries = json.loads(state.read_text(encoding="utf-8"))
        for item in entries.values():
            if isinstance(item, dict) and item.get("session_id") == sid:
                audit.require(
                    not any(
                        item.get(k)
                        for k in (
                            "active_turn_token",
                            "active_turn_started_at",
                            "resume_pending",
                            "suspended",
                        )
                    ),
                    "中断中または実行中です",
                )
    fingerprint = audit.sha([sample[k] for k in ("profile", "key", "flags", "sha256", "revision")])
    public = dict(
        id=sid,
        archived=sample["flags"][0],
        fingerprint=fingerprint,
        count=sample["count"],
        sha256=sample["sha256"],
    )
    return public, sample, revision, generation


async def change(client, root, sid, action, expect):
    before, original, revision, generation = inspect(root, sid)
    audit.require(
        action in ("archive", "restore") and before["fingerprint"] == expect,
        "対象または版が違います",
    )
    desired = action == "archive"
    if before["archived"] == desired:
        return dict(before, changed=False)
    await client.rpc(
        "session.mutate",
        session_id=sid,
        request_id=uuid.uuid4().hex,
        expected_revision=revision,
        expected_generation=generation,
        operation="sidebar",
        payload={"archived": desired},
    )
    after, current, _, _ = inspect(root, sid)
    audit.compare(original, current, "archived" if desired else "active")
    return dict(after, changed=True)


async def gateway(root, sid, action, expect):
    from hermes_cli.gateway_client import connect_gateway
    from hermes_cli.gateway_runtime import discover_gateway_endpoint
    from hermes_constants import get_hermes_home

    audit.require(get_hermes_home().resolve() == root, "プロファイルが違います")
    owner = discover_gateway_endpoint(root)
    audit.require(
        owner.state == "ready" and owner.endpoint is not None, "稼働中の Gateway が必要です"
    )
    async with connect_gateway(endpoint=owner.endpoint) as client:
        return await change(client, root, sid, action, expect)


def launch(root, sid, action, expect):
    # Hermes' launcher selects the matching Python/dependencies. Replace only the
    # known entry point with this file. All values, including paths, stay in argv.
    cmd = json.loads(
        subprocess.check_output(
            ["hermes", "--print-runtime-command", "--module", "hermes_cli.main"],
            timeout=15,
            stderr=subprocess.DEVNULL,
        )
    )
    tail = "runpy.run_module('hermes_cli.main', run_name='__main__', alter_sys=True)"
    audit.require(
        isinstance(cmd, list)
        and len(cmd) == 4
        and cmd[1:3] == ["-I", "-c"]
        and Path(cmd[0]).is_absolute()
        and "import hermes_bootstrap;" in cmd[3]
        and cmd[3].endswith(tail),
        "未対応の Hermes ランチャーです",
    )
    cmd[3] = cmd[3][: -len(tail)] + "runpy.run_path(sys.argv.pop(1), run_name='__main__')"
    cmd.extend(
        [
            str(Path(__file__).resolve()),
            sid,
            "--apply",
            action,
            "--expect",
            expect,
            "--runtime-profile",
            str(root),
        ]
    )
    cmd.insert(2, "-B")
    os.execv(cmd[0], cmd)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("id", help="complete session ID")
    p.add_argument("--apply", choices=("archive", "restore"), action="append")
    p.add_argument("--expect", action="append")
    p.add_argument("--runtime-profile", help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.apply or args.expect or args.runtime_profile:
        if (
            len(args.apply or []) != 1
            or len(args.expect or []) != 1
            or not re.fullmatch("[0-9a-f]{64}", args.expect[0])
        ):
            p.error("Specify one --apply and --expect with the inspection fingerprint")
    try:
        root = audit.profile("hermes")
        info = inspect(root, args.id)[0]
        if args.apply:
            action, expect = args.apply[0], args.expect[0]
            audit.require(info["fingerprint"] == expect, "対象または版が違います")
            if not args.runtime_profile:
                launch(root, args.id, action, expect)
            audit.require(args.runtime_profile == str(root), "プロファイルが違います")
            info = asyncio.run(gateway(root, args.id, action, expect))
        info["status"] = (
            ("verified" if info["changed"] else "unchanged") if args.apply else "checked"
        )
        print(json.dumps(info))
    except (Exception, KeyboardInterrupt) as error:
        reason = str(error) if isinstance(error, audit.Refused) else type(error).__name__
        uncertain = bool(args.apply and args.runtime_profile)
        print(json.dumps({"status": "unverified" if uncertain else "refused", "reason": reason}))
        sys.exit(3 if uncertain else 2)


if __name__ == "__main__":
    main()
