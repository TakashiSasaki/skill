---
name: pre-review-local-validation
description: Qualify code changes locally before requesting external review or merging, with exact-head applicability and boundary-focused regression coverage.
---

# Pre-review local validation

Use this skill when a change will be sent for code review, used to support a merge decision, or handed to another agent for acceptance.

## Required outcome

Before requesting review or merging, establish that the current exact candidate has passed the smallest meaningful local validation tier and that any remaining failure is explicitly classified rather than silently ignored.

## Workflow

1. Identify the exact worktree, branch, candidate head, base, and dependency heads. Read the applicable repository and authority instructions and use their canonical validation entry point.
2. Add or verify regression coverage at the semantic boundary of the risk. Test the negative/fail-closed case, not only a happy-path or rendered-text snapshot. For binding or provenance changes, use fixtures whose claimed metadata can disagree with the actual candidate content.
3. Maintain this local test ladder before review:
   - syntax/import/compile checks for changed modules;
   - changed-file unit tests;
   - focused adjacent-contract tests for observers, normalizers, planners, gates, transports, renderers, and publication adapters as applicable;
   - deterministic edge and failure tests for stale/partial/malformed input, binding disagreement, concurrency, duplicate publication, lost responses, and side-effect-free preview;
   - the repository's canonical preflight, including its required lint and focused-test tier;
   - the full local suite when the change is cross-cutting, changes a shared contract, or the authority requires it.
4. When the repository supports coverage measurement, inspect changed-line or changed-branch coverage and investigate newly untested decision branches. Do not use a numeric coverage threshold or snapshot count as a substitute for semantic cases; every fixed review finding and production regression should add a deterministic regression at the failing boundary.
5. Prefer local fakes/fixtures for remote behavior. Assert both the intended result and the absence of unintended writes/retries; keep tests independent of optional remote refs, wall-clock timestamps, network access, and live review systems.
6. Record each result with the exact head/base and applicable dependency or toolchain revisions. A result from an earlier head, another worktree, or a different base is not current evidence.
7. Re-run the applicable checks after every source change, restack, retarget, or candidate/base movement. Do not request a new review until the final candidate has been requalified.

## Review-readiness guard

Do not request external review or merge while required focused tests, compile/lint, or canonical preflight are failing or incomplete, unless the repository's owner explicitly permits the exception and the exception is reported. Distinguish an environment/shared-baseline failure from a change failure, but never turn either into a pass.

For changes involving dynamic state, explicitly test stale evidence, changed bindings, incomplete retrieval, concurrent edits, duplicate publication, and ambiguous remote results when those paths are in scope. Confirm that timestamps or other observation-only changes do not create needless semantic churn.

## Coverage maintenance rule

Treat review feedback as a signal to improve the local suite, not as a reason to add only a narrowly matching assertion. For each valid finding, capture the causal invariant, a minimal deterministic reproducer, the fail-closed behavior, and the neighboring success case. Keep the regression in the smallest authority-owned test layer that can fail for the original reason, and include it in the canonical preflight when practical. Before the next review, run the new regression together with the relevant focused suite and confirm it would fail against the pre-fix implementation when that can be demonstrated safely.

The skill does not authorize remote writes, review requests, merges, adoption, release, or deployment. It only establishes the local validation and evidence needed before those actions.
