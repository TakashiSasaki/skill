---
name: local-first-validation-architecture
description: Improve local-first validation for repositories with expensive browser, artifact, or remote CI by moving deterministic source failures earlier without replacing remote acceptance or authority-owned semantics.
---

# Local-first validation architecture

Use this skill when a repository has cheap checks split between local scripts and
workflow shell, duplicated test inventories, runtime dependency drift, or
qualification-only failures. It is an implementation skill; it does not authorize
merging, deployment, provider checkout, or weakening an acceptance boundary.

## Map the real validation boundary

- Read repository/worktree instructions and inspect the current workflow commands,
  reusable workflows, preflight scripts, requirements inputs, and test discovery.
  Refresh live PR and CI state when the work is stacked; do not trust a reported SHA
  until it is re-fetched.
- Classify checks by cost and dependency: source/core, Node/source, rendered
  artifact, real browser/PWA, provider qualification, and GitHub/API. The local
  source-ready gate should contain all deterministic repository-owned checks that do
  not need the latter resources.
- Preserve the remote boundary for Chromium/PWA lifecycle, browser-driver
  compatibility, immutable artifact transport/identity, GitHub APIs, exact provider
  checkouts, cross-authority qualification, OS/Python matrices, release, and deploy.
  Do not replace those checks with mocks merely to make local or CI results green.

## Make the cheap inventory authoritative

- Use one repository-owned registry or executable entrypoint for cheap validation.
  Local preflight and CI must invoke the same boundary.
- Do not maintain independent manually typed Node/test-file lists in multiple
  workflows. Generate them from the canonical inventory or add a regression that
  proves every cheap workflow test is reachable locally and that expensive checks
  are deliberately excluded.
- Extract cheap source-only workflow assertions—JSON/declaration/markup invariants,
  retired tokens, and similar consumer-owned rules—into a focused validator. Run it
  from both local preflight and CI and unit-test fail-closed behavior.
- Keep producer/Composition/Integration semantics in their owning authority. From a
  consumer repository, invoke the managed validator through its supported interface;
  do not copy its resolver, planner, or publication rules.

## Bind readiness to the exact candidate

- Separate a development-time `fast` profile from a CI-readiness `ready` profile.
  `fast` may run on a dirty tree, but its changed-path inventory must conservatively
  combine committed base-to-HEAD changes, staged changes, unstaged changes, and
  non-ignored untracked files, with duplicates removed. Run appropriate whitespace
  checks for each diff state so a new Python, JSON, or test file cannot escape the
  cheap gate.
- `ready` means that one exact committed candidate is being offered to remote CI.
  Require an explicit expected full HEAD, verify the current HEAD matches it, and
  fail before qualification if the index, worktree, or untracked-file set is dirty.
  Do not add a dirty-tree escape hatch to this profile; use `fast` for intermediate
  work.
- The exact local readiness command should use the real accepted artifact/input
  acquisition and renderer. After the build, assert both positive contracts and
  important negative route/artifact invariants (for example, retired public routes
  must be absent), while leaving browser/PWA and provider-dependent acceptance at
  their remote authority boundary.

## Keep source-ready truthful

- A source-only profile must not install packages, create a virtualenv, contact a
  package index, or depend on a warm cache. Give install-capable managed validation a
  separate explicitly named profile.
- Regression-test the promise with an empty/stale validation cache and disabled
  network/package installation. Fail if the source-only gate attempts installation.
- Keep the explicit managed validator available for its own contract and acceptance;
  moving it out of source-ready must not weaken or duplicate its semantics.
- Document fast construction, offline source-ready, artifact-local, and remote
  acceptance profiles with measured wall-clock times and prerequisites.

## Enforce runtime dependency boundaries statically

- Derive the bounded Python entrypoint inventory from the actual workflow boundary.
  Include scripts run before validation, such as acquisition/materialization helpers,
  not only the nominal build command.
- Traverse reachable first-party imports and nested imports where the entrypoint
  actually executes them. Keep browser-only lazy modules out of unrelated
  environments. Distinguish stdlib and first-party modules from third-party ones.
- Map only necessary import-name exceptions to distributions (for example,
  `yaml` → `PyYAML`) and assert that each required distribution appears in the
  correct requirements input.
- Test completeness, not only current imports: a synthetic undeclared dependency
  introduced through every important workflow entrypoint must be rejected, and a
  fixture removing a dependency such as `PyYAML` must fail the contract. Keep this
  scanner bounded; it is not a package manager and should not create an online
  environment during normal preflight.

## Reproduce qualification-only failures faithfully

- When ordinary preflight passes but provider qualification fails, reproduce the
  workflow filesystem and environment: candidate checkout, sibling provider
  checkouts, exact reviewed revisions, checkout depth/history, working directory,
  and locked dependencies.
- Compare root/discovery/import assumptions between the ordinary and qualified
  layouts. Shallow history can make an independent repository appear to have the
  wrong root; sibling paths can expose current-directory assumptions.
- Fix the assumption at the authority that owns it and add a regression for the
  workspace shape. Do not suppress discovery/import errors, remove qualification,
  use mocks for providers, or turn failure-atomic output into partial output.

## Verify before expensive CI

- Run focused regressions first, then the canonical source-ready/local profile on
  the exact candidate head. Check that every cheap CI test is reached locally and
  that omitted browser/artifact/API checks are omitted intentionally.
- Inspect the exact failed CI job/log before editing or rerunning. Distinguish a
  source defect, environment/path defect, inventory drift, and a superseded run
  whose aggregate failed because dependent jobs were cancelled. A replacement head
  still needs its own complete checks; a cancelled old run does not qualify it.
- Avoid a statement/branch coverage threshold unless a diagnostic uncovered branch
  justifies a focused regression. The success metric is earlier detection of
  deterministic defect classes, not a headline percentage.

## Use the field-tested failure patterns

When a validation change is difficult to make repeatable, read
[references/field-tested-patterns.md](references/field-tested-patterns.md). It
captures the reusable recovery patterns for stale authority snapshots, profile
boundary leaks, generated-output contamination, discovery loss, dependency
drift, and independent authority stacks. Apply only the patterns relevant to
the repository; the reference is guidance, not a requirement to add every
mechanism to every project.

## Handoff

Report the checks moved local, the checks intentionally left remote, exact commands
and durations, dependency/entrypoint coverage, qualification assumptions, exact-head
CI applicability, and any historical superseded/cancelled run separately from the
current head's result.
