---
name: git-release-gate-isolation-diagnosis
description: >-
  Diagnose release-gate and pre-push hook failures caused by global Git tag
  visibility in shared bare-repo multi-worktree checkouts without mutating
  product code, repo refs, or user Python installs. Use when release-gate tests
  fail against newer tags from sibling branches or require ephemeral Python
  versions (e.g., python3.10) on PATH.
---

# Git Release-Gate Isolation Diagnosis

Use this skill when release-gate tests (such as `tests/test_release_gates.py`
invoking `.githooks/pre-push`) fail on a historical or feature worktree because
the shared bare repository contains newer tags from sibling branches.

## 1. Confirm Tag Ancestry vs. Global Tag Namespace

Compare all tags in the namespace against tags reachable from `HEAD`:

```bash
git rev-parse HEAD
git tag --list 'v0.*' --sort=-v:refname | head -n 10
git tag --merged HEAD --list 'v0.*' --sort=-v:refname | head -n 10
git merge-base --is-ancestor <newer-tag>^{commit} HEAD && echo "ancestor" || echo "not-ancestor"
```

If `<newer-tag>` is **not** an ancestor of `HEAD` while the declared version tag
**is** an ancestor, the failure is global tag-visibility across worktrees rather
than a regression in the branch's code (though the hook is intentionally
guarding against tag regression in the global namespace).

## 2. Build an Ephemeral `/tmp` Test Environment (Zero Repo/Home Mutation)

Never run `uv run` directly inside the worktree if it would create an unwanted
`.venv/`. Keep all temporary runtimes and clones under `/tmp`:

1. **Install target Python runtime into `/tmp` without touching `~/.local/bin/`**:
   ```bash
   WORK="/tmp/rg-diag-$$"
   mkdir -p "$WORK/py310" "$WORK/bin"
   uv python install --install-dir "$WORK/py310" --no-bin 3.10
   ln -s "$(find "$WORK/py310" -name 'python3.10' -type f | head -n 1)" "$WORK/bin/python3.10"
   ```
2. **Create a disposable `pytest` venv in `/tmp`**:
   ```bash
   uv venv -q "$WORK/venv"
   uv pip install -q --python "$WORK/venv/bin/python" pytest
   ```
3. **Create an isolated shallow clone with only `HEAD`-reachable tags**:
   - On shared bare partial clones (`promisor` remotes), full `git clone --no-local --no-tags`
     can fail with `fatal: could not fetch ... from promisor remote`. Use `--depth 1`
     to preserve exact `HEAD` without fetching historical blobs:
   ```bash
   ORIG="/path/to/worktree"
   git clone -q --no-local --no-tags --depth 1 "$ORIG" "$WORK/repo"
   git -C "$ORIG" tag --merged HEAD | while read -r tag; do
       git -C "$WORK/repo" tag "$tag" HEAD
   done
   ```

## 3. Compare Original vs. Isolated Results & Clean Up

Run the exact test suite against both directories with `PATH="$WORK/bin:$PATH"`
and `-rs` (plus `PYTHONDONTWRITEBYTECODE=1` and `-o cache_dir` so `$ORIG` stays clean) to verify skipped tests are no longer skipped:

```bash
(cd "$ORIG" && PYTHONDONTWRITEBYTECODE=1 PATH="$WORK/bin:$PATH" "$WORK/venv/bin/python" -m pytest -q -rs -o cache_dir="$WORK/pytest-cache" tests/test_release_gates.py)
(cd "$WORK/repo" && PATH="$WORK/bin:$PATH" "$WORK/venv/bin/python" -m pytest -q -rs tests/test_release_gates.py)
```

Remove the temporary directory immediately after verification:

```bash
rm -rf "$WORK"
```
