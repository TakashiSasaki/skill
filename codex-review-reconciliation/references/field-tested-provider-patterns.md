# Field-tested provider patterns

Use this reference when a Codex review trigger or result is difficult to classify. It records reusable provider-observation patterns, not new review authority.

## Trigger fallback

1. Refresh the PR head, draft state, and all existing comments/reactions.
2. Marking a draft ready can trigger review, but the event alone does not prove that a review was queued.
3. Observe once for a bounded interval. If the provider shows no running summary, 👀 signal, or completed result, and no equivalent trigger is already pending, post one explicit `@codex review` comment containing the exact head and scope.
4. Once the provider reports `Running`, stop sending triggers. A slow provider is an external wait, not evidence that the request failed.

## Result reconstruction

Codex may publish a generated summary and a separate ordinary PR comment. The REST review list can remain empty. Treat the result as usable only after all of these are consistent:

- summary is completed rather than running;
- result comment identifies the reviewed commit and review purpose;
- current head equals that reviewed commit;
- submitted reviews, ordinary comments, inline comments, thread resolution, and applicable reactions were inspected;
- no actionable finding exists on another surface.

An 👀 reaction means processing. A 👍 reaction corroborates a completed no-finding result only when the provider contract gives it that meaning; neither reaction replaces exact-head and cross-surface checks.

Reconcile the latest applicable provider cycle before reusing an older clean
result. A later failed, partial, stale, or ambiguous cycle is not absent history.
Identify its disposition and actual result locator; a request hash is not a
provider result. Do not infer chronology from API array order or a mutable
summary alone. Keep diagnostic purpose distinct from merge acceptance even when
the diagnostic runs on the same exact head.

Cycle reconciliation must use the same applicability relation as evidence reuse.
If a broader review could satisfy the current narrower scope, a later broader
request with the same candidate/purpose/contract/input binding must participate
in cycle selection even though its scope-dependent request key differs. An
unresolved broader cycle cannot be hidden by reusing an older narrow result.
Conversely, a valid narrower or disjoint request does not automatically supersede
broader coverage. Unknown scope or ambiguous cycle identity requires live
reconciliation, not an inferred empty history.

GitHub inline comments can remain attached to updated code: do not infer the
original reviewed revision solely from their current `commit_id`. Reconcile
`original_commit_id`, the owning submitted review, timestamps and the request
cycle. Replying as the implementer may create empty `COMMENTED` review objects;
these are not independent acceptance. Historical findings still require
disposition even when no new-head inline findings exist.

Check the reaction actor: the requester's own 👀 is not provider acknowledgement.
Do not add a self-reaction to manufacture an activity signal. A generic submitted
review body such as “suggestions below” or an otherwise clean summary may accompany
actionable inline comments. Inspect those comments before writing a closure claim.
If a prior agent falsely claimed clean cumulative coverage, correct that claim on
the original surface and reopen prematurely closed findings where confirmation is
still required; an outdated line or resolved flag is not remediation evidence.

## Tip and stacked-scope boundary

`Didn't find any major issues` is a result for the exact commit named by the
provider, not automatically a cumulative acceptance result for a stacked PR.
When the result names only the tip and does not explicitly bind ordered
membership, every covered member head, base/integration base, purpose, scope,
and coverage, keep it as diagnostic evidence and acquire individual exact-head
coverage for uncovered members when the merge contract requires it. A clean
summary can coexist with actionable inline findings, so inspect all surfaces
before classifying it as no-findings.

If the provider repeatedly returns only tip-bound output, do not keep requesting
cumulative clarification to preserve an optimization. Retain useful findings and
explicit coverage, then acquire only uncovered member acceptance using the
repository-supported path. Report the actual request count without claiming that
the unsuccessful cumulative experiment saved review cost.

When a finding is confirmed, fix compatible root causes in one stabilized
candidate where safe. If a lower member owns the implementation, repair that
member first and propagate the same-authority stack with ordinary merge commits;
do not copy the fix into an independent authority history. Rebind only the
reviews, CI, and source consumers whose exact inputs changed.

For a misassociated request/evidence hash, audit the complete identity material
before patching one field: objective, purpose, candidate, contract, inputs and
scope, in both active-request and completed-result paths. Recompute against the
recorded material, not merely its supplied digest. Include missing, contradictory
and malformed metadata, and preserve meaningful topology order while normalizing
only truly set-like fields. This bounded sibling audit prevents successive reviews
from rediscovering the same omitted-binding defect one field at a time.

## Immutable source propagation

Treat each of these as a separate binding unless the repository explicitly
declares otherwise:

- the maintenance Skill/rule/planner source revision and each declared blob;
- the shared merge-gate revision and blob;
- the Policy generation/toolchain revision;
- each consumer's generated context, source manifest, lock, and adoption record.

After a source-closure change, make the frozen source commit remotely
resolvable before changing consumer pins. Update the consumer's source manifest
and handwritten source claims, regenerate generated projections through the
normal generator, then refresh any finalized inventory hashes. Do not advance a
toolchain or shared-gate pin just because the maintenance source changed, and
do not leave a generated hash or source-closure blob at the previous snapshot.

If repeated canonical-source findings invalidate many otherwise-clean consumer
reviews, qualify and independently review the owning source before reacquiring
consumer acceptance. Independent implementation may still proceed; defer only
revision-bound pin propagation/qualification likely to be invalidated. Do not make
serial review a universal gate, and report the tradeoff in elapsed time and actual
avoided requests rather than assuming parallel or cumulative acquisition is cheaper.

Keep each landable prefix safe: place generalized reusable fixes in the lowest
member that owns them, then synchronize upper members normally. A tip-only repair
does not make a defective lower prefix safe to merge. Respect deliberate source,
integration and self-adoption layers; not every staged wiring change belongs in
the lowest member. Keep a supported no-change disposition when a suggestion
conflicts with that explicit decomposition.

Before regeneration, distinguish a Policy repository's own canonical generation
entrypoint from an external consumer's pinned toolchain. A helper environment
importing another checkout can silently render an older policy. Verify the
selected module/source and inspect generated diff size and deletions before
qualification or commit; stop and restore truthful generation rather than
committing broad unintended drift.

For a finalized adoption inventory, verify every declared source against current
file bytes, not just generated AGENTS or the toolchain revision; preserve each
entry's generated/non-generated role. Use a canonical refresh operation if one
exists. A finalize operation that only changes prepared-state status is not a
source-hash refresh. Keep localized reader documentation consistent when it names
maintenance and generation identities separately.

## Evidence-preserving closeout

Keep the old review as historical finding evidence after a remediation changes
the head; it is not approval of the successor. Record the old and new exact
heads, the finding disposition, and bound validation on the existing PR or
canonical work-ledger surface. Resolve an inline thread only after the repair
and validation are present. Then select the smallest new exact-head review
whose purpose, scope, contract, and inputs are insufficiently covered; a shared
contract, trust-root, or dependency-topology change justifies related-stack
scope, while a bounded consumer pin or local projection can remain bounded.

## Closeout handoff

After a clean exact-head result, refresh head, base, mergeability, current target ref, and required checks immediately before merge. Use the strongest expected-head precondition available, such as `--match-head-commit`, and verify the merge commit and target ancestry afterward. If the head moves, the clean result is stale and the review/CI gates must be reassessed.
