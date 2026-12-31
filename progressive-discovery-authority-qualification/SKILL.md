---
name: progressive-discovery-authority-qualification
description: Qualify adoption or repair of an immutable progressive-discovery Skill across independent Git authorities, including safe generated-index mutation, exact revision pins, and final review handoff.
---

# Progressive Discovery Authority Qualification

Use when a repository has an optional progressive-discovery Policy profile and a
canonical `maintain-progressive-discovery` Skill, especially when several
independent authorities or a provider/Site projection must consume it. Do not use
this to invent a navigation taxonomy, or for an ordinary single-repository docs
edit without a canonical Skill or cross-authority qualification need.

## Preserve the authority model

- Start from live authority heads and live PR head/base/CI/review state. Treat
  supplied SHAs as historical hints, never current state.
- Keep Git histories independent. A cross-authority dependency is an exact,
  immutable revision in data or configuration; never satisfy it with merge,
  rebase, or cherry-pick. Restack only within the relevant authority.
- Continue existing PRs and their effective bases rather than recreating a
  parallel implementation. Recheck a downstream pin after its provider changes.
- Keep generic discovery semantics in the canonical Skill. A consumer adapter
  may supply inventories, generated-output declarations, validation commands,
  and explicit exclusions, but must not redefine those semantics.

## Adopt safely

- Require explicit selection of both the optional profile and the Skill. Verify
  that the profile is not injected into `core`; unselected consumers must not
  receive rules or automatic mutation.
- Keep authored navigation curated. The Skill may change only declared generated
  artifacts after `--apply`; it must not rewrite authored indexes or local human
  edits.
- A generated write or delete needs a plan-time snapshot and a just-before-write
  recheck of bytes, generated marker, ownership, tracked/dirty state, and
  expected target state. Dirty, authored-occupied, ownership-unknown, or changed
  targets are `AUTHORITY_NEEDED`, not a force-write opportunity.
- When a safety bug is found, add the minimal fixture first (not a consumer-only
  workaround), then fix canonical behavior and run the affected consumer proof.
  Preserve regressions for dirty targets and plan/apply TOCTOU changes.

## Qualify discoverability

- Run the canonical Skill's dry-run machine report on each authority. Its
  expected set must come from authoritative inventories, declarations, or
  explicit exclusions, never just existing indexes.
- Accept `NO_UPDATE_REQUIRED` only when roots, required nested indexes, links,
  expected coverage, generated freshness, ownership, exclusions, and
  classifications all validate. Distinguish deterministic `UPDATE_REQUIRED`
  from semantic or mutation `AUTHORITY_NEEDED`.
- Audit root and nested indexes as semantic discovery boundaries. Do not retain
  an index merely because it already exists, mirror every directory, or copy
  repository-relative source paths into a deployed namespace.
- For a Site projection, validate a static Markdown entry point in built output,
  public URLs, locale routing, and exact provider revision/blob provenance.
  Site deployment remains separate from build qualification.

## Evidence and handoff

- Run focused local checks while implementation is changing; defer expensive
  provider/Site qualification until the exact dependency inputs are stable.
  Classify every CI failure using exact-head evidence; do not call it inherited
  without reproducing it on the claimed baseline.
- Before a final diagnostic review, re-fetch all exact heads/bases, dependencies,
  CI state, review submissions, comments, reactions, and unresolved threads.
  Re-evaluate whether an older finding applies to the candidate head.
- Use the repository's immutable review-scope planner when one exists. Bind the
  request to its selected scope, exact heads/bases, cross-authority pins, and
  unresolved evidence. Request one non-duplicate review.
- After the requested final review, stop without polling unless the user asks to
  continue. Report implementation, local validation, authority qualification,
  review, merge, adoption, publication, and deployment as separate states.

## Live snapshot retrieval

When fetching a large PR stack through GitHub GraphQL, avoid multiplying
100-item limits across threads, comments, and reactions: the query can exceed
the node budget before execution. Fetch CI separately, use bounded nested
connections, and inspect pagination at every level before claiming a complete
review snapshot. Preserve raw responses alongside the exact head/base bindings.

