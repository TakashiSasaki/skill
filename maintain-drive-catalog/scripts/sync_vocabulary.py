#!/usr/bin/env python3
"""Idempotent append-only vocabulary synchronization from assets/vocabulary.json to catalog SQLite."""
from __future__ import annotations

import argparse
import hashlib
import json
from contextlib import closing
from pathlib import Path

import body_store as store

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT.parent / "assets"
VOCAB_PATH = ASSETS / "vocabulary.json"
VERSIONS_PATH = ASSETS / "VERSIONS.json"


def sync_vocabulary(con, *, vocab_path: Path = VOCAB_PATH, versions_path: Path = VERSIONS_PATH, apply: bool = False) -> dict:
    raw = vocab_path.read_bytes()
    vocab_sha = hashlib.sha256(raw).hexdigest()
    vocab = json.loads(raw.decode("utf-8"))
    versions = json.loads(versions_path.read_text(encoding="utf-8"))
    if versions.get("vocabulary_sha256") and versions["vocabulary_sha256"] != vocab_sha:
        raise ValueError(
            f"vocabulary_sha256 mismatch: VERSIONS.json={versions['vocabulary_sha256']} actual={vocab_sha}"
        )

    inserted = {}
    con.execute("BEGIN IMMEDIATE")
    try:
        for name in ("axes", "options", "roles", "kinds", "aliases"):
            rows = vocab[name]
            if not rows:
                inserted[name] = 0
                continue
            marks = ",".join("?" for _ in rows[0])
            before = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
            con.executemany(f"INSERT OR IGNORE INTO {name} VALUES ({marks})", rows)
            after = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
            inserted[name] = after - before

        fk_err = con.execute("PRAGMA foreign_key_check").fetchone()
        if fk_err:
            raise ValueError(f"Foreign key violation after vocabulary sync: {fk_err}")

        if apply:
            con.execute(
                "INSERT OR REPLACE INTO settings(name, value) VALUES('vocabulary_version', ?)",
                (versions["vocabulary_version"],),
            )
            con.execute(
                "INSERT OR REPLACE INTO settings(name, value) VALUES('vocabulary_sha256', ?)",
                (vocab_sha,),
            )
            con.commit()
        else:
            con.rollback()
    except BaseException:
        if con.in_transaction:
            con.rollback()
        raise

    return {
        "vocabulary_version": versions["vocabulary_version"],
        "vocabulary_sha256": vocab_sha,
        "inserted": inserted,
        "applied": apply,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Sync append-only vocabulary.json into a catalog SQLite DB.")
    ap.add_argument("--db", required=True, type=Path)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true", help="Dry-run without committing (default)")
    mode.add_argument("--apply", action="store_true", help="Commit changes to DB")
    args = ap.parse_args(argv)

    with closing(store.connect(args.db, readonly=False if args.apply else False)) as con:
        res = sync_vocabulary(con, apply=args.apply)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
