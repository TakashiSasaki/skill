---
name: stacked-pr-ci-closure
description: Preserve multi-worktree stacked-PR topology and prove that every in-scope PR is submitted and green on its latest head. Use when completion depends on several dependent pull requests or authority branches; do not use for ordinary single-PR work or as permission to merge or deploy.
---

# Stacked PR CI closure

Use this skill when a change is spread across multiple worktrees or dependent pull
requests and the deliverable is "submitted and CI green". The skill establishes
current-state evidence; it does not replace repository policy, independent review,
required approvals, or merge/deployment authorization.

## Establish the topology first

- Identify the exact worktrees, authority branches, intended PRs, and dependency
  order before editing. Anchor every command to its target worktree; never use a
  blanket root operation such as `git add .`, `git clean`, or `git reset`.
- Re-fetch the remote PR state at the beginning and before the final claim. Treat
  remote PR metadata and CI results as canonical; an earlier observation, local
  branch, or remembered SHA is only a lead.
- Record each PR's number, base branch, head branch, exact head SHA, state, and
  draft status. Preserve independent stacks and explicit cross-stack dependencies;
  do not flatten them merely to reduce the number of PRs.
- Distinguish a dirty local worktree, a deleted upstream tracking ref, and an
  unsubmitted commit from the remote PR head. A local commit is not submitted
  evidence.

## Submit or update without creating churn

- Reuse an existing PR when its objective, base, head, and scope match. Create a
  missing PR with an explicit base and head. Do not create a second PR because a
  status query was stale or a run is still executing.
- Do not merge, auto-merge, force-push, deploy, or promote unless the user has
  separately authorized that operation. "Submitted" normally means an open,
  non-draft PR with the intended exact head, not merged.
- Avoid needless restacks, amendments, or CI reruns: changing the head invalidates
  prior head-specific evidence and can multiply expensive checks.

## Verify CI on the exact current head

- Query the checks for each PR, not only the top PR or the local branch. A check
  from an older SHA cannot prove the current head is green.
- Discover expected workflow identities and required lanes from the actual
  authority configuration; a fixed count of returned green runs cannot prove
  that the required set is complete. Paginate runs, checks and jobs as needed.
  For multiple runs of one workflow at one head, inspect run number, attempt,
  triggering event and input bindings rather than API order or tied timestamps.
  Explicitly classify superseded runs; do not let an old cancellation mask a
  valid current result, or hide a newer applicable failure behind an older green.
- Treat a PR as green only when its required checks have terminal success (and any
  conditionally skipped jobs are accepted by the repository's own aggregate gate)
  with no failure, cancellation, timeout, or pending result. Missing check
  metadata is unknown, not green. Local tests and a green unrelated workflow do
  not substitute for the required PR checks.
- If a run is live, first verify the run/job identifier, then poll that same
  identifier (`gh run view`/`gh run watch` or the repository's equivalent). Do not
  restart a live run merely because an observation timed out. If it fails, inspect
  the exact failed job/log before changing anything; do not rerun already-green
  checks without a concrete reason.
- Keep CI status separate from merge readiness. `CLEAN`/no conflict, approval,
  independent review, and deployment authorization are different facts.

## Final closure evidence

Before reporting completion, enumerate all in-scope open PRs from the remote and
confirm that none was omitted. Produce a compact table or equivalent evidence with:

`PR number | base <- head | exact head SHA | non-draft/open | check result | URL`

The final audit must show that every listed PR has applicable current-head
qualification and no required lane remains pending or failed. State the actual
completion boundary: submitted/CI-qualified does not mean independently
reviewed, merge-ready, merged, live-adopted or published. External dependencies
that are required for the requested boundary block that claim. Report optional
shadow or publication transactions separately, retaining their failures rather
than implying they are green or silently making them new maintenance gates.
A successful local command or an earlier unbound run is insufficient.