## Remediation patterns proven during qualification

- A global preflight does not protect a later target mutation. Exercise a
  two-target apply where the later target changes after global checks; verify
  write and delete refusal and retain the first target in the applied report.
  Test CLI exit status in a subprocess, including cases whose final validation
  succeeds despite apply errors. Document the remaining check-to-I/O race.
- A private holding directory has its own creation race. Serialize the
  repository namespace for cooperating writers, capture the directory identity
  before opening it, and compare it with `fstat` after `O_NOFOLLOW` open. For an
  existing generated file, do not write through a public fd after validation:
  complete a private replacement, use `renameat2(RENAME_EXCHANGE)`, validate
  the detached old inode and the public replacement, and reverse only when the
  public name still contains the operation's replacement. Clean up a holding
  directory by atomically detaching it to an operation-private name and
  validating that detached identity; avoid a public-name stat/rmdir pair and
  retain state when identity cannot be proved. Add first-failing regressions
  for each boundary and document that this is not filesystem-wide atomicity.
  Apply the same exchange protocol to rollback regeneration; rollback is
  another mutation boundary and must not reuse the old public descriptor.
- Selection-only configuration is not proof of Skill distribution. Validate the
  consumer configuration, run its pinned render toolchain, and inspect the lock
  and generated script. Where handwritten AGENTS is intentional, use the
  supported disabled output rather than overwriting it. Compare required Action
  pins against the selected exact toolchain SHA with a regression.
- Keep Site-owned document identities in Site's catalog/routes and qualify them
  against the selected historical Bundle. A missing Site slot does not by itself
  justify adopting a newer Integration release. Verify static index freshness
  against that exact built artifact.
- A mixed recipe directory is not a machine asset inventory. Enumerate the
  provider-owned JSON assets and preserve their public destinations. Check
  navigation Markdown exclusion without weakening Integration's validator.
- Reader indexes and source-maintenance indexes have different publication
  closures. Keep both canonical and translated reader link sequences aligned;
  route unpublished maintenance inputs from the source root. If the adapter
  excludes those inputs from a reader-boundary expectation, record the reason
  and separately test that their source-root routes still exist.
- Run one exact provider-tuple Integration qualification before final review:
  per-authority tests can miss a canonical generated ownership marker rejected
  by the graph parser. Accept only the defined marker in its defined position,
  preserve line diagnostics, and assert unchanged exact Git blob provenance.
- When graph schemas change their root from `docs/index.md` to `index.md`,
  route by each provider's declared root role, not a set of historical filenames.
  Render a fixture containing both paths under each supported schema, including
  localized links, breadcrumbs, output files and translation pair maps. Keep
  schema-version validation type-strict: Python accepts bool/float as integer
  equals unless the type is checked explicitly.
- Preserve negative evidence from declared inventories: a missing inventory or
  referenced local document is an error, not a reason to omit it from the
  expected set. Parse malformed adapters fail-closed, reject escaping or symlink
  generated paths before reading or applying, and validate orphan indexes too.
  Mark foreign/provider or deployed path namespaces explicitly so their paths
  are not mistaken for repository-local documents.
- Generated adoption source identities must exclude runtime bytecode caches.
  Test source discovery after importing/executing the generated Skill, not only
  in a pristine checkout. Refresh finalized adoption metadata as well as config,
  lock, workflow, and generated prose when a canonical toolchain pin changes.
- A deterministic generated asset's source identity must cover every generator
  and schema it consumes. Test dirty-input refusal using the actual path list
  passed to Git; mocking an unconditional dirty response can conceal omissions.
- Qualification must invoke the canonical discovery command and require its
  semantic clean result. Test the qualification entry point with a stale
  generated index and a missing authored root. Count actionable plans by their
  action, excluding explicit no-op entries.
- After a review batch, repair the entire known actionable set before repinning
  consumers and acquiring new exact-head evidence. Preserve independently clean
  unchanged members. A tip-only diagnostic cannot supply missing lower-member
  acceptance; use individual reviews when the canonical contract requires them.
