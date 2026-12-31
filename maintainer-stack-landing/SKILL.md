---
name: maintainer-stack-landing
description: Land an already reviewed stacked pull-request change across independent authority branches with exact-head merge commits, base-only retargeting, evidence applicability checks, and post-merge qualification. Use only when the user has explicitly authorized merging; never auto-merge, squash, rebase, force-push, or deploy.
---

# Maintainer stack landing

Use this skill for the final landing of an already implemented and reviewed stack. It owns the live-state merge sequence and post-merge verification; it does not implement the change, replace the repository's merge gate, or grant merge authorization.

## Safety boundaries

- Require explicit user authorization to merge. Keep merge, auto-merge, publication, deployment, and protection changes as separate permissions.
- Preserve independent authority histories. Land each authority's stack bottom-up; never merge, rebase, or cherry-pick between authority histories.
- Use merge commits only. Do not squash, rebase, amend, force-push, or create a no-op commit to trigger CI.
- Bind every merge operation to the exact accepted head with the strongest provider/API precondition available, and explicitly select merge-commit mode. Do not fall back to an unbound merge because a convenient CLI lacks the precondition.
- Treat provider state as live. A remembered SHA, prior review prose, or local branch is only an input to refresh, not proof of current readiness.

## Workflow

1. Record the session start in JST. Read the repository and authority instructions, identify each worktree, and verify that no unrelated worktree or in-progress operation will be overwritten.
2. Resolve and verify the current immutable maintenance procedure, review planner, and shared merge gate from the canonical routing before expanding the PR evidence inventory. Check each declared repository, full commit ID, canonical path, expected blob ID, and required reference closure against that exact commit. If an object is missing locally, try safe retrieval by exact commit ID through authenticated Git and provider APIs, then repeat the object and path checks. Retrievable blobs or same-named local files do not establish commit-to-path provenance. If the pinned commit or required closure remains unavailable, stop the landing path and report the precise resolution failure; do not spend time collecting a full review-history or CI ledger that cannot authorize a merge.
3. Refresh the complete topology before landing: PR state, draft state, authority target, base, head SHA, target SHA, dependency order, mergeability, effective diff, source pins, required checks, reviews, threads, comments, and failure signals. Use [`references/merge-runbook.md`](references/merge-runbook.md) as the compact evidence checklist. When the stack optimizes CI bootstrap, also read [`references/ci-bootstrap-audit.md`](references/ci-bootstrap-audit.md) before accepting the final tip.
4. For CI submission/latest-head closure, use the repository's existing gate and, when available, the complementary `stacked-pr-ci-closure` skill. Keep CI applicability, review applicability, and merge authorization as separate decisions.
5. Establish an accepted snapshot for one member immediately before merging. It must still be open, non-draft where required, conflict-free/mergeable, at the accepted exact head and intended base, covered by applicable checks and independent review, free of unresolved material findings, and unchanged in logical scope.
6. Land the oldest member of one authority first. After it lands, refresh the successor. If the provider has not retargeted the successor, retarget only its base to the canonical authority branch. Verify that the successor head did not change and re-evaluate only the evidence bindings affected by the base/target change. Never rewrite the head merely to synchronize a base.
   Before landing, check whether the predecessor head branch is also the successor's base branch and whether repository settings automatically delete merged head branches. Do not assume the branch will remain. After the merge, verify that the successor still has a valid base (normally the canonical authority branch), its exact head is unchanged, and mergeability/check applicability remain intact. If automatic deletion leaves an invalid base or changes responsibility, stop and repair only the base relationship through the provider; never rewrite the successor head to compensate.

   For a base-only retarget, prove applicability rather than assuming that a
   green predecessor run transfers. Compare the predecessor merge commit's
   tree with the accepted predecessor head and compare the successor's final
   diff against the new canonical base. Reuse successor exact-head CI/review
   evidence only when the reviewed head, logical diff, authority lineage, and
   required-check scope are unchanged; otherwise obtain only the missing
   targeted validation. This is especially important when the predecessor
   branch is deleted automatically after merge.
7. Do not wait for every intermediate post-merge run by habit. Continue when the successor's applicable evidence and cumulative verification coverage remain valid, but never treat a newer run as inheriting a cancelled run's scope. Runtime/behavioral lower members followed by docs-only members require an explicit cumulative-coverage check.
8. Invoke the merge with `merge_method=merge` and the current exact-head precondition. Announce the merge start and completion. Immediately verify merged state, merge commit SHA, two-parent/history preservation, authority ancestry, accepted head ancestry, target movement, and absence of an unexpected tree or input change.
9. Repeat the live gate for the next member. If any head, conflict, review, check, source pin, or target fact changes unexpectedly, stop that path, classify the blocker, and do not guess. Repair only with a normal additional commit when a real defect requires it; then refresh affected evidence.
10. After the last member of every authority, complete that authority's required final-tip qualification. Do not invent a redundant full run, and do not call an authority complete while required qualification is pending or failed. Observe normal read-only notifications without activating publication or deployment.
11. Finish with exact final authority heads, merge records, reused/reacquired evidence, review dispositions, source/pin closure, remaining post-landing bindings, and session timing. State explicitly that no auto-merge or deployment was enabled. A readiness report is not permission to perform a later merge.

## What counts as a blocker

Stop the affected path for an unexpected head move, conflict, invalidated exact-head evidence, missing required check, review or thread finding, source/blob mismatch, unexpected target/input change, or failed final qualification. Distinguish target-only movement and safe base retarget from a head rewrite or implementation defect. Never conceal provenance differences merely because the source tree is equal.

The merge API returning successfully is not post-merge proof. Verify the provider state and the authority's actual ancestry after every member. If the contract requires independent exact-head coverage that a whole-stack review does not establish, obtain only the missing targeted review; do not create a reassurance loop.

## Failure recovery

When a stack exposes a concrete failure after an otherwise valid landing, use
[`references/failure-recovery.md`](references/failure-recovery.md). In particular,
separate a transport/controller defect from a Bundle or source-lock change, trace
the exact failed job before editing, and revalidate every downstream consumer that
pins the repaired controller. A rerun is acceptable only for an identified
transient failure, at the same immutable head, and only for the failed jobs plus
their required aggregate gate. Never turn a retry into evidence that a changed
head, a different artifact, or a newly activated deployment path is safe.
