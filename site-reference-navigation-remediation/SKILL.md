---
name: site-reference-navigation-remediation
description: Repair and qualify generated Site reference sections when Markdown heading semantics, TOC links, fragment targets, localized projections, and client-side navigation must remain consistent.
---

# Site Reference Navigation Remediation

Use this skill when a generated static Site has a reference-consumer or similar section whose
heading, table of contents, fragment URL, translated projection, or browser navigation is
incorrect. It is especially useful when a renderer uses client-side/instant navigation and the
source generator, finalizer, and deployed HTML can disagree. It complements stacked-PR evidence
and immutable-site release skills; it does not authorize merging, deployment, or publication.

## Semantic invariants

- The generator is the source of truth for the projection. Emit a real Markdown heading, not a
  raw `<h2>` and not a commented-out Markdown example. Regenerate checked-in documents from the
  generator rather than hand-editing generated output.
- The canonical fragment must identify the rendered section heading itself. Never repair a missing
  heading target by placing a synthetic `span` near `<main>` or by stripping an existing heading
  ID. A heading target that is missing, duplicated, or ambiguous must fail closed.
- A renderer may produce a locale-specific slug (for example, an English suffix on a Japanese
  heading). If the Site contract requires one canonical fragment, normalize the ID on the actual
  rendered heading and update same-page links; do not create a second anchor elsewhere.
- Keep generator semantics, Site finalization, and browser acceptance in their owning layers.
  Policy or Site code must not reimplement an upstream semantic authority merely to make a page
  pass.

## Qualification path

Trace and test the complete path, in order:

`generator -> checked-in projection -> translation manifest -> Site build/finalizer -> artifact HTML -> browser`

1. Refresh live PR/base/head state before diagnosing. Bind every result to the exact candidate
   head; remembered SHAs, old review comments, minimal builds, and earlier failed runs are only
   leads.
2. Test generator output for each locale. Require the real Markdown heading, reject raw heading
   HTML and fake commented headings, compare generated output with checked-in documents, and
   verify that the manifest's canonical source blob is the current English blob.
3. Build the actual Site artifact with the repository's pinned toolchain. Inspect the artifact for
   each locale, not just a source file or a minimal renderer experiment. Require exactly one
   canonical heading target and a TOC link to the same fragment. Discover the current renderer's
   permalink shape from the artifact; do not assume an `a.headerlink` element exists.
4. Exercise real browser navigation from the landing-page reference link. A `domcontentloaded`
   event can precede an instant-navigation content swap, so wait for the target heading to be
   attached before asserting it. Assert all of: final path/query/hash, exactly one target, target
   tag and ID, TOC membership, and viewport position. Resolve link URLs as URLs rather than
   comparing only a literal relative `href`; client-side navigation may make it absolute.
5. Add fail-closed tests for missing headings and duplicate IDs. Include English and Japanese (or
   every supported locale) so a localized slug cannot silently evade the contract.

The browser test must prove the claimed implementation path. A direct visit to a fragment or a
simple `count() == 1` assertion is insufficient: it can pass when a page-top synthetic anchor is
present or when the TOC and heading are unrelated.

## Stacked-PR and review handling

For a two-layer repair, keep responsibilities separate:

- P1: generator, generated projections, translation provenance, and deterministic tests.
- P2: final rendered heading normalization, fragment validation, and browser acceptance.

Base P2 on the exact P1 head and preserve independent authority histories. Do not wait for P1 CI
or review before doing work that can safely proceed on the P2 branch, but requalify the final P2
head after both changes are present. After each mutation record base/head SHAs, workflow runs/jobs,
artifact identity, tested locales/viewports, and stale evidence.

For an existing review finding, reply with current-head evidence first (exact remediation head,
specific behavior, regression result, and applicable CI), then resolve the original thread only
after the live code and evidence are verified. Preserve the finding history. If the requested
workflow ends with one final Codex review on the stack tip, post that request once and stop at the
specified handoff boundary; do not wait for its result or infer merge approval.

## Reliable GitHub mutation mechanics

Multiline review text containing Markdown backticks must not be interpolated directly into a shell
command: the shell treats backticks as command substitution. Transport the body through a controlled
base64 value (or an equivalent safe mechanism) and pass it to `gh api` as `--raw-field body="$body"`.
For review-comment replies, send `in_reply_to` as a numeric field (`--field in_reply_to=123`), not a
raw string; verify the returned comment ID, parent ID, and commit before resolving a thread. If an
API/GraphQL request has a schema or input error, assume no mutation occurred, inspect the error,
correct only the request, and retry the intended operation. Distinguish that from a genuine
connector/network failure, which is a stop condition under the repository's task instructions.

## Compact evidence record

Keep one durable checkpoint on the stack tip containing the objective, authority and stack heads,
completed mutations, exact CI/artifact/browser evidence, manifest/source pin, stale evidence,
finding/thread references, blockers, next safe action, and the stop boundary. Report separately:

- local focused results and exact-head remote results;
- generated HTML observations for every locale;
- current versus historical failures;
- review-thread disposition and pending independent review;
- whether PRs remain open/unmerged.
