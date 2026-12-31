---
name: repository-source-browser-retirement
description: Replace a Site-owned Git repository/file browser with immutable upstream blob, tree, and commit links while preserving semantic navigation, projected repository views, and authority-owned publication contracts.
metadata:
  short-description: Retire Site repository browsers safely
---

# Repository source-browser retirement

Use this skill when a documentation Site currently exposes its own general-purpose
repository browser, file route, repository-tree route, or inline source preview and
the intended replacement is the upstream provider's immutable source browser.
This skill covers the architectural migration and its proof obligations. It does
not authorize merging, deployment, provider-history rewriting, or unrelated
cleanup.

## Preserve the semantic boundary

- Treat repository source browsing as an upstream-provider concern. The Site may
  link to immutable upstream GitHub pages; it must not recreate a Git checkout,
  source corpus, or repository resolver for browsing.
- Keep semantic publication/navigation features distinct. A guided/index view,
  published document routing, and a projected Composition material tree are not
  repository-browser features and must remain when their semantics are still
  required.
- Keep authority responsibilities separate: publication and semantic resolution
  belong to Integration, HTML/runtime rendering belongs to Site, and provider
  repository browsing belongs to GitHub. Never merge or copy implementation
  history across authority branches.
- Classify historical audit text separately from active routes, links, tests, and
  runtime registrations. Historical descriptions of retired routes do not justify
  keeping the implementation or make the current generated Site invalid.

## Discover the active implementation first

Refresh live authority heads, selected Bundle revisions, schema/version, open PRs,
and applicable CI before editing. Search both code and generated/public-route
contracts for route names and dependency vocabulary, including:

- `/files/`, `/repository-trees/`, repository browser/tree/viewer modules;
- preview payloads, viewer/preview relative URLs, source records, and provider
  repository manifests;
- guided renderers, source-link helpers, provenance UI, Composition Playground
  links, Service Worker assets, route exceptions, and public URL tests.

For every candidate, find callers before deleting it. Separate browser-only data
from semantic publication data; do not remove a field merely because it appears in
an old browser implementation if a remaining publication, provenance, translation,
glossary, or guided consumer still needs it.

## Use immutable source URLs

Prefer one small provider-neutral URL helper with explicit operations for:

- `commit(full_commit_sha)`;
- `blob(full_revision, path)`;
- `tree(full_revision, path)`.

The helper must require an exact revision, URL-encode repository paths correctly,
and preserve legitimate line/fragment suffixes. Use `/commit/<SHA>` only for values
known semantically to be commits. Do not reinterpret arbitrary 40-character Git
object IDs as commits, and never emit authority branch names as canonical source or
provenance URLs.

When rewriting links, preserve these distinctions:

- a published document target remains a Site link;
- an `index.md` navigation edge keeps its guided behavior;
- an unpublished source file becomes an immutable blob link;
- a source directory becomes an immutable tree link;
- a displayed exact commit revision becomes an immutable commit link.

Audit Site-owned source links, provenance displays, Markdown rewriting, guided
fallbacks, Playground source links, and shared navigation together so URL
construction is not duplicated across renderers.

## Remove the browser in authority-local stages

Use independent stacks with logical responsibilities:

1. **Integration contract stage** — remove source corpora, browser records,
   previews, and non-viewable-blob payloads that have no semantic consumer. If the
   Bundle structure changes incompatibly, bump its schema version and update the
   producer, validator, contract, fixtures, determinism tests, and documentation.
2. **Site link stage** — move active source/provenance fallbacks to immutable
   upstream URLs while browser callers still exist.
3. **Site deletion stage** — remove browser/tree routes, renderers, previews,
   templates, CSS/JS registrations, Service Worker entries, route exceptions, and
   tests only after caller searches prove the links are gone. Do not retain hidden
   compatibility routes or add redirects unless a separate hard requirement exists.
4. **Site Bundle-consumer stage** — consume the lean Bundle through the existing
   contract. Site rendering must succeed without provider checkouts, provider source
   blobs, or Integration implementation code physically present.

Do not put Site HTML/runtime work in Integration or provider semantic resolution in
Site. Keep `/guided/` and the Composition Playground material tree intact unless a
separate semantic change is explicitly authorized.

## Prove structural Bundle closure

Do not replace a repository-source corpus with a differently named sidecar and do
not distinguish browser payload by JSON-key keyword heuristics. Define the physical
Bundle as:

```text
exact declared semantic model files
+ exact qualified publication outputs derived from authoritative models
```

Compute the allowed publication-path set from existing authoritative declarations
(documents, translations, and declared publication assets/outputs as appropriate),
then require physical publication paths to equal that set. An undeclared sidecar
must fail even when it existed before sealing, uses a harmless filename/extension,
or contains ordinary JSON keys such as `source_text`, `preview`, or `entries`.
Conversely, a declared publication JSON file containing those keys must remain
valid. Test missing declared outputs, undeclared JSON/binary sidecars, renamed
source-corpus content, and exact declared-set equality.

## Acceptance invariants

After rendering and packaging, prove the negative and positive contracts:

- generated `files/` and `repository-trees/` directories do not exist;
- active generated HTML has no links to either retired route, including absolute
  links back to the configured public Site; unrelated external sites using those
  path fragments remain valid;
- immutable source/provenance URLs use full exact revisions and correct commit/blob
  versus tree semantics;
- guided published documents, index navigation, raw files, and directories each
  retain their intended distinct behavior;
- the Composition material tree and exact-revision source links remain present;
- the lean Bundle contains no browser/source-preview records or equivalent complete
  provider source corpus;
- isolated Site rendering works from Site source plus the accepted Bundle alone.

Run focused tests after each logical stage, then the authority-appropriate normal
CI and exact-head qualification. Inspect generated output and static reachability
searches; a passing unit suite alone does not prove that a deleted public route is
unreachable.

## Handoff evidence

Report each authority PR's base, exact head, responsibility, schema/Bundle identity,
and dependency relationship separately. Record the generated-route checks, guided
and Playground checks, isolation result, exact source revisions, final CI evidence,
and any historical-text exceptions. Keep review applicability and merge
authorization separate from implementation correctness.
