---
name: trusted-review-site-adoption
description: Adopt reviewed trusted-review execution from an independent Policy authority into Site, prove exact source provenance, qualify the default-branch workflow, and obtain exact-head GitHub review. Use for this cross-authority adoption; not routine Site CI or publication changes.
metadata:
  short-description: Adopt and qualify trusted review in Site
---

# Trusted-review Site adoption

Use this skill when a repository needs to carry a reviewed trusted-review
workflow from its Policy authority into an independently versioned Site
authority, then establish the Site candidate through validation, CI, and
independent review. Keep provider-neutral review semantics in Policy; Site owns
the default-branch execution entrypoint and its adopted execution material.

## Establish current authority

- Read workspace and project instructions. Identify the Policy, Site, and any
  other relevant authority worktrees before running commands. Synchronize the
  core worktrees through the repository's established sync procedure and record
  their actual branch, head, and cleanliness.
- Verify the live repository identity, default branch, open Site PRs, workflow
  and CI definitions, publication/deployment state, maintainer routing, and
  review/landing procedures. Treat SHAs and status in a prompt or earlier
  conversation as leads until verified.
- Refresh Policy first. Verify that the requested reviewed source commit and
  tree still identify the intended source. If a reviewed successor applies,
  disclose the identity change and its reason; never silently retarget
  provenance.
- Resolve the applicable maintainer procedure, review-scope planner, shared
  merge gate, and Site adoption/acceptance rules by immutable Git object
  identity. Fail closed when required authority cannot be established. Use
  `immutable-source-closure` for detailed Git object and manifest checks when
  available.

## Preserve authority separation and prove the closure

- Keep Policy and Site histories independent. Do not merge, rebase, cherry-pick,
  or base a Site PR on Policy commits. Use a normal Site-history branch based
  on the live Site authority.
- Start from the requested Policy workflow entrypoint and trace its actual
  repository-relative execution path: imported modules, actions, schemas,
  locks, bootstrap inputs, runtime configuration, and invoked tools. Include
  generated or distributed source only when the workflow executes it.
- Prefer the repository's established deterministic source-projection
  mechanism. Do not copy a guessed set of similarly named files. Bind the
  source repository and authority, exact commit/tree, every source path and
  blob/tree identity, Site destination, and adoption/verifier procedure.
  Every transformation must name its procedure/version and bind input and
  output digests. Verify Site bytes against that record.
- Keep semantic policy owned by Policy. A finding in immutable Policy runtime
  code must be repaired in that authority or handled through a specifically
  authorized, deterministic, independently reviewed transformation. Do not
  silently create a competing Site implementation to make adoption pass.

## Qualify the trusted execution boundary

Review the workflow and every invoked tool in the Site context:

- Bind dispatch to the live repository identity, Site default-branch context,
  and trusted workflow revision. Check event type, source SHA/ref claims, run
  attempt handling, and actor identity.
- Authenticate the target PR through the provider API. Require the target base
  ref dictated by the review contract. Do not execute or import proposed-head
  code in the trusted workflow.
- Recheck the complete freeze/build path for package-index resolution,
  isolated build backends, caches, subprocesses, and code that runs before
  trust material is frozen. Pin executable dependency artifacts by immutable
  digest where required. A privileged job that can obtain OIDC, attestations,
  or package-write tokens must not execute an unconstrained build dependency.
- Set explicit workflow/job permissions from the steps that actually need
  them. Keep review transport separate from semantic review; do not add
  `pull-requests: write` unless the workflow submits review results.
- Recheck writable aliases, portable handoff identity, protected views,
  hydration on a fresh runner, authenticated base identity, strict evidence
  schemas, backing locators, immutable run-attempt identity, and duplicate
  digest attestations. Confirm final fixes from the selected Policy source,
  including any later scratch/container execution repair.
- Preserve unrelated Site publication selection, Integration adoption, Pages
  deployment, UI/audience behavior, and Progressive Discovery state.

If the trusted source itself contains a build or runtime blocker, report the
exact execution path and stop before merge or production dispatch. A Site-only
workaround is acceptable only when the current adoption authority explicitly
permits that transformation and the result has its own exact provenance and
independent review.

## Validate, open PRs, and acquire review

- Prove adopted-byte equality/projection, dependency closure, workflow syntax
  and local-action closure, schema loading, script compilation/import, trust
  conditions, proposed-head isolation, and least privilege. Run focused Site
  checks and the full validation required by current Site authority. Record
  exact commands, exact head, counts, results, and any limits.
- Open the Site PR or minimal useful stack only when the task authorizes GitHub
  mutation. Record each member's Site base/head, changed paths, Policy source,
  dependency, and purpose. Refresh the base and requalify if Site advances.
- Observe CI for the exact current head. Diagnose zero-job workflow records
  separately from commit checks. Repair in-scope failures with ordinary
  commits, then rerun invalidated validation and CI evidence.
- After the candidate is stable, invoke the immutable review-scope planner
  with base/head, topology, source closure, trust impact, validation, CI,
  previous finding families, and existing review state. Follow its selected
  scope.
- If the task authorizes a GitHub review request, bind the request to the exact
  Site base/head and Policy source. For stacks, include order, every member's
  base/head, final tip, cumulative scope, review procedure, and reviewer
  independence. Require a GitHub-submitted result with explicit completion
  status and coverage.
- Confirm the request exists and the reviewer has acknowledged it (for the
  Codex GitHub flow, the provider-owned `👀` reaction or documented equivalent).
  A submitted request or reaction does not prove completion. Reconcile formal
  reviews, ordinary comments, inline threads, reactions, and completion signals.
  `codex-review-reconciliation` provides the detailed procedure when available.
- Bind every finding and result to the exact reviewed head. Repair actionable
  findings within scope, rerun affected evidence, and request/reconcile review
  for the changed candidate. Preserve open findings when they remain blockers.

## Stop at the authorization boundary

PR creation, review comments, Site merge, and production dispatch are separate
external actions. Perform each only when the current task explicitly
authorizes it. In the common preparation task, stop after exact-head review
request/result and hand off without merging, enabling auto-merge, dispatching
the workflow, or writing GHCR state. A clean review is not merge authorization;
Site merge authorization is not production-dispatch authorization.

Production qualification requires the Site workflow on the default branch and
a separately authorized `workflow_dispatch` by a maintainer distinct from the
target PR author. Verify live GitHub API observation, OIDC identity, artifact
attestations, GHCR digest and protected-view hydration, and the final handoff
from production evidence before claiming qualification. Inspect GHCR's
first-push/package-link behavior and exact repository write access before the
authorized run; do not create or mutate the package during adoption work.

## Report

Report the selected Policy revision/tree and reviewed provenance; Site PR
topology; adopted paths and source bindings; focused/full validation; exact-head
CI; planner decision; review request and acknowledgement; reviewer/result IDs,
findings, and unresolved threads; merge/dispatch/deployment status; exact
operator prerequisites; publication and Progressive Discovery status; and
start/end time when requested. Keep workflow presence, deployment
qualification, and production handoff readiness as separate claims.

Use these preparation outcomes where applicable:

- `SITE_ADOPTION_REVIEW_REQUESTED` — the exact-head request is confirmed active
  and no completed blocking result has superseded the pending state.
- `SITE_ADOPTION_BLOCKED` — a blocking finding or unresolved source,
  provenance, CI, or authority issue prevents safe handoff for landing.
- `SITE_ADOPTION_REVIEW_COMPLETE_AWAITING_MERGE_AUTHORIZATION` — independent
  exact-head review is complete without blocking findings; Site merge is still
  unauthorized or not yet performed.
