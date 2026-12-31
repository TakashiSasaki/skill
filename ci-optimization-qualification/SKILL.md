---
name: ci-optimization-qualification
description: Qualify an existing repository-wide CI bootstrap optimization across dependent authority PRs, with exact-head trigger, review, release-alignment, and performance evidence. Use for stacked CI optimization closeout; it does not authorize merging, publishing, or promotion.
metadata:
  short-description: Qualify stacked CI optimization work
---

# CI optimization qualification

Use this skill when most of a repository-wide CI bootstrap optimization already
exists in open, possibly stacked pull requests and the remaining work is to
refresh live state, repair justified findings, and prove the resulting heads.
It complements `stacked-pr-ci-closure` and
`codex-review-reconciliation`; those skills remain authoritative for general
stack closure and Codex-review reconciliation.

The output is a qualified, reviewable handoff—not a merge, deployment, release
promotion, or claim that an intentionally red release gate is green.

## Refresh before editing

- Fetch and prune the remote, then query every in-scope PR again. Record its
  number, base, head branch, exact head SHA, state, draft status, dependency
  order, and the worktree that owns it. Remembered SHAs and local tracking refs
  are only leads.
- Re-check the live state immediately before the final report. A commit created
  during remediation invalidates checks and reviews tied to the previous head.
- Preserve authority-local stacks and their ancestry. Do not flatten stacks,
  mix histories between authorities, or edit historical/stale branches just to
  make an audit uniform. Work from the repository's local instructions and the
  specific worktree for each authority.

## Repair stacked-PR trigger coverage

Audit active canonical workflows in every authority touched by the optimization.
The important distinction is between the semantic authority/base and the
spelling of a feature branch.

- A finite `pull_request.branches` list such as an authority name plus a few
  `feat/*` prefixes can exclude the second or later PR when its base is an
  arbitrary authority-local branch. Prefer the workflow definition inherited
  from the PR base together with the workflow's internal authority classifier.
- Remove only the feature-spelling filter that creates this hole. Preserve
  useful `paths` filters, push-branch filters, required cross-authority guards,
  and checks that prevent history mixing.
- Limit the audit to active canonical workflows and current optimization
  stacks. Do not rewrite old branches merely because they contain the old
  trigger shape.
- Add a cheap regression test that models an arbitrarily named authority-local
  stacked base and proves it is selected. Test the actual trigger policy or
  classifier, not only a hard-coded list of currently known branch names.

For final evidence, query checks and Actions runs by the exact current SHA.
Predecessor-head evidence is not final-head qualification. Include all
semantically important jobs, such as consumer runtime, schema validation,
materializers, projections/publication, browser acceptance, and authority or
cross-authority gates. For a live run, poll that run rather than starting a
duplicate run.

## Bind reusable artifacts to the successful attempt

When an optimization adds a focused consumer of a canonical build artifact,
run identity and head SHA are not sufficient provenance. A rerun can expose a
latest successful build job while the run-level artifact list still contains
an artifact emitted by an older attempt. Select the unique successful producer
job and require a closed time-window binding:

`build.started_at <= artifact.created_at <= build.completed_at`

Parse all three values as timezone-aware UTC timestamps. Missing, malformed,
naive, reversed, or out-of-window timestamps must fail closed. Retain every
other trust binding already required by the canonical helper: unique successful
job and artifact, run/head identity, expiry, immutable digest, build-input
identity, repository/base-SHA binding, publication provenance, provider or
Composition/Policy revision, and safe archive extraction. Add both a positive
time-bound case and a rerun case where the stale older-attempt artifact is
rejected, plus malformed/missing timestamp coverage.

A focused lane consuming this artifact remains diagnostic-only. A missing or
unqualified artifact means unavailable/defer-to-canonical, not successful
acceptance; a mixed product, runtime, build, publication, or CI-control delta
must make the shortcut ineligible.

## Audit bootstrap invariants without restoring old matrices

When the requested policy is runner-native bootstrap, verify active workflows
repository-wide rather than checking only the edited files. Typical invariants
are:

- no Windows runners, OS compatibility matrices, Python-version matrices,
  `actions/setup-python`, or `python-version` selectors;
- no Node-version matrices, `actions/setup-node`, or `node-version` selectors;
- no Bun, `bunx`, or setup-Bun usage;
- no unqualified `run: python ...` commands unless the repository explicitly
  defines an exact, managed evidence-command allowlist;
