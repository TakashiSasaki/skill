---
name: ci-bottleneck-investigation
description: Diagnose an ongoing GitHub Actions CI bottleneck with exact-run timings and controlled same-artifact experiments, adding narrow diagnostics or fixes when the task authorizes them. Use for live slow checks, not a completed-session efficiency audit or a general runner-bootstrap redesign.
metadata:
  short-description: Measure and isolate live CI delays
---

# Live CI bottleneck investigation

Use this skill to find what occupies the critical path of an active CI workflow and to test a specific explanation for a long wait. Keep the investigation bound to the user's target repository and worktree. In a multi-worktree repository, identify each independent authority before reading or changing its workflow; preserve its branch and artifact boundaries.

## Establish the measured run

- Record the workflow run ID and attempt, exact head SHA, PR base, job and step names, browser version when relevant, and the identity of the artifact actually consumed. A successful run for an older head is baseline evidence only.
- Use provider timestamps to separate queue time, job occupancy, setup/install, artifact transfer, application build, test execution, and aggregate gates. Identify the workflow's critical path; do not add parallel job durations as wall time.
- Rank steps by elapsed time, then look inside expensive steps for test-case or operation timing. A broad `check` step cannot tell whether browser startup, network, fixture setup, a wait condition, or assertions dominate.
- Distinguish repeated work from distinct coverage by comparing inputs, authority, assertions, and artifacts. Keep browser/PWA or cross-authority checks that cover a separate contract.

## Isolate the delay

Prefer the exact CI artifact for local reproduction. Label differences in browser version, runner image, dependencies, or rebuilt output; do not call a different build an exact reproduction. When a checker has no useful inner timings, add bounded phase/event records and partial failure evidence within the authorized change surface. Include started, fulfilled, rejected, and timeout outcomes for a long asynchronous operation. Measure instrumentation overhead when it could affect the conclusion.

Use one-variable comparisons to test the leading hypothesis. Preserve the acceptance assertions, and avoid turning an experimental bypass into the permanent check. A fixed sleep can demonstrate a race but is weaker than an observable settlement condition. Prefer a local comparison before consuming another full CI run when the same artifact and a suitable browser are available. Recheck the final candidate on an exact-head CI run with the actual runner browser.

For Service Worker update or `controllerchange` delays, read [Service Worker update diagnosis](references/service-worker-update.md). Do not infer that a round five-minute delay proves script caching or an unresolved JavaScript promise.

## Change and report

When the user authorizes code changes, implement the narrowest diagnostic or repair that the experiment supports. Keep test-only probes out of published assets unless runtime behavior itself needs repair. Run the repository's applicable preflight and focused validation, then inspect the new head's run, steps, artifact evidence, and worktree diff. Do not start a redundant run while the exact-head run is active.

Report baseline and candidate run links, exact heads, comparable step and end-to-end times, where the saved time came from, checks that still passed, remaining large steps, and limitations. Separate observed events from inferences about browser or runner internals. A workflow that runs fewer checks is not a measured speedup of the same acceptance scope.
