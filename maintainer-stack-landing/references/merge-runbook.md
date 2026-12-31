# Merge runbook

Use this reference when recording live evidence for a stack. The provider's current
state and the repository's active merge contract are authoritative; this file is a
checklist, not a replacement for either.

## Accepted snapshot per member

Record these fields immediately before the merge:

| Fact | Required evidence |
| --- | --- |
| Identity | repository, authority target, PR number, base branch/SHA, head branch/SHA, target SHA |
| State | open, expected draft status, mergeable/no conflict, current effective diff |
| Order | authority-local predecessor and successor, with no cross-authority Git base |
| CI | required checks are terminal and applicable to this head/base/input; cancellation does not transfer scope |
| Review | applicable independent review, comments/inline findings/threads/reactions/failure signals checked, material issues dispositioned |
| Inputs | canonical source pin, shared gate pin, toolchain/lock/generated-input bindings are the expected values |
| Safety | no publication/adoption/deployment input changed and no unexpected target movement occurred |

Do not infer any row from the PR title, an old screenshot, or a prior conversation.
Separate exact-head review evidence from exact-merge-result evidence, and do not
promote either to tree-wide evidence without the repository contract allowing it.

## Retarget after a predecessor lands

1. Refresh the successor and inspect its current base and head.
2. Accept an automatic base retarget only after verifying the head is unchanged.
3. If necessary, retarget the base to the canonical authority branch with the provider's ordinary base-edit operation; do not merge the target into the head branch.
4. Recompute the effective delta and identify bindings changed by the new base. Reuse unaffected checks/reviews; reacquire only invalidated evidence.
5. Stop if the head changed, a conflict appeared, the responsibility changed, or a required contract cannot establish applicability.

A useful base-only proof combines: predecessor merge tree equals accepted
predecessor tree; successor effective diff is unchanged; computed merge tree
equals the accepted successor tree; and workflow, lock, provider, generated-input
and required-check conditions remain applicable. Inspect branch/ref-dependent
workflow conditions too: equal trees alone do not establish their equivalence.
Record the applicability decision on the existing PR rather than issuing a
fresh review or rewriting the head merely because the base SHA changed.

Compare against the freshly resolved remote authority SHA, not a potentially
stale local authority or remote-tracking ref. A stale base can make unrelated
historical workflow/runtime changes appear to belong to this stack.

## Immutable source after landing

When consumers pin a reviewed source commit, first check the repository's source
policy. If it permits that immutable commit, a merge commit can preserve it as an
ancestor of the live authority. Verify ancestry and the exact repository, commit,
path and blob closure; do not repin solely because the live merge SHA is newer.
Self-adoption may intentionally pin a lower source member to avoid a circular
self-SHA. Compare resolved closure rather than demanding that every manifest
contains the same revision. Different required content still needs a real pin
update and requalification.

## Multiple workflow runs at one head

Group runs by workflow identity and inspect `run_number` and `run_attempt` within
that workflow. API array order or tied `created_at` timestamps are not reliable
supersession evidence. Preserve the accepted run's exact input/coverage binding;
a newer queued or cancelled run does not automatically invalidate or replace a
completed applicable result. A newer applicable failure must be investigated,
not silently hidden by choosing an older green run.

## Post-merge record

For every member, record the accepted head, final base, merge method, merge SHA,
parent count/history, authority-tip ancestry, final tree/input observation, and
post-merge workflow identifiers/status. Confirm the PR is actually merged and the
accepted head is an ancestor of the merge result. A merge API transport success is
not enough.

## Final qualification

Treat each final authority tip as a separate state. Confirm its required workflow
and qualification results, including the verification scope of any intentionally
cancelled intermediate run. A successful tip does not prove every lower prefix was
valid; keep each member's own acceptance evidence. Report pending or failed
qualification as incomplete.

## Handoff fields

The final report should include:

`PR | authority | accepted head | final base | merge SHA | merge method | head rewritten? | evidence reused/reacquired`

Also include final authority heads, canonical source and shared-gate identities,
review/finding status, target/base bindings that must be rechecked after earlier
landing, explicit non-actions, and JST start/end/duration.