- Treat configuration inputs and read-side discovery targets as the same path
  boundary as generated writes: reject external/symlink adapter or policy paths,
  Git metadata destinations, and symlinked expected documents before reading or
  counting them. A write-only containment check leaves the authority decision
  vulnerable to external inputs.
- For public route validation, test empty components as well as ordinary dot
  segments. For legacy root aliases, reserve a namespace outside provider source
  paths; a special directory inside that namespace can collide with a legitimate
  provider directory bearing the same name.
- A publication refresh containing a manifest and several assets needs staged
  validation of the complete snapshot. Exercise later-write failure and commit
  rename failure. State rollback and crash/visibility limits precisely; two
  directory renames are not an atomic filesystem exchange.
- Run the actual authority preflight before pushing: a passing test suite can
  still omit lint or import-to-distribution ownership checks. In review result
  reconciliation, REST inline-comment `commit_id` may move after later commits;
  bind original findings using the review submission and `original_commit_id`.
  Fetch lightweight thread identities separately from paginated comments and
  reactions to avoid exhausting GraphQL's multiplied connection cost.
- Include publication descriptors in the same staged transaction as manifests
  and payloads. A descriptor write after committing the directory can still
  leave a mixed snapshot even when payload rollback tests pass.
- Distinguish global inventory coverage from a published child index's scope.
  Source-only catalogs may be linked from the authority root with a reasoned
  child-scope exclusion, but must remain globally expected and reachable. Prove
  the test fixture actually contains the authored child boundary before claiming
  a first-failing regression.
- Test apply idempotence immediately after creation and regeneration, before a
  Git commit. Exact deterministic bytes require no mutation; do not confuse a
  harmless no-op with permission to overwrite dirty differing content.
- Render adversarial navigation prose with the real Markdown engine and inspect
  resulting links/images. Escaping only destinations leaves titles, labels and
  descriptions able to create undeclared links; duplicate section labels must
  not serve as entry-group identifiers.
- Validate inventory-derived paths before suffix filtering, not only explicit
  expected paths. Reject duplicate YAML mappings as well as JSON members. Keep
  deployed metadata and schema-relative references out of repository-path
  inventories; declare actual source contracts separately and prove no prior
  expected document was lost during that correction.
- A generated ownership marker must occupy its canonical first line. Exercise
  tracked authored prose containing a quoted marker for both overwrite and
  retirement; substring matching is not an ownership check.
- Validate generated Markdown links against the completed Site artifact using
  the deployed file/directory resolver. Freshness equality and HTML-only link
  checks cannot detect a typo in a literal Markdown-only discovery href.
- Audit ordinary generation entry points, not just the discovery CLI. A catalog
  generator must not overwrite the protected index before qualification invokes
  the safe Skill. Delegate index writes to the locked canonical CLI; report
  prior changed outputs if a later apply is refused, without claiming a global
  transaction. Test clean regeneration as well as refusal and concurrent edits.
- Use literal Git pathspecs for per-target tracked/dirty checks. A wildcard in a
  real directory name can otherwise borrow another path's tracked status,
  especially when the literal target is ignored and untracked.
- Validate generated inventory scope types/paths before planning, classify dirty
  retired targets during dry-run, and resolve fragment-only links against the
  source file. After successful generated repair, recompute authored navigation
  work while retaining requested-plan and applied-change evidence.
- A successful `git status` is insufficient when index flags suppress changes.
  Inspect literal index entries and reject assume-unchanged/skip-worktree states
  before mutation. Preserve unknown tracking/dirty states as unknown, including
  for creation; never map a failed Git query to clean or untracked.
- Classify generated ownership from one byte snapshot, with readable UTF-8 state,
  marker placement and content hash. Binary/unreadable targets need a structured
  refusal, and malformed authored URLs must not throw away applied-change
  reporting. Invalid adapters must not feed actionable plans.
