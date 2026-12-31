---
name: multi-worktree-cleanup
description: Audit and clean up inactive Git worktrees and local branches in multi-worktree or shared-bare repositories. Use for age-based inventory or removal, especially when temporary directories and protected worktrees are involved.
---

# Multi-worktree cleanup

Use this skill for repository worktree and local-branch hygiene. Treat an inventory request as read-only. Remove anything only when the user explicitly asks for cleanup, and keep their age threshold, protected paths, and protected branches scoped to that request rather than turning them into permanent defaults.

## Find and assess candidates

- Identify the repository and target worktree first. Read its applicable `AGENTS.md` and follow project-specific layout and Git-operation rules.
- Use the user's inactivity window. If the user asks for deletion without specifying a window or a concrete candidate set, report available activity dates and clarify the boundary before deleting.
- Compare the UTC cutoff with the latest available signal for each registered worktree: tip commit time, HEAD reflog event (including detached checkouts), attached branch reflog, and newest file modification outside `.git`. Include untracked files in status checks. Recent evidence in any of these signals excludes a worktree from the stale set.
- Inspect linked branches separately from worktrees with no attached branch. For local branches, check the branch reflog and tip date, whether the branch is checked out, and whether its tip is reachable from the relevant base branches. Treat upstream status as a local snapshot unless remote state was deliberately refreshed.
- For temporary directories, inspect both registered worktrees and `.git` pointer files that reference the repository's shared Git directory. Distinguish real registered worktrees from copied or orphaned directories. A `.git` pointer to an active worktree's Git directory can make `git status` from an incomplete duplicate path report false deletions; do not treat that path as an independent checkout. If the pointer target is missing, branch identity and cleanliness cannot be established; report it as an orphaned snapshot.
- Any dirty or untracked worktree needs separate review before removal. Do not discard its contents as a side effect of age-based cleanup.

## Remove only the authorized scope

- Immediately before deletion, recheck the candidate path, branch association, age evidence, status, and every user-specified exclusion. Do not include protected core worktrees or branches.
- Remove a clean linked worktree with a targeted `git worktree remove <path>` before deleting its local branch. Do not use `--force` to discard changes unless the user explicitly authorizes that loss.
- Delete only local branches in scope. Prefer `git branch -d` for branches merged into an applicable base. Use `git branch -D` for unmerged branches only when the user's explicit request covers deleting those branch refs; report which unmerged refs were removed. Do not delete remote branches unless asked.
- In shared-bare workspaces, manage worktrees through Git commands from a worktree. Never edit or remove files directly inside `.bare/`. Avoid blanket Git operations at the workspace root. Do not run `git worktree prune` as routine cleanup.
- If repository instructions call for syncing protected core worktrees but the user says to leave them untouched, do not sync them; use the current local snapshot and disclose that limitation.

## Verify and report

After cleanup, verify that only the intended worktree paths and local branch refs were removed, explicitly protected worktrees and files remain, and protected base refs have not changed. Report counts and names, any dirty or orphaned paths retained for review, unmerged branches removed, and whether remote state was refreshed. Do not run tests for a cleanup-only task.
