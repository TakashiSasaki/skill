---
name: markdown-publication-guard
description: Harden static-site publication-link guards by checking the actual configured Markdown rendering path and browser URL semantics. Use when a publication catalog, docs build, or review finding could let an unpublished relative Markdown target escape validation; do not use for ordinary Markdown authoring.
---

# Markdown Publication Guard

Use this skill when a repository claims that published Markdown pages link only to published documents, especially after a static-site build or review exposes a false-negative guard. The guard is evidence for the required validation path; it is not a new publication authority and it does not authorize a merge.

## Use the effective rendering path

Start from the authoritative site workflow and renderer configuration. Prefer the same Markdown/MkDocs rendering entry point used by the strict build. If a small unit guard must render source directly, load the configured extension set and options from the repository's site configuration rather than maintaining a partial list. In particular, an indented reference link inside an admonition can be a real anchor even though a renderer using only `fenced_code` treats it as code.

Inspect rendered HTML anchors with an HTML parser. Do not use a source regex as the semantic extractor: it misses titles, angle destinations, reference/collapsed/shortcut references, multiline definitions, and extension-provided blocks. Keep the guard focused on effective `<a href>` values; unused definitions, inline code, and fenced code must not count as links.

Before relying on a green result, prove reachability from the required workflow through its canonical checker to the guard and its assertions. A helper file that exists in the repository, or a green unrelated lane, is not evidence that the claimed check executed. Add a deliberate failing assertion or an equivalent negative control when the call path is otherwise uncertain.

## Resolve URL targets as the browser does

Classify each rendered `href` by URL components, not by testing the raw string's suffix.

1. Remove only the boundary ASCII C0 controls and space characters that browser URL parsing discards, then parse the URL. Do this before percent decoding so an encoded space remains path data.
2. Decode the path component for catalog comparison, while preserving encoded path characters that still change the target. Ignore query and fragment components for the document identity.
3. Skip external schemes, network-path references, root-relative URLs, and fragment-only URLs unless the repository's publication contract explicitly covers them.
4. For a relative Markdown path, resolve it against the source document directory with POSIX normalization and compare that path to the active publication catalog. A target must not be accepted merely because its raw `href` does not end in `.md`.

Do not broadly trim Unicode whitespace or encoded `%20`/NBSP. Those can be part of the effective path and need their own contract decision. Use the site's URL behavior (or a standards-compatible parser) as the reference and test the distinction explicitly.

## Regression matrix

At minimum, exercise the actual helper with:

- ordinary inline links, titles using both quote styles, angle-bracket destinations;
- full, collapsed, shortcut, and multiline reference links;
- links nested in every configured block extension that changes Markdown parsing, such as admonitions;
- inline code, fenced code, and unused reference definitions, which must be ignored;
- query strings, fragments, traversal, percent-encoded paths, external and protocol-relative URLs, `mailto:`, fragment-only, and root-relative URLs;
- each boundary ASCII control/space case that the URL parser removes, plus encoded spaces and non-breaking spaces that it retains.

Resolve source-relative paths from the location of each published source, not from the repository root. Include a case that fails with the pre-fix implementation for the reported reason and passes with the repair. Run the full required workflow after focused tests; a local parser test cannot replace the repository's strict static build.

## Repair and review loop

When review finds a guard gap, batch compatible fixes into one coherent head mutation. Re-run focused tests, the full local suite, lint/compile/projection checks, and the integrated compatibility workflow. A base retarget can make an integrated Site check newly applicable even when the feature-branch workflow did not run it, so qualify the exact post-retarget head explicitly.

Reply to the existing review finding with the old head, repaired head, reproduction, and bound validation evidence, then resolve the thread only after the repair is verified. A head change invalidates exact-head CI and review evidence; acquire a new member-scoped exact-head review when required. Keep a prior whole-stack diagnostic as historical evidence and do not repeat it merely because a bounded repair changed the head. Use `codex-review-reconciliation` and `github-exact-head-closeout` for provider review and guarded-merge mechanics.
