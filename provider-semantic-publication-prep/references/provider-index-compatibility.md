# Provider index compatibility recovery

This reference captures the high-value recovery pattern from a provider
documentation change that passed the provider's normal tests but failed the
integrated Site compatibility workflow.

## Symptom

A provider index contains valid Markdown prose, but the pinned Site navigation
generator reports an error such as “unsupported index.md content”. The failure
may appear only when the provider is checked out beside another provider in the
reusable Site workflow. A local MkDocs build is therefore insufficient evidence.

## Investigation

1. Bind the failure to the exact PR head, Site revision, provider lock revisions,
   workflow run, job, and failing test. Do not debug from the mutable branch tip.
2. Read the failed job log, not only the aggregate check. Establish whether the
   failure is parser grammar, checkout layout, import discovery, translation
   overlay, or an actual semantic defect.
3. Inspect the pinned parser and its tests. Determine the accepted constructs;
   in the observed case, index files accepted headings and one-line link entries
   with descriptions, but not free paragraphs.

## Repair

Move the explanation into a supported link description or heading, or place the
long explanation in a normal document and link to it. Preserve the meaning and
the provider-owned link target. Apply the same bounded repair to sibling indexes
that receive the same new prose. Update translated index overlays and canonical
blob hashes when their source changes.

Do not make the parser accept arbitrary prose just to accommodate one provider,
skip the locked-provider graph tests, or change the Site parser from the provider
authority. The provider owns its canonical meaning; the integrated parser owns
the supported index representation.

## Requalification

Run the provider focused tests and documentation build, then reproduce the
exact Site workflow with clean detached Site/provider checkouts and the pinned
dependency set. Verify the graph, locale overlay, translation, and any index
viewer tests. Record the earlier failure as historical and bind the closure to
the repaired exact head.