- JSON Schema integer equality accepts decimal/exponent spellings such as 2.0.
  If an established protocol requires integer JSON tokens, retain its raw parser
  check and explicitly require that companion validator; do not pretend a
  structural schema alone enforces lexical or cross-record constraints.
- Missing YAML support cannot authorize policy selection through a nesting-blind
  fallback. Refuse apply when the parser is unavailable. Reject blank generated
  headings before writing, and exclude non-rendered comment/code links from
  reachability while preserving ordinary labels containing inline code. Run
  the real authority audits before finalizing this parser change: a blanket
  backtick rejection can incorrectly remove legitimate navigation.
- Bind graph-version compatibility to the enclosing Bundle contract. Historical
  Bundle readers may accept legacy graphs without allowing a current Bundle
  version to certify the old discovery root. Test both seal and validate, plus
  retained historical acceptance.
- Before landing a stack through base-only retargets, inspect validators that
  require the comparison base to be an ancestor of the accepted head. The new
  authority merge commit is not that ancestor. A narrowly justified guard can
  accept a unique common ancestor with an identical entire base tree, while
  rejecting target-content drift and retaining descriptor/version checks.
  Exercise real Git history in the regression; do not rewrite accepted heads.
- Derive full workflow input SHAs from the verified topology record and verify
  each commit object before dispatch. Never manually expand an abbreviated SHA.
  Include literal self-adoption test pins in supported pin-refresh verification
  and run the adoption member's full suite before repinning downstream users.
- Validate both generated heading fields and reject retirement of the configured
  active root before planning. Share rendered-block filtering between link and
  fragment checks; test comment/code headings, explicit anchors, mixed tab
  indentation, closing-fence syntax, prose attributes and exact fragment IDs.
- Selecting a Skill does not wire it into required CI. Invoke its actual
  distributed CLI and require NO_UPDATE_REQUIRED in a repository-level required
  test or qualification entry point. Prove a real removed/broken link fails the
  same gate. Check each selected consumer's actual development environment:
  parser fail-closed behavior may expose a previously hidden missing dependency.
- A publication provenance inventory must include the publication generator
  itself, not only the semantic projection/intent generators. Test dirty inputs
  against the actual Git path list. After same-authority generated-asset merge
  conflicts, merge source normally and regenerate from that upper source
  snapshot; never hand-edit compressed assets or reuse a lower semantic binding.
- A documented standalone raw JSON validator must reject duplicate members at
  every object depth, even when the complete Bundle loader already rejects them.
  Test root, provider, index and diagnostic duplicates on the public entry point.
- Parsing selection YAML is not schema validation. Use the canonical schema-2
  source before granting mutation authority; distribute it through the supported
  Policy renderer, with an equality regression and no consumer-local override.
  Upgrade evaluation fixtures to complete valid configurations so they do not
  accidentally test an unsupported shortcut dialect.
- Exclude hidden blocks before both grammar and link validation, preserving line
  boundaries. Target documents may use setext as well as ATX headings. Git query
  execution errors are unknown state just like unsuccessful exits, including
  during dry-run; test missing executables/process-creation failure explicitly.
- Reject generated writes and retirements beneath explicit exclusions or closed
  inventories before constructing a mutation plan. Include the configured root
  in authored repair planning even when its parent is the repository itself;
  preserve global expected coverage for nested configured roots. Keep authored
  and declared generated ownership sets disjoint after apply and on dry-run.
- Inventory recognition and final path validation must share case-insensitive
  suffix semantics. Recognize path-like list strings before canonical-path
  rejection, including malformed fragment/whitespace spellings, so they cannot
  disappear into a false empty expected set. Include the active root in
  exclusion/no-index preflight, and test without an unrelated old root masking
  the failure. A missing retired target is a no-op only after Git proves it is
  untracked and clean; cover unstaged/staged deletion, committed deletion and
  unknown Git state.
- Validate scalar identity types before set membership or dictionary lookup.
  A malformed root path supplied as an array/object must produce the same
  structured authority refusal as an invalid string, not an unhashable-type
  traceback. Finish this bounded sibling repair before requesting new review.
