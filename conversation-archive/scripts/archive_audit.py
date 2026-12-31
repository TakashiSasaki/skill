#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Capture and verify one local conversation, independently of the writer."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timezone


class Refused(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def sha(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def split_key(key):
    product, _, sid = key.partition(":")
    if product == "hermes":
        valid = re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,159}", sid)
    else:
        valid = product in ("codex", "antigravity") and re.fullmatch(
            r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", sid
        )
    require(valid, "完全なサービス名と ID を指定してください")
    return product, sid


def profile(product, root=None):
    if not root:
        root = {
            "hermes": os.getenv("HERMES_HOME") or "~/.hermes",
            "codex": os.getenv("CODEX_HOME") or "~/.codex",
            "antigravity": "~/.gemini/antigravity-cli",
        }[product]
    return Path(root).expanduser().resolve(strict=True)


@contextmanager
def reader(path):
    require(path.is_file() and not path.is_symlink(), "管理DBの実体を確認できません")
    conn = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only=ON")
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("BEGIN")
        yield conn
    finally:
        conn.close()


def digest_rows(rows):
    digest = hashlib.sha256()
    count = 0
    for row in rows:
        for value in row:
            data = value if isinstance(value, bytes) else json.dumps(value).encode()
            digest.update(b"B" if isinstance(value, bytes) else b"J")
            digest.update(len(data).to_bytes(8, "big"))
            digest.update(data)
        count += 1
    require(count, "本文が空です")
    return count, digest.hexdigest()


def flags(rows):
    result = {}
    for sid, *values in rows:
        require(all(v in (0, 1) for v in values), "不明な状態値です")
        result[sid] = list(map(bool, values))
    return result


def hermes(c, sid):
    states = flags(c.execute("SELECT id,archived,pinned,hidden FROM sessions"))
    require(sid in states, "セッションがありません")
    row = c.execute(
        """SELECT source,started_at,ended_at,end_reason,turn_started_at,
        parent_session_id,runtime_revision,runtime_generation,transcript_revision,
        last_activity_at,handoff_state,title,chat_id,session_key
        FROM sessions WHERE id=?""",
        (sid,),
    ).fetchone()
    rows = c.execute(
        """SELECT id,role,content,tool_name,timestamp,active,compacted,
        display_kind,tool_calls,display_order FROM messages WHERE session_id=? ORDER BY id""",
        (sid,),
    )
    return states, digest_rows(rows), dict(row)


def codex(root, sid):
    with reader(root / "state_5.sqlite") as c:
        states = flags(c.execute("SELECT id,archived,is_pinned FROM threads"))
        require(sid in states, "スレッドがありません")
        row = c.execute(
            "SELECT rollout_path,updated_at_ms FROM threads WHERE id=?", (sid,)
        ).fetchone()
        path = Path(row[0])
        if not path.exists() and path.suffix != ".zst":
            path = Path(str(path) + ".zst")
        base = root / ("archived_sessions" if states[sid][0] else "sessions")
        require(
            path.is_absolute()
            and path.is_file()
            and not path.is_symlink()
            and path.resolve().is_relative_to(base)
            and path.name.endswith((sid + ".jsonl", sid + ".jsonl.zst")),
            "スレッドの ID、保存先、保管状態が一致しません",
        )
        stat = path.stat()
        if path.suffix == ".zst":
            with subprocess.Popen(
                ["zstd", "-qdc", "--", str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
            ) as proc:
                with proc.stdout:
                    digest = hashlib.file_digest(proc.stdout, "sha256")
                require(proc.wait() == 0, "zstd 展開失敗")
        else:
            with path.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256")
        end = path.stat()
        require(
            (stat.st_ino, stat.st_mtime_ns, stat.st_size)
            == (end.st_ino, end.st_mtime_ns, end.st_size)
            and digest.digest() != hashlib.sha256().digest(),
            "空または変更中のログです",
        )
        return states, (1, digest.hexdigest()), row[1]


def annotations(path):
    # Strip text-format strings and comments together, so literal flags do not
    # override the top-level boolean. Unknown quoting is not a reliable annotation.
    pattern = r"""(?:"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|#[^\n]*)"""
    text = re.sub(pattern, " ", path.read_text(encoding="utf-8"))
    require('"' not in text and "'" not in text and "/" not in text, "未対応の注釈です")
    result = []
    for field in ("archived", "pinned"):
        matches = re.findall(r"\b" + field + r"\s*:\s*(true|false)\b", text)
        require(
            len(matches) <= 1 and len(matches) == len(re.findall(r"\b" + field + r"\b", text)),
            "未対応の注釈形式です",
        )
        result.append(matches == ["true"])
    return result


def antigravity(root, sid):
    folder = root / "annotations"
    require(folder.is_dir(), "注釈ディレクトリがありません")
    with reader(root / "conversation_summaries.db") as c:
        states = {}
        for r in c.execute("""SELECT conversation_id,app_data_dir,status,not_fully_idle,
                              step_count,last_modified_time FROM conversation_summaries"""):
            if r[1] == root.name or (
                r[1] and Path(r[1]).is_absolute() and Path(r[1]).resolve() == root
            ):
                states[r[0]] = [False, False]
                if r[0] == sid:
                    meta = list(r[2:])
        require(sid in states, "会話と保存元を確認してください。CLI と Hub を区別します")
        for f in folder.glob("*.pbtxt"):
            require(not f.is_symlink(), "注釈のリンクを検出しました")
            states[f.stem] = annotations(f)
    with reader(root / "conversations" / (sid + ".db")) as c:
        record = digest_rows(
            c.execute("SELECT idx,step_type,status,step_payload FROM steps ORDER BY idx")
        )
    require(record[0] == meta[2], "ステップ数が一致しません")
    return states, record, meta


def capture(key, root=None):
    product, sid = split_key(key)
    root = profile(product, root)
    if product == "hermes":
        with reader(root / "state.db") as c:
            result = hermes(c, sid)
    elif product == "codex":
        result = codex(root, sid)
    else:
        result = antigravity(root, sid)
    return evidence(root, key, result)


def evidence(root, key, result):
    states, (count, digest), version = result
    sid = split_key(key)[1]
    return dict(
        schema=1,
        time=datetime.now(timezone.utc).isoformat(),
        key=key,
        profile=sha(str(root)),
        flags=states[sid],
        count=count,
        sha256=digest,
        revision=sha(version),
        others={sha(k): v for k, v in states.items() if k != sid},
    )


def compare(before, after, state):
    require(state in ("unchanged", "archived", "active"), "検証する状態を指定してください")
    require(all(before[k] == after[k] for k in ("schema", "key", "profile")), "照合先が異なります")
    old, new = before["others"], after["others"]
    require(all(new.get(k) == v for k, v in old.items()), "他の会話の状態変化または欠落を検出")
    require(
        not any(new[k][0] for k in new.keys() - old.keys()), "保管済みの会話が別途追加されました"
    )
    require(
        before["count"] == after["count"] and before["sha256"] == after["sha256"],
        "内容の変化を検出しました",
    )
    require(before["flags"][1:] == after["flags"][1:], "ピンまたは非表示状態が変わりました")
    if state == "unchanged":
        require(
            before["revision"] == after["revision"] and before["flags"] == after["flags"],
            "対象が更新されました",
        )
    else:
        require(after["flags"][0] == (state == "archived"), "期待した保管状態になっていません")
    return dict(changed=before["flags"][0] != after["flags"][0], added=len(new.keys() - old.keys()))


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("command", choices=["capture", "verify"])
    p.add_argument("key", help="hermes:ID | codex:UUID | antigravity:UUID")
    p.add_argument("file", type=Path, help="private snapshot file")
    p.add_argument("--root", help="local product profile directory")
    p.add_argument("--state", choices=["unchanged", "archived", "active"])
    args = p.parse_args()
    if (args.command == "verify") != bool(args.state):
        p.error("--state is required only with verify")
    try:
        data = capture(args.key, args.root)
        if args.state:
            before = json.loads(args.file.read_text(encoding="utf-8"))
            result = dict(status="verified", **compare(before, data, args.state))
        else:
            with os.fdopen(
                os.open(args.file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w"
            ) as f:
                json.dump(data, f)
            result = dict(status="captured")
        print(json.dumps({**result, **{k: v for k, v in data.items() if k != "others"}}))
    except Exception as e:
        sys.exit(str(e) if isinstance(e, Refused) else "照合不能 " + type(e).__name__)


if __name__ == "__main__":
    main()
