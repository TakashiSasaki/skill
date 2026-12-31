"""Check a Google Docs stage offline. This program only reads files.

Usage: python check-docs.py MANIFEST.jsonl DOCS_STAGE
Each private manifest line contains key, id, modified. Supply Docs only.
"""
import argparse
import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path


def instant(s):
    if not s:
        return None
    value = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ValueError
    return value.astimezone(dt.timezone.utc)


def lines(f):
    with f.open(encoding="utf-8-sig") as src:
        for line in src:
            yield json.loads(line)


def require(condition):
    if not condition:
        raise ValueError


def inspect_record(row, original):
    require(row["key"] == original["key"] and row["method"] == "google-docs")
    state = row["status"]
    require(state in {"ok", "partial", "empty", "changed", "error"})
    if state == "error":
        require(row["error"] and not row["text"])
        return 0
    raw = row["raw"]
    require(raw["documentId"] == original["id"])
    require(raw["offsetUnit"] == "UTF-16")
    require(raw.get("modified_time", "") == row["modified"] or
            not (raw.get("modified_time") or row["modified"]))
    if state != "changed":
        require(row["modified"] and instant(row["modified"]) == instant(original["modified"]))
    require(state != "ok" or row["text"].strip())
    require(state != "empty" or not row["text"].strip())
    encoded = row["text"].encode("utf-16-le")
    last, tab = 0, None
    for n, p in enumerate(raw["paragraphs"], 1):
        offset, length = p["offset"], p["length"]
        require(isinstance(offset, int) and isinstance(length, int) and length >= 0)
        gap = 0 if n == 1 else 1
        if tab and p.get("tabId") and p["tabId"] != tab:
            gap += 1
        require(p["number"] == n and offset == last + gap)
        require(encoded[2*last:2*offset] == b"\n\x00" * gap)
        last = offset + length
        encoded[2*offset:2*last].decode("utf-16-le")
        tab = p.get("tabId")
    require(len(encoded) == 2 * last)
    return len(raw["paragraphs"])


def run(manifest, stage):
    original, ids, seen, counts = {}, set(), set(), Counter()
    for m in lines(manifest):
        require(type(m["key"]) is int and m["key"] not in original)
        require(m["id"] and m["id"] not in ids)
        ids.add(m["id"])
        original[m["key"]] = m
    require(bool(original))
    n = chars = 0
    for f in sorted(stage.glob("*.jsonl")):
        if f.resolve() == manifest.resolve():
            continue
        for r in lines(f):
            key = r["key"]
            require(key in original and key not in seen)
            n += inspect_record(r, original[key])
            chars += len(r["text"])
            counts[r["status"]] += 1
            seen.add(key)
    summary = dict(expected=len(original), processed=len(seen),
                   missing=len(original)-len(seen), statuses=dict(counts),
                   paragraphs=n, characters=chars)
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if len(seen) == len(original) else 2


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("manifest", type=Path)
    p.add_argument("stage", type=Path)
    args = p.parse_args()
    try:
        sys.exit(run(args.manifest, args.stage))
    except Exception:
        sys.exit("検査に失敗しました。入力一覧と保存データを非公開の環境で照合してください。")
