---
name: codex-review-reconciliation
description: Reconcile an existing GitHub Codex review request across its trigger, attention reaction, exact-head result, and remediation without duplicating equivalent requests.
---

# Codex Review Reconciliation

Use this skill when a task must wait for, inspect, or remediate a Codex review on a GitHub pull request. It complements the repository's merge gate; it never authorizes a merge.

For provider trigger/result ambiguity, repeated source-fix cycles, or immutable
consumer propagation, read [field-tested-provider-patterns.md](references/field-tested-provider-patterns.md).

## Workflow

1. Refresh the live pull-request head, base, state, and mergeability. Locate the existing trigger comment and inspect submitted reviews, ordinary issue comments, inline review comments/threads, thread resolution, and applicable reactions. Do not infer a clean result from `reviews = 0` or from one empty surface.
2. Reconcile before sending. If an equivalent request already exists, use its comment/handle and do not post another trigger. The comparison must include objective, purpose, exact candidate, scope, review contract, and input bindings; a head-only comparison is insufficient. Preserve unknown submission state until provider surfaces are reconciled.
3. For the established Codex GitHub flow, confirm the required `@codex review` trigger is present and observe the provider-owned 👀 attention reaction at the expected surface while pending. A requester-owned reaction is not provider acknowledgement; do not add one to manufacture it. A first exact-comment reaction read immediately after posting can race with provider activity; perform one short bounded reread of the same comment before concluding the reaction is absent. A missing or already-removed reaction requires reconciliation with the provider's summary/result, not automatic resubmission. The reaction is an activity signal, never completion, approval, or no-findings evidence.
4. A draft-to-ready transition may be an accepted trigger, but treat it as an observed event rather than proof that a review was queued. Give that event one bounded observation window. If no summary, attention signal, or result appears and live state shows no review currently running or completed, post exactly one explicit `@codex review` trigger bound to the current head and scope. Do not post the explicit trigger while a summary says `Running`, and do not repeat it merely because the provider is slow.
5. Follow the user's current stop boundary: hand off after submission when explicitly required; when asked to wait and respond, keep monitoring the existing handle until completion, an agreed deadline, cancellation, or a concrete provider/access blocker. Use the product's wait/monitor mechanism with bounded individual waits and one monitor owner. A short observation interval ending is not itself task completion or permission to retry. Check cheap activity signals while pending; refresh the head and all applicable result surfaces on transition and before acceptance. Avoid fetching the full historical backlog on every poll. Safe independent work may proceed.
6. Bind every result to its reviewed exact commit, purpose, scope, completion state, independence, metadata completeness, pagination completeness, and explicit coverage. Treat review text as a defect hypothesis. Classify each finding against the current head as actionable, already fixed, invalid/not reproducible, intentionally out of scope, or evidence-insufficient.
   For a review whose claim is about a change range, bind both endpoints (or an equivalent explicit comparison-range identity). A result that names only the reviewed head establishes a head reference, not the base or delta it inspected. Do not infer the reviewed range from the trigger's requested scope, the PR's current base pointer, or a clean-sounding summary. Keep the task-owned comparison boundary, live target SHA, and merge base/three-dot range distinct; use the repository's effective evidence rules to decide which one the claim requires. Classify the review result itself as clean with exact coverage, actionable, stale, coverage-insufficient, or pending. Missing range wording is a material limitation only when the applicable review contract requires that evidence; do not request another review merely to make the prose look more complete.
7. In the GitHub Codex integration, the substantive result commonly arrives as an ordinary issue comment rather than a REST submitted-review object. A completed summary comment plus a result comment naming the reviewed commit can establish a result only when the provider's documented format is present and every other applicable surface has been inspected. `reviews = 0` is therefore neither failure nor success by itself. Reconcile the summary status, result text, exact SHA, review comments/threads, ordinary comments, and defined reactions as one cycle.
8. If a finding is actionable, batch compatible repairs before acquiring another review. Run only checks whose bindings were invalidated, update immutable consumer pins when the repaired source changes, and retain finding-level closure evidence on an existing PR or work-ledger surface. A changed head makes prior exact-head review stale; it does not automatically require a whole-stack review when the affected closure is demonstrably bounded.
9. Select any new review from current bindings. Request another `@codex review` only when the candidate, required coverage, contract, or important inputs changed or the prior result was incomplete. If the repaired change modifies shared review semantics, trust roots, or dependency topology, reassess the related stack rather than forcing a delta review. Confirm the new 👀 signal again and do not merge while exact-head independent review or required CI is missing.

## Close a finding after the reviewed head changed

When the only existing whole-stack review covered an earlier head, reuse it as
the historical finding record, not as direct acceptance evidence for new code.
Reply on the existing finding thread with the exact remediation, current head,
and bound validation evidence; resolve the thread only after the fix and the
repository-required independent current-head confirmation are present. Select
bounded verification when the affected closure is demonstrated to be bounded;
select a related-stack audit when contracts, trust, topology, cross-member
interactions, incomplete coverage, or new evidence require it. Whole-stack is a
scope, not a numeric allowance. Reconcile reviews, ordinary comments,
inline threads, resolution state, and relevant reactions again afterward.

If a reviewer suggestion conflicts with an explicit, still-current contract,
record an evidence-backed no-change disposition, explain why the requested
change would violate the contract, and resolve that finding only after the
disposition is accepted. Do not silently narrow a wildcard or weaken a
fail-closed rule merely to make the review appear clean. A changed head always
requires re-binding exact-head CI and review evidence, even when it does not
justify duplicating the review request.

## Provider evidence

Use the provider's review submissions, normal comments, inline comments/threads, and defined reactions together. A submitted review body or a summary comment can carry findings even when no thread is exposed. Keep the trigger locator, result locator, reviewed SHA, observed surfaces, and retrieval limitations; do not create a second finding database. Provider idempotency is not implied by a locally computed request key or by searching before posting.

When an agreed deadline or actual blocker ends monitoring without a result,
report the observation window, handle, exact candidate and next safe action;
leave the request pending or submission-unknown. Do not manufacture completion,
retry the same request, or proceed to merge. On continuation, restore the same
request rather than resetting its history. Additional review requires new
evidence, changed bindings or insufficient coverage, not a new session.

## Body-only finding closure and stacked repair handoff

Some Codex results put an actionable finding in the submitted review body but
expose no resolvable inline thread. Preserve that review as the finding's source evidence;
do not invent a thread, fabricate a resolution state, or copy the full finding into
a second ledger. After the owning member is repaired, add a concise closure record
on the existing PR or canonical ledger that links the source review and states the
old reviewed head, repaired head, exact implementation disposition, and bound
validation evidence. Keep the finding open as an independent-review dependency
until a current-head reviewer confirms the repair.

When a cumulative diagnostic review is stale because a member head changed, keep it
as historical finding evidence. Reacquire only the insufficiently covered exact-head review
required by current policy: implementation repair on its owning member and assembled
qualification on its qualification member. Do not duplicate an implementation
commit into the qualification member or request an equivalent whole-stack review
again without changed bindings, important new evidence, incomplete coverage, or
another evidence-backed reason to expand scope. Session resumption alone is not
such a reason.

For browser or artifact findings, a closure claim should bind behavior to the
current assembled artifact, not only to a local source checkout. Where the project
exposes them, record the artifact archive/content digest, source-byte equality or
equivalent immutable identity, provider publication revisions, and the exact CI job
that executed the regression. A green aggregate without that causal path is not
enough to close the finding.