- Playwright remains the browser-test framework, with system Chrome/Chromium
  and runner-provided drivers where semantics permit; do not migrate to
  Selenium or delete a necessary Playwright controller installation;
- virtual environments remain only at real isolation or locked-dependency
  boundaries, and dependency lockfiles and managed contract values are not
  weakened to satisfy a style check.

For negative rules, assert the absence of every non-allowlisted occurrence in
active workflow files. Proving that two known commands exist is not a negative
guard. Keep allowlists exact and path-bound; do not rewrite a managed command
or contract value merely to appease the guard.

## Treat fallback paths as deterministic contracts

For runner-native executable discovery, test each search layer independently.
For a PATH/interpreter-adjacent/user-scripts fallback, manipulate an isolated
temporary environment and assert both selection and fail-closed behavior. Do
not rely on the developer machine or a hosted runner happening to lack the
executable. Cover at least:

1. PATH has no candidate;
2. only the user-scripts candidate exists and is executable;
3. that candidate is selected;
4. no candidate exists and the operation fails with the intended error.

## Separate release alignment from CI optimization

An installer-candidate failure can be a real release/toolchain problem even
when the optimization correctly removed compatibility matrices. When an
installer smoke test says the installed skill does not select the stable
toolchain, compare the complete authoritative chain:

`stable toolchain selection -> published skill-source manifest -> installer
candidate output -> release/promotion descriptor`

Classify the mismatch as stale generated/release state, an intentionally
unpromoted candidate, or an actual defect. Do not remove or weaken the smoke
test, rewrite stable-toolchain or manifest SHAs arbitrarily, or declare the
optimization fully green while relevant installer evidence is red. Implement a
fix only when it is unambiguous and within the existing authority. If the
correct next step is a human release/promotion decision, stop at that boundary
and document every conflicting revision and the required promotion sequence.

## Reconcile existing review findings

Inspect review submissions, ordinary issue comments, inline threads, thread
resolution, and relevant reactions. Bind each finding to the SHA it reviewed
and classify it against the current head as fixed, actionable, invalid, out of
scope, or evidence-insufficient.

- Reply to and resolve existing findings after the repair is present at the
  current head; preserve a link to the exact head and the applicable tests.
- Do not request another cumulative/whole-stack review when only the already
  reported finding was repaired. If acceptance is needed, request a narrowly
  scoped remediation review naming the existing finding and exact new head.
- A changed head makes old exact-head review evidence stale, but does not by
  itself justify duplicating an equivalent review request.

For GitHub inline replies, use the supported reply form—`POST
/pulls/{number}/comments` with `in_reply_to`—if the older reply endpoint is not
available. Construct request payloads without shell interpolation that can
execute backticks or substitutions; use a safely quoted input file/argument.

## Gather honest performance evidence

Separate structural evidence from measured timing. Count removed matrix legs,
setup actions, browser/driver downloads, and dependency-install stages from the
old and final workflow definitions. Then compare only reasonably comparable
recent runs, recording raw runner seconds, critical-path job wall time, and
useful step timings.

Do not calculate a percentage when workflow responsibilities, browser setup, or
qualification scope changed enough to make the runs incomparable. Report
structural reductions even when measured time is noisy, and say explicitly when
the available runs cannot support a speedup claim.

## Local validation and runtime limitations

- Run the authority's canonical local preflight with an expected-head check
  whenever available, followed by focused regression tests for the changed
  policy or fallback.
- Use a temporary locked virtual environment only to honor an existing local
  dependency boundary. Never alter project locks to accommodate the host.
- If the host Python lacks pip or a pinned dependency requires a different
  interpreter/runtime than the host supplies, record the limitation and rely
  on exact-head GitHub runner qualification. Do not silently substitute a new
  compatibility promise.
- Keep generated-cache cleanup targeted and verify the worktree is clean after
  validation.

## Handoff gate

Before handing off, report a compact exact-head table for every in-scope PR:

`PR | base <- head | exact SHA | open/draft | required checks | review status | URL`

Also report trigger-audit results, local preflight results, relevant exact-head
CI jobs, unresolved release decisions, performance evidence, limitations, and
timestamps. Leave merge/landing to a later explicit human instruction.
