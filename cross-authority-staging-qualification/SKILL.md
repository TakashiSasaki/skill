---
name: cross-authority-staging-qualification
description: Qualify a provider pull request against an independent Site or integration authority when new provider publication identities require explicit build-only staging before provider-dependent tests. Use for exact-revision cross-authority CI repairs; not active publication promotion or ordinary single-repository documentation edits.
---

# Cross-authority staging qualification

Use this skill when a provider candidate adds a published document, asset, or translation link that an independent integration authority does not yet know about, and the intended proof must exercise an explicitly staged future mapping. It complements provider-publication, stacked-PR, and merge-gate skills; it does not grant permission to merge, publish, deploy, or promote.

## Preserve the qualification sequence

The normal boundary is:

`Site build-only staging at exact T → provider compatibility at exact T → provider landing → later Site active promotion`

Keep the authority histories independent. Site owns projection details (destination, reader title, insertion point, Site chrome labels, and staging mechanics). The provider owns semantic meaning, canonical source identity, provider catalog, translations, and release semantics. Policy remains read-only unless a genuinely Policy-owned defect is found. Never merge, cherry-pick, or rebase one authority into another to make a compatibility build convenient.

Do not turn a staged mapping into active publication, alter deployment behavior, duplicate provider prose in Site, or remove a provider link merely to restore green CI.

## Establish a live, exact snapshot

Before editing, refresh the authoritative remote state and record:

- current Site, provider, and relevant Policy heads;
- every in-scope PR's number, base branch/SHA, head branch/SHA, dependency order, and draft/state;
- the reusable workflow and materializer revisions actually used by the failing check;
- active publication manifests/locks and build-only staging definitions;
- failing run/job IDs and the exact checked-out revisions, inputs, and logs.

Prompt or ledger SHAs are leads, not acceptance evidence. Re-fetch before the final claim. Classify old runs as historical when their Site/provider inputs or head differ.

Reproduce the failure with the same exact inputs before changing code. A cluster of translation errors often has one cause: a provider translation points at a new canonical destination while the Site publication mapping is still the old active set. Do not treat repeated symptoms as independent defects until the call path proves that they differ.

## Check execution order before rebinding a workflow

Passing staging IDs to a reusable workflow is insufficient if provider-dependent Site tests run before staging is materialized. Inspect the live job order and the tests' manifest source:

1. resolve and check out exact providers;
2. copy the pristine Site source to a disposable qualification root;
3. atomically materialize the explicitly selected mappings into that copy;
4. expose that root through an explicit, fail-closed context such as `SITE_PUBLICATION_ROOT`;
5. run provider-dependent integration tests against the staged manifest and locale overlay;
6. prepare/assemble/translate using the same staged root;
7. validate the combined result with ordinary Site validators.

Keep repository-contract tests that intentionally inspect pristine fixtures on the pristine root. A missing, empty, or invalid qualification-root variable must fail closed; it must not silently fall back to active Site files. Downstream translation publication must consume the same staged locale labels, not a second default Site checkout.

Add a regression that would fail when a synthetic future canonical document is referenced by a provider translation but the staging step is moved after integration tests. Assert both the order and the causal resolution of the staged destination; do not weaken link resolution or hard-code a single document name.

## Make multi-document staging explicit and atomic

Use an explicit ordered selection (for example, a comma-separated `publication_staging_ids` input). Preserve legacy single-ID behavior when required, but never implicitly stage every entry in the catalog.

Preflight the complete selection in memory before writing either production-like file. Fail closed for:

- unknown or empty IDs;
- duplicate selected IDs;
- duplicate document/publication keys;
- duplicate destinations or conflicting insertion anchors/order;
- duplicate or conflicting localized label IDs/titles;
- mappings already active in the committed manifest;
- missing anchors or invalid source identities.

Validate the combined manifest and locale overlays before committing. At the two-file commit boundary, snapshot the originals, detect concurrent changes, and if a later replacement fails restore only the first replacement owned by this operation. Do not overwrite a concurrently changed file while rolling back. Clean up only operation-owned temporary files. The target checkout is disposable, but the materializer contract itself must remain coherent and fail closed.

For the concrete negative/transition matrix, read [references/atomic-staging-checklist.md](references/atomic-staging-checklist.md) when implementing or reviewing the materializer.

## Keep stacked PRs dependency-safe

Use separate PRs when responsibilities differ:

- a Site prerequisite for atomic build-only staging and test visibility;
- a provider/workflow change that binds compatibility to the exact Site prerequisite and complete staging selection.

Base successor PRs on the predecessor branch only within the same authority. Cross-authority integration is an exact-ref input, not a shared Git history.

Distinguish a construction head from a qualification head and a landed publication identity. Before the Site prerequisite lands, a provider workflow may be tested against its exact construction SHA as provisional evidence, but do not claim landing-ready qualification. After Site lands at `T`, update the provider binding to landed `T` and reacquire only the invalidated exact-head evidence. Do not use a mutable branch name where the protocol requires `T`.

Avoid empty PRs and avoid repeated head churn while investigating. Batch compatible repairs, then freeze the candidate only when revision-bound CI/review/provenance is required.

## Validate the causal path

Run focused tests first, then the relevant broad suites. At minimum, cover:

- materializer selection, conflict, rollback, and unchanged-on-failure tests;
- provider-dependent translation/publication integration tests;
- manifest, locale, and publication-contract validation;
- full Site assembly/publication checks required by current policy;
- provider catalog, translation, release, and core tests;
- `git diff --check`.

For every remote result, bind the evidence to the exact Site/provider/Policy refs, staging IDs, PR head, workflow run, and job. A green local test, a green aggregate on an old head, or a successful build that did not observe the staged root is not qualification evidence. Verify that the former failure passes because the staged canonical destination resolves, not because the link was removed or validation skipped.

## Review and mutation discipline

One cumulative review may cover a stack only when its result explicitly binds the integration base SHA and tree, ordered members, every covered member head, stack tip, cumulative scope, review contract, reviewer independence, completion state, and limitations. A tip-only review, approval, or absence of findings does not establish lower-member acceptance. Reuse an unchanged exact-head member review; do not request a duplicate whole-stack diagnostic merely for conservatism. If a member head changes, reacquire evidence for that exact member and for any downstream workflow whose inputs changed.

Maintain one canonical Work ledger on the stack tip. Include objective/non-goals, authority heads, ordered topology, exact staging IDs and refs, failure/run IDs, local and remote validation, reviews/findings/threads, stale evidence, blockers, and next safe action. Do not create a tracked runtime transcript.

Prefer the repository connector for GitHub state. If a task explicitly authorizes an approved CLI fallback such as `gh`, treat a connector/API error as unconfirmed mutation: use the narrow equivalent REST/GraphQL operation, read the object back, and verify the exact head/comment/body/thread identity. Do not infer that a failed mutation occurred, and do not switch to an unrelated mutation path.

If the task's stop boundary is “request the final review and stop,” post that one review request after the candidate is stable, then stop without polling, merging, or beginning promotion. Report exact heads, CI state, review state, unresolved staging/landing blockers, and the next safe action.
