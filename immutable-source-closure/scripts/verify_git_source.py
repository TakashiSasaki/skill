#!/usr/bin/env python3
"""Fail-closed verification of commit/path/blob identities in a Git repository."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import PurePosixPath


HEX_RE = re.compile(r"^[0-9a-f]+$")


class VerificationError(Exception):
    """A source identity did not satisfy the immutable contract."""


def git(repo: str, *args: str) -> str:
    env = os.environ.copy()
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    result = subprocess.run(
        ["git", "-C", repo, *args],
        check=False,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip() or "git command failed"
        raise VerificationError(f"git {' '.join(args)}: {detail}")
    return result.stdout.strip()


def validate_object_id(value: str, expected_length: int, label: str) -> str:
    if len(value) != expected_length or not HEX_RE.fullmatch(value):
        raise VerificationError(
            f"{label} must be a complete lowercase {expected_length}-digit object ID"
        )
    return value


def validate_path(value: str) -> str:
    if not value or value.startswith("/") or "\\" in value or "\x00" in value:
        raise VerificationError(f"source path is not canonical: {value!r}")
    parts = value.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise VerificationError(f"source path is not canonical: {value!r}")
    if str(PurePosixPath(value)) != value:
        raise VerificationError(f"source path is not canonical: {value!r}")
    return value


def parse_entry(value: str) -> tuple[str, str]:
    path, separator, blob = value.partition("=")
    if not separator or not path or not blob:
        raise VerificationError("each --entry must have the form PATH=BLOB_ID")
    return path, blob


def verify(repo: str, commit_arg: str, entries: list[str]) -> list[dict[str, str]]:
    object_format = git(repo, "rev-parse", "--show-object-format")
    if object_format == "sha1":
        object_length = 40
    elif object_format == "sha256":
        object_length = 64
    else:
        raise VerificationError(f"unsupported Git object format: {object_format}")

    commit = validate_object_id(commit_arg, object_length, "commit")
    # Check the object type before peeling it. This deliberately rejects an
    # annotated tag object even though <tag>^\{commit\} would resolve.
    if git(repo, "cat-file", "-t", commit) != "commit":
        raise VerificationError("source revision must name a commit object, not a tag")

    if not entries:
        raise VerificationError("at least one --entry PATH=BLOB_ID is required")

    verified: list[dict[str, str]] = []
    for raw_entry in entries:
        path_arg, blob_arg = parse_entry(raw_entry)
        path = validate_path(path_arg)
        expected_blob = validate_object_id(blob_arg, object_length, "blob")
        object_name = f"{commit}:{path}"
        if git(repo, "cat-file", "-t", object_name) != "blob":
            raise VerificationError(f"source path does not resolve to a blob: {path}")
        actual_blob = git(repo, "rev-parse", object_name)
        if actual_blob != expected_blob:
            raise VerificationError(
                f"blob mismatch for {path}: expected {expected_blob}, got {actual_blob}"
            )
        verified.append({"path": path, "blob": actual_blob})
    return verified


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Verify complete Git commit and exact path/blob identities."
    )
    parser.add_argument("--repo", required=True, help="local Git repository or worktree")
    parser.add_argument("--commit", required=True, help="complete lowercase commit object ID")
    parser.add_argument(
        "--entry",
        action="append",
        required=True,
        metavar="PATH=BLOB_ID",
        help="repository-relative path and its expected complete blob ID; repeatable",
    )
    parser.add_argument("--json", action="store_true", help="emit machine-readable success output")
    args = parser.parse_args(argv)

    try:
        verified = verify(args.repo, args.commit, args.entry)
    except (OSError, VerificationError) as exc:
        print(f"immutable source verification failed: {exc}", file=sys.stderr)
        return 1

    result = {"commit": args.commit, "entries": verified}
    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        print(f"verified commit {args.commit}")
        for entry in verified:
            print(f"  {entry['path']} -> {entry['blob']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
