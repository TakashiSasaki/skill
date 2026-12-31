---
name: ci-session-efficiency-audit
description: Audit a completed repository or stacked-PR session for avoidable CI, test, review, and API/CLI time using exact run, attempt, and step evidence; produce an evidence-based efficiency report without changing the repository by default.
metadata:
  short-description: Audit CI and review time waste
---

# CI Session Efficiency Audit

Use this skill when a user asks why a CI, test, review, release, or stacked-PR
session took a long time, asks for an efficiency report, or wants reusable
lessons preserved from a completed repair or landing session. It is an analysis
and reporting skill. It does not authorize code changes, workflow changes,
reruns, review requests, merges, deployment, or publication.

It complements local-first-validation-architecture,
site-ci-qualification-reuse, stacked-pr-evidence-reconciliation, and
codex-review-reconciliation. Use those skills for implementation, acceptance,
or live repair; use this one to measure the completed work and identify the
highest-value changes.

## Build an evidence snapshot

1. Identify the target repository/worktree and the session boundary. Read the
   repository instructions and current workflow definitions. Do not rely on
   remembered SHAs, old comments, or a local tracking ref.
2. Refresh the final live state before drawing conclusions: authority heads,
   PR bases/heads, changed files, workflow runs, run attempts, jobs, steps,
   reviews, comments, threads, reactions, and post-merge checks when relevant.
3. Query the exact head. A workflow run or review for an earlier head is
   historical evidence, not current evidence. Keep a replacement head,
   retry/attempt, and base-only movement distinguishable.
4. Use the repository's own build and qualification identity as the binding
   key. When an artifact is reused, check its input manifest, provider pins,
   digest, provenance, run, job, and producer-job time window.

Read references/session-patterns.md for the evidence fields and reusable
failure patterns before writing the report.

## Measure the right time

Report these separately:

- end-to-end wall-clock time from session start to handoff;
- critical-path time for each workflow and stage;
- runner/job occupancy, including jobs that wait for another workflow;
- queue/setup/install time, test time, review wait time, and explicit retry time;
- parallel runs, which must not be summed as if they were sequential;
- structural reductions such as removed matrix legs or reused artifacts;
- measured speedups, only when the compared runs have the same responsibility
  and acceptance scope.

Use UTC timestamps from the provider and convert to the user's requested
timezone only for presentation. If the available history cannot support a
comparison, say so instead of manufacturing a percentage.

## Diagnose failures before counting them as waste

For each failure, record the exact run ID, attempt, job, step, head SHA, and
artifact identity. Read the failing step log. Distinguish:

- a source or contract defect;
- a qualification-entry or filesystem/environment defect;
- an unrelated infrastructure or runner failure;
- a flaky same-head browser/PWA failure;
- an aggregate gate reporting a dependent failure;
- a superseded or cancelled run.

Never infer that a later step passed because an earlier observation showed a
job running, or infer that it ran when an earlier step failed. Inspect the step
conclusion directly. A same-head retry can establish non-reproduction of a
transient failure, but it does not prove the original cause was infrastructure.
Report the remaining uncertainty.

## Find high-value waste

Look for these patterns, in this order:

1. repeated repair/review/CI cycles caused by a missing sibling boundary or a
   focused test that bypasses the real entrypoint;
2. expensive browser/artifact checks that could be preceded by deterministic
   local or source-only validation;
3. consumers occupying runners while polling for a producer or aggregate;
4. repeated builds where an immutable artifact could be reused safely;
5. overlapping test inventories, setup, dependency installs, or classifiers;
6. redundant review requests, stale evidence reads, unsupported CLI options,
   and oversized logs that cause rework.

Do not call a check redundant merely because its name resembles another check.
Compare its input, authority, side effects, and assertion boundary. Preserve
browser/PWA, provider, immutable-artifact, review, and post-merge checks when
they cover contracts that local tests cannot exercise.

## Recommend changes safely

For every recommendation, state the current evidence, expected saving,
quality risk, implementation boundary, and how to measure the result. Separate
quick operational improvements (snapshot queries, exact log selection, safe
body-file usage) from workflow architecture changes (artifact handoff,
dependency graph, check splitting) and test-boundary changes.

Do not recommend unbounded retries, timeout increases, weakened assertions,
removal of aggregate gates, or treating skipped/pending checks as success.
Do not propose a workflow change solely because one intermittent run failed.
Do not turn the report into a second finding ledger or begin a new Session or
feature scope.

## Tool and API choice

- Use local Git for ancestry, exact diffs, changed paths, and input identity.
- Use one GraphQL snapshot for PR metadata, reviews, ordinary comments, review
  threads, resolution, and reactions; paginate when the result can exceed one
  page.
- Use REST for workflow runs filtered by head SHA, attempt-specific jobs, failed
  job logs, artifact metadata, and mutations when a user explicitly authorizes
  them.
- Use the CLI only after checking the installed version/help for the needed
  fields. If a high-level command rejects a field or reads a deprecated GraphQL
  field, switch to the equivalent REST/GraphQL query and record the fallback.
- Keep command output compact: summarize terminal results and failure context;
  do not repeatedly inject full test logs or old review bodies.

## Report shape

Deliver a concise but evidence-backed report with:

1. measured scope and limits;
2. timeline and critical-path/runner-wait breakdown;
3. confirmed overlap, already-efficient paths, and bottlenecks;
4. prioritized recommendations with expected impact and risks;
5. API/CLI and monitoring improvements;
6. checks that must remain;
7. corrections to any inaccurate progress or CI interpretation;
8. a reusable next-session procedure.

Link to exact workflow runs, job logs, PR comments, and repository files where
possible. Keep implementation proposals separate from observations.
