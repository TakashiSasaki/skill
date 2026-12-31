---
name: github-exact-head-closeout
description: Close an existing GitHub pull request after a scoped remediation by reconciling live state, exact-head CI and review evidence, the canonical work ledger, guarded merge, and post-merge branch verification. Use when an already reviewed PR has a final CI or review finding to repair; do not use as merge authorization or for unrelated feature work.
---

# GitHub exact-head closeout

Use this skill for the narrow final loop between a known PR finding and a defensible closeout. It complements repository-specific review, CI-closure, stacked-PR, and landing skills; it does not replace them or grant permission to merge.

## Safety boundaries

- Treat GitHub live state as canonical. A remembered SHA, old ledger entry, prior review prose, or local commit is only a lead until re-fetched.
- Require explicit user authorization before merging. Keep implementation, review, merge, deployment, and publication permissions separate.
- Do not weaken or delete a regression assertion to make CI green. Preserve exact external pins, atomic multi-input contracts, read-only permissions, build-only boundaries, and fail-closed validation unless the user explicitly changes the contract.
- Never invent credentials, force-push, rewrite a PR head to make evidence fit, or issue an unbound merge. If a provider mutation is rejected, use only a safe authenticated alternative and otherwise report the blocker.

## Live-state inventory

Before editing, fetch and record:

- PR state, draft status, base branch and SHA, head branch and exact head SHA, mergeability, and changed files;
- the target branch ref itself (for example `git/ref/heads/<base>`), because PR `base_sha` can be stale or describe only the PR snapshot;
- workflow runs associated with the exact current head, not merely the latest runs by workflow name;
- review submissions, ordinary PR comments, inline review threads and resolution state, PR reactions, and relevant comment/review-comment reactions.

Keep these surfaces separate. A Codex finding may exist in a submitted review body without an inline thread, and an empty thread list does not prove that the review surface is clean. A prior green run is stale after any head-changing commit.

## Scoped remediation

1. Fetch the file at the exact PR head and retain its current blob SHA.
2. Apply the smallest coherent repair on the PR branch. For a workflow path-filter repair, compare the old and new text and confirm that only the intended trigger entry changed; do not reconstruct unrelated workflow logic from memory.
3. Write through the authenticated repository connector/API using the fetched blob SHA and an explicit branch. Re-fetch the PR immediately and treat the resulting commit as the new qualification frontier.
4. If workflow-file mutation is blocked by a safety gate, do not move the test, skip the check, or weaken validation. Try an authenticated, in-scope alternative; if none exists, stop and report the exact failure.

## Exact-head qualification

After every head change:

- enumerate every required workflow run for that exact SHA and poll the same run identifiers while they are live;
- accept a workflow only after its required aggregate conclusion is terminal `success`; pending, cancelled, failed, missing, or old-SHA results are not green;
- inspect the integrated compatibility job far enough to prove the contract-specific path ran: exact source pins, atomic publication inputs, pristine/contract tests before staging, assembly, translations, static build, generated navigation/glossary, provenance, URL/link validation, and artifacts as applicable;
- distinguish conditionally skipped subjobs from a successful aggregate according to the repository's own gate, and report the distinction rather than silently treating every skipped job as success.

Do not request another whole-stack review merely because a bounded remediation changed the head when the governing review policy forbids duplication. Rebind the targeted finding and its validation evidence to the new head instead.

## Review and ledger reconciliation

- Classify each finding as addressed, actionable, invalid, out of scope, or evidence-insufficient. Preserve the historical finding record.
- Reply to the existing inline thread and resolve it only when a thread exists and the exact remediation is verified. If the finding lives only in a review body, record the disposition in an existing PR comment; never manufacture a thread or reopen an already resolved finding.
- Maintain one canonical work-ledger comment. Update it after the coherent exact-head evidence frontier is known and again after merge. Record pre-fix head, remediation/final exact head, base, applicable run IDs, exact external revisions, finding dispositions, unresolved count, merge readiness, merge SHA when available, and the explicit stop boundary.

## Guarded merge and post-merge proof

Immediately before merging, refresh PR state, target branch HEAD, mergeability, review/thread state, and exact-head checks. Stop if the head, base, target, scope, or required evidence moved unexpectedly. Use the repository's current merge convention, the strongest available expected-head precondition, and the user's explicit authorization.

After the provider reports success, read back the PR and target ref. Confirm:

- PR is merged and the returned merge SHA is recorded as the target branch's final revision, not as the PR head;
- target branch HEAD equals that actual merge SHA and the accepted PR head is an ancestor;
- required files/contracts landed, no merge-specific conflict remains, and no unresolved review thread or blocker was introduced;
- the canonical ledger contains the final merge state and explicitly says which later session or scope was not started.

## Closeout report

Report the old head, remediation commit, final exact head, merge commit, merged state, each required workflow and its bound SHA, review finding dispositions, unresolved findings/threads, target branch and external qualification revisions, any tool/credential failures, timing, and remaining work. Keep the final report concise but distinguish historical evidence from current exact-head evidence.
