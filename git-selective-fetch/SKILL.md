---
name: git-selective-fetch
description: Restrict Git fetches to selected remote branches and remove unneeded local or remote-tracking refs when requested. Use for fetch refspec configuration, not sparse checkout.
---

# Fetch Only Selected Git Branches

Use this skill when someone wants `git fetch` to update only selected branches, or wants an unneeded local branch or cached remote-tracking ref removed.

## Inspect the repository

Before changing refs or fetch behavior, identify the active repository, branch, upstream, remotes, and worktrees:

```sh
git status --short --branch
git branch -avv
git remote -v
remote=origin
git config --show-origin --get-all "remote.${remote}.fetch"
git worktree list --porcelain
```

Treat these as separate things:

- `refs/heads/<branch>` is a local branch.
- `refs/remotes/<remote>/<branch>` is a local cached remote-tracking ref.
- `remote.<remote>.fetch` controls which remote refs a fetch maps locally.
- `branch.<branch>.remote` and `branch.<branch>.merge` select an upstream; they do not limit fetches.

Preserve unrelated remotes and refs. A repository may have many cached remote-tracking refs without fetching them on every future fetch. Fetch refspecs can have multiple values and come from included or global config; inspect every origin before editing. A local replacement does not remove a wildcard contributed by another config file. Avoid changing global config unless the user requests that broader scope.

## Restrict future fetches

For one remote and one branch, replace that remote's fetch refspec with an exact mapping:

```sh
remote=origin
branch=main
git config --local --replace-all \
  "remote.${remote}.fetch" \
  "+refs/heads/${branch}:refs/remotes/${remote}/${branch}"
```

This example keeps the common `+` force-update marker used by Git's default branch-fetch refspec. When narrowing an existing refspec, preserve its current `+` behavior. Omit `+` if non-fast-forward updates to the remote-tracking ref should be rejected.

For remote `origin` and branch `main`, the resulting value is:

```text
+refs/heads/main:refs/remotes/origin/main
```

After this, `git fetch <remote>` uses only that mapped branch refspec. Git may also auto-follow tags that point into fetched history; when strict branch-only behavior is needed, disable tag following too. The setting is local to this repository. It does not change the branch's upstream and does not restrict other remotes. `git fetch --all` still visits every configured remote, applying each remote's own refspec.

For a one-time fetch without changing persistent configuration, provide an explicit source and destination refspec:

```sh
git fetch origin '+refs/heads/main:refs/remotes/origin/main'
```

Substitute the remote and branch names. Omit the leading `+` when a non-fast-forward update should be rejected. If strict exclusion of automatically followed tags is also required, use `--no-tags` for the one-time fetch or set `remote.<name>.tagOpt` to `--no-tags` locally.

## Remove refs only when requested

Changing the fetch refspec does not delete remote-tracking refs that were fetched earlier. If the user asks to remove a cached ref, remove only the local tracking ref, for example:

```sh
git branch -dr origin/obsolete
```

This does not delete the branch on the server. Deleting a local branch is separate: check whether it is checked out in any worktree and whether it contains unmerged work first. Use `git branch -d <branch>` for a safely merged branch; use `-D` only when the user has explicitly authorized discarding the local branch reference. Never use `git push --delete` to satisfy a request to remove only a local ref.

Before deleting a remote-tracking ref, check whether a local branch still names it as its upstream. Removing the cached ref does not clear that branch's upstream configuration.

## Verify

Read back the configured refspec and inspect local branches and remote-tracking refs after the change:

```sh
remote=origin
git config --local --get-all "remote.${remote}.fetch"
git branch -avv
git status --short --branch
```

If a fetch is part of the requested work, run `git fetch <remote>` and confirm its output reflects only the intended mapping. Report which refs were deleted, which cached refs remain, and that the remote branch itself was left unchanged when only local cleanup was requested.