- Keep informational authority-owned metadata distinct from machine path
  inventories. Validate booleans as actual booleans and document supported
  declaration shapes. Local surface path arrays need containment/existence
  checks, including pending declared generation; descriptive external
  source/consumer relations must not be coerced into local paths or a new
  central semantic-name enum. Disposition an overbroad review recommendation
  with current consumer contracts and positive compatibility tests.
- Self-adoption can stale a toolchain SHA repeated in maintainer prose even when
  config, lock and generated headers agree. Route that prose to the selected
  configuration/lock instead of duplicating a moving identity; preserve separate
  immutable landing/gate anchors and test both generated instruction contexts.
- Validate predicted path kinds before apply, not only existing filesystem
  kinds: a declared generated file cannot have a directory-only surface spelling
  or contain another active index. Test the first apply and subsequent dry-run
  for the same adapter, including two planned targets whose types conflict.
- When repeated canonical reviews still change Policy, qualify that frontier
  first. Keep consumer pins stable until Policy acceptance, then repin and
  reacquire downstream exact-head evidence once. Review packets must bind each
  member's actual configured toolchain separately from the prospective canonical
  distribution and independent maintainer/publication identities.
- A path recheck alone cannot prevent parent-directory rebinding at filesystem
  I/O. Walk directories with no-follow descriptor-relative operations and retain
  those descriptors through writes/deletes and any owned rollback. Recheck the
  opened regular-file identity and bytes before writing; use exclusive creation.
  Exercise parent replacement after global preflight for create, regenerate and
  retirement, while verifying an external victim remains unchanged. State the
  remaining same-file concurrency limits rather than claiming a transaction.
- If the selected transaction-ownership rule requires rollback, preserve both
  facts: attempt only operation-owned restoration and report the complete
  mutation history. Compare current inode/content before restoring a changed
  file, refuse concurrent recreation when undoing deletion, and report residual
  changes when safe rollback is unavailable. Regression-test a concurrent edit
  to an earlier target while a later target fails.
- Reject unknown generated-specification members before planning; a typo in an
  inventory field must not silently widen the generated navigation scope.
- Compare documentation-build navigation with the discovery expected/reachable
  sets using the documentation root namespace. Keep source-only maintainer
  documents in source navigation and explicit expectations without promoting
  them into a separate publication catalog merely to satisfy coverage.
- A retained parent descriptor does not bind a shared leaf name to an inode for
  unlink. For safe removals, atomically detach into an operation-private directory,
  verify the captured inode/content, then remove only that captured object. Use
  atomic no-replace restoration for mismatches; if the public name is occupied
  again, preserve both objects and report the recovery path in the mutation
  history and errors. Test file, symlink, directory replacements and restoration
  collisions. Refuse unsupported filesystem primitives explicitly.
- Include mkdir in multi-step ownership tracking. Roll back only newly created,
  same-identity empty directories, in reverse order, preserving pre-existing
  parents and concurrent contents. Exercise both ordinary cleanup and the
  retained-nonempty case; do not claim complete rollback when directories remain.
- A public mkdir followed by stat can claim a concurrent replacement as owned.
  Construct new directories privately, capture their inode before exposing the
  name, and publish with atomic no-replace rename. Restore deleted-file bytes and
  saved permissions privately as well, applying fchmod after writes so umask
  cannot silently change the restored mode. Test replacement before ownership
  capture, replacement during rollback writing, and restrictive umask. Apply the
  same private construction/no-replace publication to ordinary generated-file
  creation, revalidating the planned target immediately before publication; an
  authored occupant must survive without a public placeholder being written.
- If generic source review keeps changing, stabilize and accept that lowest
  reusable source first, then restack/self-adopt and qualify consumers. Record
  the temporary pending-restack state honestly; do not describe a moving lower
  base as an accepted ancestor of an unchanged upper member. Dependent adoption
  revisions are informational context, not input dependencies of the generic
  source review itself.
