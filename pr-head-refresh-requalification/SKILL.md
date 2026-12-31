---
name: pr-head-refresh-requalification
description: Refresh an existing GitHub PR branch when an active up-to-date rule requires the current authority target, preserving its reviewed change and requalifying exact-head evidence. Do not use for a base-only retarget, cross-authority restack, or merge authorization.
---

# PR Head Refresh and Requalification

Use this for an existing PR whose live landing rules require its head to include the current target. Follow the repository's update and evidence procedures first; this skill does not replace them or authorize merge, auto-merge, publication, or deployment.

## Establish why the head must change

Refresh live PR and target state before mutation. Record the PR base branch, head branch and full SHA, target ref SHA, merge base, mergeability, effective changed files, and current checks. Read the applicable repository update procedure and query the active ruleset or equivalent branch protection. A `BEHIND` label alone is not proof that the PR head must change; distinguish a strict up-to-date requirement from a base-only retarget or ordinary target movement.

Inspect the repository's existing evidence planner and the relevant prior review, target-freshness record, and qualification checkpoint. Query submitted reviews, ordinary PR comments, inline review threads and resolution state separately. Refresh the required status contexts from the live rule; do not infer them from an old checkpoint or PR UI summary.

## Inspect target-only movement

Compare the current target's movement since the recorded task base or prior target with the experiment's task-owned delta. Check for conflicts and for changes that alter the experiment's meaning, destinations, ownership, validation, publication boundary, or contract. Preserve this distinction:

- the task-owned change range;
- movement on the authority target;
- the merge base and current PR diff;
- any previously qualified combined candidate.

Do not blindly integrate a new target. If its movement conflicts with the task change or invalidates a prior conclusion, stop that PR and report the concrete blocker while continuing unaffected work.

## Construct and inspect a same-authority update

Use the repository-supported procedure to integrate the current target with the existing experiment branch in the same authority. Prefer a normal, non-force update that preserves both histories. Follow the repository's required parent ordering and record the actual parents; do not assume a generic command's parent order. Do not force-push, rewrite target history, cherry-pick across authorities, or rebase only for linearity when a normal update is supported.

Before pushing, verify the local candidate:

- it contains the exact current target and the prior experiment head in its ancestry as required by the procedure;
- the current target's workflow, code, tests, and authority-owned state have not been lost;
- the effective change relative to the current target contains only the experiment's expected files and semantics;
- conflict resolution did not restore stale target content, alter unrelated files, or remove task changes.

When a prior synthetic current-target candidate was qualified, compare the candidate's full tree to that candidate's tree. Record both tree IDs. Equality is strong evidence that the combined content is unchanged; it is not exact-head CI, exact-head review, or proof of correct ancestry. If trees differ, inspect the complete difference and explain it before pushing. Never push an unexplained difference.

Recheck the remote PR head and target immediately before the update. Push only the verified candidate through the repository's supported, non-force path, leave the PR base branch unchanged, and record the new full head SHA, tree SHA, and parent relationship.

## Requalify the exact new head

Treat any new commit as a new qualification frontier, even if its tree matches an earlier candidate. Run the canonical local checks required by the current authority procedure on a checkout of the exact new full SHA. Include the required focused tests, generated or discovery validation when applicable, and whitespace/diff checks. Record each command/result against that SHA.

Refresh remote check runs after the push and prove each required status is bound to the new exact head (for example, through the run's head SHA or check-run commit). A green run on the previous head is stale. Report allowed workflow skips as skips, not passes. If the target moves again, inspect the new movement and live strict-up-to-date rule before deciding whether another update is required.

While CI runs, continue independent checks: inspect the effective diff and ancestry, refresh review surfaces and active rules, compare candidate/tree identities, and prepare the existing durable checkpoint. Do not wait idle for a poll when useful read-only work remains.

## Decide review applicability from the governing planner

Run the repository's effective review-applicability planner after the head refresh. Do not assume that unchanged task files or equal trees automatically extend review to a new merge/update commit. Conversely, do not request a broad fresh review merely because the head SHA changed when the planner accepts the original exact-range review, target-freshness evidence, and combined-candidate qualification.

Make the decision using the actual required coverage and evidence, including:

- original reviewed task range and changed files;
- independent review of target-only movement;
- prior combined candidate and full-tree equality (if available);
- refreshed head, target, ancestry, and effective task delta;
- whether policy requires review of the exact refreshed head or combined tree.

If coverage is missing, request only that scope. Bind the request to the PR, current target/base, exact refreshed head, inspected range or combined-tree scope, changed files, prior task-delta and target-freshness reviews, exact-head validation/CI, findings, and limitations. Verify that the posted result identifies the scope the governing procedure requires. A generic clean summary or a short head prefix is insufficient when explicit range/tree coverage is required. After one equivalent request fails to establish required coverage, do not repeat it without a material change in scope, inputs, policy, or review capability; report `REVIEW_PENDING` and the missing evidence.

## Checkpoint and stop

Update the repository's existing coordination or landing-readiness surface. Record target and experiment SHAs, old/new heads, update method and parent order, old/new trees and comparison result, effective changed files, local validation, exact-head CI, current required contexts, review-planner decision, review/comment/thread findings, blockers, and the next safe human action. Do not create a Git-tracked work diary or a duplicate findings ledger when a canonical surface exists.

Classify each PR as `READY_FOR_HUMAN_AUTHORIZATION`, `REVIEW_PENDING`, `CI_PENDING`, or `BLOCKED` using the repository's actual gate. Readiness is not approval. Stop at human merge authorization; do not merge or enable auto-merge under this skill.
