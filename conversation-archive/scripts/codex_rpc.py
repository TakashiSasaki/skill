#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Inspect or archive/restore one independent Codex thread via Codex App Server."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import select
import sqlite3
import subprocess
import sys
import time
import uuid
from contextlib import closing, contextmanager


class Refused(Exception):
    """Safe, fixed diagnostic. Never print raw server messages or conversation text."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused("invalid arguments")


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


@contextmanager
def server():
    # Use the documented line-oriented JSON transport.
    with subprocess.Popen(
        ["codex", "app-server", "--listen", "stdio://"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as proc:
        pending = bytearray()
        serial = 0

        def send(message):
            proc.stdin.write(json.dumps(message).encode() + b"\n")
            proc.stdin.flush()

        def call(method, params):
            nonlocal serial
            serial += 1
            send({"id": serial, "method": method, "params": params})
            deadline = time.monotonic() + 45
            while True:
                start = 0
                while pending.find(b"\n", start) < 0:
                    left = deadline - time.monotonic()
                    if left <= 0 or not select.select([proc.stdout], [], [], left)[0]:
                        raise Refused("App Server timeout")
                    chunk = os.read(proc.stdout.fileno(), 65536)
                    require(chunk, "App Server disconnected")
                    start = len(pending)
                    pending.extend(chunk)
                    require(len(pending) <= 64 * 1024**2, "oversized RPC message")
                line, _, rest = pending.partition(b"\n")
                pending[:] = rest
                reply = json.loads(line)
                if "method" in reply and "id" not in reply:
                    continue
                require(
                    reply.get("id") == serial
                    and "method" not in reply
                    and "error" not in reply
                    and isinstance(reply.get("result"), dict),
                    "unexpected or failed RPC response",
                )
                return reply["result"]

        try:
            info = call(
                "initialize",
                {
                    "clientInfo": {"name": "conversation_archive", "version": "1.0"},
                    "capabilities": {"experimentalApi": True},
                },
            )
            send({"method": "initialized"})
            yield call, info
        finally:
            try:
                proc.stdin.close()
                proc.wait(timeout=2)
            except (BrokenPipeError, subprocess.TimeoutExpired):
                proc.kill()


def query(home, filename, sql, args):
    path = home / filename
    require(path.resolve(strict=True) == path, "unexpected database path")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only = ON")
        return db.execute(sql, args).fetchall()


def metadata(home, tid):
    locks = home / "thread-writer-locks"
    require(
        locks.is_dir() and not locks.is_symlink() and not os.path.lexists(locks / (tid + ".lock")),
        "unknown or busy thread writer",
    )
    # Check both directions, including previously archived children and side conversations.
    rows = query(
        home,
        "state_5.sqlite",
        """
        SELECT archived, updated_at_ms, rollout_path, archived_at
          FROM threads WHERE id=? AND is_pinned=0 AND thread_source='user'
           AND attached_thread_parent_id IS NULL AND history_mode='paginated'
           AND NOT EXISTS (SELECT 1 FROM threads WHERE attached_thread_parent_id=?)
           AND NOT EXISTS (SELECT 1 FROM thread_spawn_edges
                            WHERE parent_thread_id=? OR child_thread_id=?)""",
        (tid,) * 4,
    )
    require(len(rows) == 1, "missing, pinned, related or unsupported thread")
    archived, updated, path, stamp = rows[0]
    require(
        archived in (0, 1) and bool(archived) == (stamp is not None) and isinstance(updated, int),
        "unknown archive state",
    )
    require(
        not query(home, "queue_1.sqlite", "SELECT 1 FROM queued_items WHERE thread_id=?", (tid,)),
        "queued work",
    )
    require(
        not query(
            home,
            "goals_1.sqlite",
            """
        SELECT 1 FROM thread_goals WHERE thread_id=? AND status IS NOT 'complete'
        UNION ALL SELECT 1 FROM thread_goal_continuation_deferrals WHERE thread_id=?""",
            (tid, tid),
        ),
        "unfinished goal",
    )
    return rows[0]


def rollout(home, filename, tid, archived):
    path = Path(filename)
    if not path.exists() and path.suffix == ".jsonl":
        path = Path(filename + ".zst")
    root = home / ("archived_sessions" if archived else "sessions")
    require(
        path.resolve(strict=True) == path
        and path.is_relative_to(root)
        and path.is_file()
        and path.name.endswith((tid + ".jsonl", tid + ".jsonl.zst")),
        "unexpected rollout path",
    )
    return path


def inspect(call, home, tid, version):
    row = metadata(home, tid)
    archived, updated, filename, _ = row
    path = rollout(home, filename, tid, archived)
    first = path.stat()
    require(first.st_size > 0, "empty history")
    with path.open("rb") as file:
        content = hashlib.file_digest(file, "sha256").hexdigest()
    thread = call("thread/read", {"threadId": tid, "includeTurns": True})["thread"]
    require(
        thread["id"] == tid
        and thread["ephemeral"] is False
        and thread["parentThreadId"] is None
        and thread["forkedFromId"] is None
        and thread["status"]["type"] in ("idle", "notLoaded")
        and rollout(home, thread["path"], tid, archived) == path,
        "active, related or inconsistent thread",
    )
    turns = thread["turns"]
    require(
        isinstance(turns, list)
        and turns
        and all(t["status"] == "completed" and t["error"] is None for t in turns),
        "incomplete or failed turns",
    )
    saved = query(
        home,
        "thread_history_1.sqlite",
        """
        SELECT turn_id, status, completed_at, final_agent_item_id FROM thread_turns
         WHERE thread_id=? ORDER BY rollout_ordinal""",
        (tid,),
    )
    require(
        [t["id"] for t in turns] == [t[0] for t in saved]
        and all(t[1] == "completed" and t[2] is not None for t in saved)
        and saved[-1][3],
        "partial history or missing final answer",
    )
    last = path.stat()
    require(
        (first.st_ino, first.st_mtime_ns, first.st_size)
        == (last.st_ino, last.st_mtime_ns, last.st_size)
        and metadata(home, tid) == row,
        "state changed during inspection",
    )
    body = digest([content, saved, turns])
    return {
        "id": tid,
        "archived": bool(archived),
        "turn_count": len(turns),
        "run_state": thread["status"]["type"],
        "pinned": False,
        "version": version,
        "updated_ms": updated,
        "fingerprint": digest([str(home), version, tid, row, body]),
    }, body


def arguments(argv):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("thread_id")
    parser.add_argument("--current-thread", action="append", help="additional protected UUID")
    parser.add_argument("--apply", choices=["archive", "restore"], action="append")
    parser.add_argument("--expect", help="fingerprint from preview", action="append")
    args = parser.parse_args(argv)
    tid = args.thread_id
    protected = set(args.current_thread or [])
    if os.getenv("CODEX_THREAD_ID"):
        protected.add(os.environ["CODEX_THREAD_ID"])
    require(
        protected
        and all(uuid.UUID(x).int and str(uuid.UUID(x)) == x for x in protected | {tid})
        and tid not in protected,
        "current or unknown thread ID",
    )
    if not args.apply and not args.expect:
        return tid, None, None
    require(
        len(args.apply or []) == len(args.expect or []) == 1
        and re.fullmatch("[a-f0-9]{64}", args.expect[0]),
        "use --apply archive|restore together with --expect SHA256",
    )
    return tid, args.apply[0], args.expect[0]


def main(argv=None):
    attempted = False
    try:
        tid, action, expected = arguments(argv)
        home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex").resolve(strict=True)
        metadata(home, tid)  # Reject unknown profiles and protected threads before startup.
        with server() as (call, info):
            require(Path(info["codexHome"]).resolve(strict=True) == home, "wrong Codex home")
            match = re.search(r"/(\d+\.\d+\.\d+[-+.a-zA-Z0-9]*) ", info["userAgent"])
            require(match, "unknown server version")
            before, body = inspect(call, home, tid, match[1])
            after = before
            if action:
                require(before["archived"] == (action == "restore"), "already in requested state")
                require(before["fingerprint"] == expected, "reviewed version changed")
                attempted = True
                method = "thread/archive" if action == "archive" else "thread/unarchive"
                result = call(method, {"threadId": tid})
                after, new_body = inspect(call, home, tid, match[1])
                require(
                    (result == {} if action == "archive" else result["thread"]["id"] == tid)
                    and after["archived"] != before["archived"]
                    and body == new_body,
                    "postcondition failed",
                )
        print(
            json.dumps(
                dict(
                    after,
                    before_archived=before["archived"],
                    status="verified" if attempted else "checked",
                )
            )
        )
        return 0
    except (Exception, KeyboardInterrupt) as error:
        print(
            json.dumps(
                {
                    "status": "unverified" if attempted else "refused",
                    "reason": str(error)
                    if isinstance(error, Refused)
                    else "cannot validate Codex state",
                }
            )
        )
        return 3 if attempted else 2


if __name__ == "__main__":
    sys.exit(main())
