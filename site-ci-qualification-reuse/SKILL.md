---
name: site-ci-qualification-reuse
description: Design and qualify Site CI changes that separate build, browser, PWA, and full-qualification applicability while reusing only immutable Site artifacts with exact input provenance. Use for authority-level workflow architecture work; not ordinary browser test edits or merge-only closure.
metadata:
  short-description: Gate Site browsers and reuse exact builds
---

# Site CI qualification and artifact reuse

Use this skill when a static Site has expensive browser/PWA checks and several
workflows may build the same Site state. The desired result is explicit
qualification applicability, preserved escalation and safety-net coverage, and
safe reuse of a build whose inputs are proven identical. This skill complements
`runner-native-ci-optimization`, `stacked-pr-ci-closure`, and
`immutable-site-release-verification`; those skills remain authoritative for
their respective workflows.

## Establish the live boundary

- Read repository instructions and identify the Site, provider/Composition, and
  Policy authorities. Keep their histories independent; never combine branches
  merely to make CI changes convenient.
- Before editing, record UTC time, current authority heads, worktrees, active
  PR bases and exact heads, canonical workflows, classifiers, full-qualification
  verifiers, artifact producers/consumers, and recent Actions runs. Re-query the
  same facts before handoff. Prompt-provided SHAs and old run observations are
  leads only.
- Search all callers of classifier fields, workflow/job names, artifact names,
  labels, and verifier contracts before renaming or splitting anything. A full
  verifier may identify a suite by its exact workflow/job spelling.

## Model applicability independently

Make the classifier expose separate decisions for the semantic capabilities the
workflows actually consume. Common outputs are:

`build_required`, `browser_required`, `pwa_required`, `cheap_contract_required`,
and `full_qualification_required`.

The names may differ, but the authority boundaries must be explicit:

- A consumer that needs a Site artifact does not thereby require Chrome.
- Cheap Node/schema/explainability checks may run when their semantic area is
  affected even when browser acceptance is skipped.
- Browser JavaScript, CSS/layout/rendering, interactive behavior, browser-only
  contracts, Service Worker, and PWA changes select the applicable browser
  suites. Use the repository's actual dependency graph rather than a blanket
  filename suffix rule.
- An explicit browser escalation (for example `ci/browser`) must force the
  browser/PWA capabilities it promises. Full-site/full-qualification controls
  must continue to imply every required suite.
- Unknown paths, CI-control/classifier changes, and other deliberately
  fail-closed cases must not silently downgrade to a cheap path.

When splitting a cheap consumer from real-browser acceptance, update the
full-qualification verifier and regression tests together. Preserve scheduled
or manual full browser/PWA safety nets; do not restore manual visual tests to
ordinary PR critical paths without a semantic reason.

## Reuse only exact immutable build state

Derive an input identity from the live build call graph. Include every material
authority revision and build/configuration input (typically Site, provider or
Composition, Policy when relevant, staging/publication inputs, lock/config
identity, workflow/build recipe, runtime image, and deployment identity).
Do not copy a sample identity schema without checking the repository's inputs.

The canonical producer should publish a machine-readable input manifest and
provenance alongside an immutable artifact. A consumer may reuse it only when
all of these are true:

- same trusted repository, PR/base/head, and intended event context;
- a unique successful producer build job and the expected artifact are bound to
  that run and exact head;
- the producer's input identity exactly equals the consumer's identity;
- artifact digest, expiry, provenance, and publication/provider bindings pass;
- for retries, the artifact timestamp lies within the successful producer
  job's `started_at <= created_at <= completed_at` window, using timezone-aware
  UTC parsing.

Missing, malformed, ambiguous, stale, cross-SHA, fork, or mismatched evidence
must never produce a reused build. Treat an input mismatch as a reason to build
fresh when the manifest is valid; treat malformed provenance as unavailable or
fail closed according to the repository contract. Extract archives into a
staging directory and reject traversal, absolute paths, symlinks/hardlinks,
special files, duplicate entries, and pre-existing destinations.

Publication freshness deserves its own input analysis. A current provider or
publication authority revision may intentionally differ from the ordinary PR
artifact; reuse it only when the identities are genuinely equivalent.

Read [artifact provenance guidance](references/artifact-provenance.md) when
implementing or reviewing this path.

## Diagnose browser failures without weakening coverage

For a browser/PWA failure, inspect the exact failed job and the artifact it
consumed before changing code. Capture run, attempt, job, artifact, head SHA,
and digest. Distinguish an assertion or provenance defect from runner/browser
flakiness. If the payload is immutable and the failure is plausibly
intermittent, rerun the same job/attempt or run a separately named diagnostic
against the retained payload; do not silently rebuild a different artifact.
Do not change timeout, assertion, or browser gating solely because one
intermittent run failed. Record the result and remaining uncertainty.

Read [browser/PWA failure triage](references/browser-flake-triage.md) when this
decision is needed.

## Validate the final model

Add tests for representative docs-only, non-browser, browser-sensitive, PWA,
explicit-browser, full-qualification, CI-control, exact-reuse, mismatched
provenance, and publication-freshness cases. Exercise both classifier output
and the workflow conditions that consume it. Validate full-suite discovery by
the actual verifier, not only by a list in documentation.

Run the repository's focused and broad local tests, YAML/action lint, dependency
lock checks, and any canonical preflight. Then inspect required Actions checks
at every current PR head. Report structural evidence separately from measured
timing: build count per exact identity, browser execution rate, skipped jobs,
raw job durations, and any runner variance. Never claim a speedup from
incomparable responsibilities.

Use stacked PRs for separable changes, keep each successor based on the exact
predecessor branch, and refresh bases/heads after every push. If provider CLI
mutation fails because of a deprecated GraphQL field, preserve the error and
retry the same intended mutation through a safe REST/API path; do not infer that
the requested state change happened. Request one whole-stack review at the
final stack tip, then hand off without waiting for its completion. The final
handoff should include the exact-head table, validation, CI and timing evidence,
unresolved failures, and the next safe action.
