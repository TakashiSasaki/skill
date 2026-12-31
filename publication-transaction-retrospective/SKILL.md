---
name: publication-transaction-retrospective
description: "Document failures, false starts, and recovery evidence from Site-to-Integration publication transactions without replaying or mutating the live transaction."
---

# Publication Transaction Retrospective

Use this skill when a user asks to capture what failed, what was tried, or what was learned from a Site-to-Integration publication, promotion, or handoff attempt. It produces an evidence-bound retrospective; it does not dispatch workflows, toggle publication controls, create or merge PRs, replay historical runs, or repair production state.

## Reconstruct the attempt

Build the account from live or preserved evidence, keeping each identity separate:

- Site, Integration, and provider authority SHAs;
- workflow run and attempt IDs, event, run head, job and step conclusions;
- PR number, base/head/tree/parent, branch, changed paths, and Git modes;
- control values and trusted pins at the stage where they were read;
- artifact IDs, names, digests, exact member paths, downloaded bytes, and report hashes;
- review-request URL, requested head, acknowledgment reaction, and terminal review state;
- timestamps for dispatch, privileged-job termination, relock writes, and confirmed readbacks.

Prefer exact API records and structured artifacts over issue summaries or workflow titles. Preserve the literal error and exit status when they explain the next decision. Redact tokens and credentials.

## Classify each attempt

For every meaningful action, record: what was attempted, the observable result, what that result proves, and the next adjustment. Distinguish:

- a product or workflow defect;
- an intentional fail-closed guard such as `NOT_ELIGIBLE`, `AUTHORIZATION_NOT_GRANTED`, or `KILL_SWITCH_ACTIVE`;
- a stale or historical event that must not be replayed;
- a CLI/API projection or endpoint limitation;
- a mistaken identity, path, mode, or evidence binding;
- a successful recovery or bounded transaction.

Keep stage classifications separate. A qualification report marked `NOT_ELIGIBLE` does not describe a later controller classification, and a successful transport workflow does not prove that a promotion PR or downstream handoff occurred.

## Publication-specific invariants

- An idempotency key in a qualification report is not proof that an intent artifact, branch, or PR exists. Verify the exact artifact and live PR.
- A downloaded artifact is not trusted until its exact path, archive/member inventory, raw-byte digest, workflow-run binding, and committed Git blob are compared. Check the committed mode (`100644`) separately.
- Derive automation branch names from the actual controller output. Reject literal shell placeholders such as `$IDEMPOTENCY_KEY`.
- Read repository variables by exact name and assert their literal string values through independent CLI and REST paths. Include update timestamps when they explain a transition.
- If a privileged job is part of the attempt, prepare the relock before dispatch. Poll only that job until terminal; restore the kill switch and confirm it before inspecting logs, artifacts, or PR state, then revoke authorization and verify the complete control set.
- Treat a review `👀` reaction as acknowledgment only. It does not establish a substantive exact-head review or merge authorization.
- Do not convert a successful receipt or qualification into proof of a downstream dispatch. Verify the dispatch acceptance and matching consumer run independently.

## Extract lessons without overgeneralizing

State the condition under which each lesson applies and the concrete check it changes. Keep one-off command mistakes as incident facts. Generalize only an invariant supported by the evidence, such as exact-head binding, fail-closed relocking, or separation of stage classifications. Mark causes as hypotheses when the evidence does not establish them.

## Suggested output

Use only the sections useful to the request:

1. Goal and stop boundary.
2. Timeline of attempts and outcomes.
3. Verified cause and recovery, or unresolved hypothesis.
4. Reusable checks and their applicability.
5. Open items and next safe action.

End by stating whether the transaction is fail-closed, whether any PR remains open or unmerged, and whether a later action requires separate authorization. Do not present the retrospective as approval to continue.
