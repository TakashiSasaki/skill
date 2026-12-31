# Field-tested local-validation patterns

These patterns came from implementing local-first readiness across several
independent authorities. They are useful when the first implementation appears
correct but a second run, a different checkout shape, or a clean environment
reveals a boundary defect.

## Establish a trustworthy baseline

Refresh the remote head of every authority before measuring or editing. A local
worktree can be clean and still be stale, so record both the authority head and
the exact checkout used for every baseline command. If a worktree moves while
the work is in progress, re-run the affected measurements at the final exact
head instead of comparing results from different commits.

Record test inventories and wall-clock timings before the change. Treat old
counts as baseline evidence, not permanent constants: a discovery-floor check
should detect unexplained loss, while intentional renames, skips, or moves must
be described and linked to their replacement coverage.

When a baseline fails, classify it before changing code. Preserve pre-existing
failures as separate evidence so a later pass cannot accidentally hide a defect
that was already present.

## Keep validation profiles honest

Treat each profile as a contract, not just a list of commands:

- `fast` is a repeatable editing check and may accept a dirty tree.
- `ready` validates one exact committed candidate and should require an exact
  full head plus a clean tree.
- artifact/provider/runtime-local profiles may use explicit local resources.
- browser, hosted-artifact, cross-authority, OS, and release checks remain remote
  where their fidelity depends on the hosted environment.

Exercise the negative boundary as well as the happy path. An offline `ready`
run must fail or defer explicitly if a provider protocol, browser, or network
resource is unavailable; it must not silently invoke a remote-owned validator.
Conversely, do not remove protocol-dependent tests from the canonical suite just
because the offline profile cannot run them. Gate only the unavailable capability
and run those tests when the explicit protocol/resource is supplied.

If a consumer needs a semantic rule owned by another authority, call its public
contract or canonical validator. A profile parameter that controls whether an
external protocol is available is safer than copying the provider's semantics
into the consumer.

## Make repeated runs clean

Local tests often create descriptors, generated state, bytecode, temporary
repositories, or caches. If those outputs are left in the source tree, a later
phase-zero or clean-tree check can report a false failure—or, worse, a stale
generated file can make a validation pass for the wrong reason.

Prefer a temporary workspace for generated state. If the real source tree must
be used, track the exact known outputs produced by the run and remove only those
paths in a `finally`/cleanup path, including on test failure. Never use a broad
recursive deletion to restore cleanliness. Add a repeat-run or post-run clean
check so contamination is detected during development rather than in CI.

## Make discovery and dependency checks fail closed

Use the canonical test runner's discovery result for both local and CI. Empty
inventories, import failures disguised as skips, stale shard exclusions, and
deleted/renamed identifiers should be errors. A one-shard local union should be
compared with the union of CI shards when the repository uses sharding.

For environment dependencies, derive a bounded import inventory from the actual
entrypoints executed in each environment. Keep explicit import-name aliases
(`yaml` → `PyYAML`, for example) and separate build, runtime, visual, and release
requirements. Add a negative fixture that removes one declared distribution and
asserts failure; checking only the current repository can miss a future import
or a package that happens to be installed globally.

## Preserve independent authority topology

When several authority branches are involved, create stacks within each
authority only. Do not merge, rebase, or cherry-pick across authority histories;
consume cross-authority behavior through the published contract or an explicit
provider checkout. A later PR in one authority may depend on an earlier PR in
that same authority, but the whole-work review should be requested once after
the final in-scope PR exists, with every base/head and dependency edge listed.

When a safe branch switch encounters a stale or conflicting local application,
inspect the live branch diff and reapply only the intended logical patch. Preserve
the user's stash/worktree state and verify the resulting exact head; do not use a
destructive reset to make the topology look clean.
