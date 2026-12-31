---
name: stacked-pr-evidence-reconciliation
description: Reconcile exact-head CI, targeted review, thread, and ledger evidence for a dependent pull-request stack after a repair or base movement. Use when completion depends on proving that evidence exercises the claimed implementation path; do not use it as merge authorization or as a replacement for repository-specific merge policy.
---

# Stacked Pr Evidence Reconciliation

Use this skill between implementation and landing to turn a live stacked-PR state into a defensible acceptance snapshot. It complements repository CI-closure and maintainer-landing skills; it does not grant permission to merge, deploy, publish, or rewrite an authority history.

## Preserve the operating boundaries

- Identify the target worktree and authority first. Keep independent authority branches independent; do not solve a Site, provider, or policy problem by mixing histories.
- Refresh the provider state before reasoning and again before the final claim. A remembered SHA, local branch, old review prose, or old run is only a lead.
- Keep construction and qualification separate. Diagnose source, call graph, and reachability locally before moving a PR head. Batch one coherent repair and avoid CI as a debugger.
- Treat a base-only retarget after an ancestor merge differently from a head rewrite. Recheck applicability and overlap, but do not discard valid exact-head evidence merely because the target moved.

## Prove test effectiveness, not only a green result

For every finding about validation quality, write down the path that is supposed to support the claim:

`required workflow -> entry script -> helper/call site -> assertion -> implementation path`

Then make the regression depend on that path. A final DOM or status can be correct through an independent fallback and therefore be weak evidence. For delayed/cached behavior, a reliable pattern is:

1. Trigger the first transition while the delayed producer is controlled and let the hidden/native snapshot be created.
2. Compare the restored result with a direct fully localized/reference result.
3. Return to a page where the projection exists and repeat the transition so the already-cached snapshot must be consumed.
4. Assert the restored labels, links, and native state again (and after any shell rerender that matters).
5. Run a local negative control against the pre-fix implementation path; it must fail for the claimed reason. If it still passes, the regression is observing an independent path and is not sufficient.

Prefer a test-only repair when application behavior is already green and the finding is about evidence quality. Do not redesign the runtime merely to make a weak test pass.

## Reconcile exact-head evidence

For each member, record base, head, state, draft status, mergeability, and scope. Accept a member only when all required evidence is bound to the same current head (or a precisely justified target-only transition):

- required checks and aggregate qualification are terminal success; old failed, cancelled, skipped, pending, or unrelated contexts are explicitly stale/conditional rather than silently ignored;
- independent review is completed and applicable to that exact head and purpose, with no unresolved material finding; a request or pending result is insufficient. A completed request-less result is usable only under the repository's evidence-discovery contract;
- normal PR comments, inline review threads, resolution state, and reactions have been inspected. Preserve finding history; resolve a closed causal finding instead of deleting it;
- the tested workflow actually invokes the helper and relevant assertions;
- source pins, authority boundaries, and intended responsibility have not drifted.

Do not infer lower-member acceptance from tip-only or diagnostic review. A
completed independent cumulative acceptance result may cover multiple members
when it explicitly binds the required ordered membership, exact heads,
bases/integration base, scope, contract, inputs, completion and limitations.
After a head update, first discover applicable current-head coverage and request
only the missing evidence. The implementer cannot combine an old-head review
and a delta into approval. Choose bounded or related-stack scope from actual
impact and coverage; neither a fixed whole-stack limit nor an automatic fresh
review per member is appropriate.

## Use resilient provider queries

- Prefer the repository's connector or CLI, but if REST is rate-limited/forbidden, switch to GraphQL for the same live facts and record the fallback. Do not treat an API error as evidence that a PR or run is absent.
- Query review submissions, ordinary comments, inline threads, reactions, check rollups, and mergeability as separate facts. A successful aggregate does not close a finding, and a clean review does not prove current CI.
- For mutations, use the provider's strongest precondition. Distinguish a confirmed pre-execution validation rejection from partial execution, runtime errors or response loss. GraphQL may return both data and errors; reconcile the affected live state before retrying any operation whose execution is uncertain. Do not replay successful sibling mutations or infer that an error means nothing changed. Never compensate with an unbound merge or speculative branch push.

## Update the single ledger

Use the repository's existing canonical Work-ledger surfaces (for example PR
bodies, a designated comment, and original finding threads); do not impose a new
single-comment ledger when another model is already adopted. Record the current
head/evidence frontier and update it after landing if authorized: topology,
bases, heads, applicable CI/run SHAs, review results, finding references, stale
evidence, blockers, next action and stop boundary. Label superseded checkpoints
as historical rather than leaving old SHAs presented as current. Do not create
a second ledger or copy entire findings into it.

## Handoff and landing boundary

Before any merge, present the final live snapshot and keep merge authorization separate from readiness. If the user explicitly authorizes landing, hand the accepted snapshot to the repository's maintainer-landing procedure: merge bottom-up with an immutable expected-head precondition, refresh successors after each merge, and verify the resulting merge commit and target-branch ancestry. Otherwise leave PRs open/draft as requested and report what remains.
