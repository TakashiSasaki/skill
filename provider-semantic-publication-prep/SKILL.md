---
name: provider-semantic-publication-prep
description: Prepare provider-owned documentation semantics and future publication candidates from a frozen cross-authority architecture, while preserving consumer/provider boundaries, staged-publication prerequisites, translation provenance, and dependent PR evidence. Use before provider catalog cutover; do not use for final Site UX or merge/landing.
---

# Provider semantic publication preparation

Use this skill when a provider authority (for example, Policy or Composition)
must make its canonical documentation and publication decisions ready for a
later integrated Site change. The output is stable provider meaning, source
identity, tests, and a reconstructable handoff. It is not a Site navigation
implementation, a publication cutover, or merge authorization.

This skill complements `stacked-pr-ci-closure` and
`stacked-pr-evidence-reconciliation`. Use those skills for their respective
exact-head CI and evidence procedures; do not duplicate their acceptance rules
here.

## Establish the authority snapshot

1. Identify the target provider worktree before reading or mutating files. Read
   its local instructions and inspect the current live provider, Site, and any
   other authority heads through the repository's authoritative remote surface.
   Record the exact starting revisions. A local checkout, an old prompt SHA, or
   an earlier ledger is only a lead.
2. Resolve the normative cross-authority architecture from the accepted immutable
   revision. If it was produced by stacked Site PRs, verify the PR merge state
   and use the actual landed commit; do not substitute the mutable Site tip or
   reconstruct the design from paths. Read the complete architecture directory,
   especially the audience model, target IA, migration matrix, schema, future
   candidate declaration, and roadmap.
3. Compare the live provider with the matrix's audited provider revision. Record
   post-audit changes and decide whether they affect a row. Preserve the
   historical inventory as evidence; do not silently rewrite it to match live
   state. If the architecture and live authority disagree materially, stop
   treating the matrix as executable instructions and resolve the owning
   authority boundary first.
4. Work from an isolated branch/worktree created at the observed live provider
   head. Keep Site, Composition, and provider histories independent. Never
   merge, rebase, or cherry-pick another authority merely to transfer semantic
   information.

## Keep semantic ownership explicit

Use the repository in which the reader intends to act as the audience test:

- Applying or configuring the provider in another repository, including an
  advanced review or operational configuration, is consumer use.
- Changing the provider, shared corpus, compiler/toolchain, release system,
  publication rules, provider docs, or provider architecture is maintenance.

Clarify existing canonical documents and add cross-links before considering a
new document. Do not duplicate shared rule semantics in explanatory prose,
turn generated projections into authorities, or put Site labels, colors,
portal paths, breadcrumbs, audience fields, or search metadata in a provider
catalog or publication protocol.

For mixed documents, state which parts belong to the provider and which parts
belong to a consumer repository. A provider's own self-hosting does not make
its repository-specific maintenance rules consumer-facing shared policy.

## Prepare future candidates without bypassing staging

For every declared provider future candidate:

1. Inspect its exact matrix row and source path. Confirm whether the source
   already exists, what stable identity it should have, and whether the
   disposition is clarification, later publication of an existing source,
   author-and-publish, or evidence-backed no change.
2. Preserve existing ADR authority and supersession history. Link related ADRs
   and indexes; do not create a replacement ADR merely to make a candidate
   discoverable.
3. If adding the source to the active provider catalog would make the current
   Site catalog/manifest incomplete, leave active catalog membership unchanged.
   Record the stable provider ID, source, semantic role, tests, and later
   publication decision in a canonical provider guide. The required sequence is
   provider semantic source → Site-owned build-only staging → provider catalog
   candidate qualified against that exact staged Site → provider landing → later
   Site active promotion.
4. Treat repository-source links and local MkDocs navigation as source
   discoverability, not integrated reader publication. At later cutover, replace
   temporary source links with canonical relative publication links only after
   the staged catalog and manifest cover the same identity set.

Read [staged-publication-and-handoff.md](references/staged-publication-and-handoff.md)
when deciding candidate IDs, catalog timing, or handoff evidence.

## Repair strict provider-index compatibility from the real failure

Provider documentation indexes may be parsed by a pinned Site/provider graph
with a narrower grammar than ordinary Markdown or MkDocs. When compatibility
CI fails:

- inspect the exact failed job and its actual provider checkout layout;
- reproduce the pinned workflow with the exact Site revision, provider revisions,
  sibling checkout paths, and locked dependencies;
- identify the parser's accepted index forms before editing;
- express the needed explanation using supported headings and single-line link
  entries/descriptions, or move it to a normal document; and
- re-run the exact graph/locales/overlay tests and the provider's own docs checks.

Do not weaken the parser, skip the provider graph test, or assume a clean MkDocs
build proves Site compatibility. A failure on an old construction head remains
historical after repair; bind the final claim to the repaired exact head.

The reusable failure pattern is documented in
[provider-index-compatibility.md](references/provider-index-compatibility.md).

## Preserve translation and derived-output provenance

English canonical sources remain authoritative. When canonical prose changes,
update each affected translation deliberately and refresh its recorded Git blob
identity; do not hand-edit a stale provenance value or treat a translation as a
second semantic source. Run translation validation, documentation navigation
checks, publication protocol validation, and any generated-output check required
by the provider. If generated files are touched, regenerate them from their
declared source rather than editing output directly.

## Use a small, dependency-safe PR stack

Prefer separate members when the semantic boundaries are independently
reviewable:

- an earlier member clarifies existing consumer/provider roles, authoring and
  runtime/help boundaries;
- a later member prepares maintainer sources, stable candidate IDs, ADR/index
  discoverability, tests, and staging notes.

Base each later branch on the exact preceding provider head. Validate each
member locally and against the provider's current workflows before publishing.
Do not wait for lower-member review when later work is dependency-safe, but do
not deliberately build on a known semantic defect.

Maintain one canonical Work ledger on the stack tip. It should contain the
objective and non-goals, normative architecture revision, live starting heads,
exact PR bases/heads, row-by-row dispositions, candidate IDs and source paths,
staging prerequisite, exact local/remote validation and SHA bindings, review
state, blockers, next safe action, stop boundary, and remaining human action.

Before a final diagnostic whole-stack review, refresh live PR identities and
check applicability of all exact-head CI. Request the one review only after the
stack is stable enough for handoff. Do not wait for its result, infer merge
authorization from it, or request a second equivalent review.

## Provider API fallback

If a GitHub mutation helper fails because its GraphQL query touches a deprecated
field or unsupported schema, treat the attempted mutation as unconfirmed. Use
the equivalent REST endpoint for the same narrowly scoped update, then read it
back and verify the exact PR/head/body/comment identity. Do not compensate with
an unrelated mutation or a speculative retry. Record the fallback and any
retrieval limitation in the Work ledger.
