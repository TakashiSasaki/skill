# Reusable Session Patterns

Use these patterns when they fit the repository. They are evidence shapes,
not mandatory gates for every task.

## Exact-head evidence table

For each PR or authority, capture:

PR | base SHA | head SHA | state | changed files | applicable checks | run/attempt | review result | unresolved threads

For each check, retain its workflow, job, step, conclusion, and exact commit.
An aggregate success without the required check identity is incomplete. A
skipped check is accepted only when the repository classifier explains why it
was not applicable.

## Boundary matrix for projection or publication findings

When a projection allows or rejects records, make the neighboring cases
explicit before changing code. A common matrix is:

| input | expected result |
|---|---|
| required source/document | included; omission fails |
| optional source exists | included; omission fails |
| optional source absent | omission may be allowed |
| generated document | required unless its producer contract says otherwise |
| unexpected document or route | reject |
| generated translation alias | allow only with canonical target and real output |

Then test the real workflow entrypoint, not only the lowest helper. A helper
unit test can pass while the CLI loader, provider catalog, generated artifact,
or browser job fails before reaching that helper.

## Local-first ordering

Put deterministic checks before expensive browser/PWA or remote qualification:

focused regression -> real entrypoint fixture -> source-ready preflight -> artifact build -> browser/PWA -> external aggregate

The exact names vary. Preserve remote checks for browser timing, service
workers, provider checkouts, immutable artifact transport, GitHub APIs, and
deployment. The local profile should prove that each cheap CI check is reached
and intentionally omit only the expensive boundary.

## Artifact reuse and waiting

Count a consumer as a repeated build only after inspecting its steps. A job may
spend minutes checking and downloading an existing artifact while its build
steps are skipped. This is still runner occupancy and critical-path delay, but
it is not duplicate compilation.

For safe reuse, bind the artifact to the same Site/provider/configuration
identity, successful producer job, run and head, immutable digest and
provenance, and producer time window. A retry must not accidentally select an
artifact from an older attempt. If a consumer polls for a producer, compare
the latency and runner occupancy against passing producer metadata through an
orchestration dependency.

## Attempt-aware browser failure

On a browser/PWA failure, inspect:

1. failed run and run_attempt;
2. failed job and step;
3. steps before and after the failure;
4. artifact and provider input identity;
5. retry result on the same head and artifact, if one is authorized.

Do not say that a later audience/runtime check passed when an earlier PWA step
caused it to be skipped. A retry showing the step succeeded proves only that
the failure did not reproduce. For service-worker activation, collect
controller, installing/waiting/active versions, update and controller-change
events, console/page errors, and request timing before increasing a timeout.

## Review reconciliation

Review completion is a separate clock from CI. Inspect the trigger, attention
reaction, ordinary result comment, submitted review, inline comments, thread
resolution, and reactions. Bind the result to the reviewed SHA and scope.

When a head changes, retain the old review as historical evidence and request
only the smallest new review allowed by policy. Do not repeat a whole-stack
review for a bounded member repair. Do not treat reviews = 0, an attention
reaction, or a green aggregate as a clean review.

## API/CLI fallback pattern

Before a long observation, check the installed CLI's supported JSON fields.
Use a compact REST/GraphQL fallback when a convenience command is missing a
field or hits a deprecated schema field. For example, use a PR status rollup
for check summaries, REST workflow-run/job endpoints for attempt-specific
failure evidence, and GraphQL for review-thread/reaction surfaces.

Pass multiline PR bodies through a file or structured request. Avoid shell
interpolation of backticks, $() or literal escape sequences. Check mutation
responses and re-fetch the target state; an API error is not evidence that a
mutation happened.

## Timing report

Include:

- session wall time;
- per-stage critical path;
- queue/setup/install/test/browser/review wait/retry time;
- runner occupancy caused by polling or duplicated setup;
- parallelism and artifact reuse rate;
- structural improvements versus measured improvements;
- comparison limitations.

Never add parallel workflow durations together. Never claim a percentage from
runs whose responsibilities or acceptance scope changed.
