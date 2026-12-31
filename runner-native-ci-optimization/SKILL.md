---
name: runner-native-ci-optimization
description: Optimize active GitHub Actions workflows to use the GitHub-hosted Ubuntu runner's existing runtimes and tools while preserving semantic coverage, dependency isolation, browser behavior, and stacked-PR topology. Use for repository-wide or authority-scoped CI bootstrap reduction; do not use for ordinary workflow edits, merge-only landing, or unrelated runtime architecture changes.
---

# Runner-native CI optimization

Use this skill when the goal is to remove redundant CI environment provisioning without weakening what the repository tests. It is an implementation workflow, not merely an inventory or performance report.

## Scope and safety

- Read the repository and worktree instructions first. Identify the canonical authority branches, active stacked descendants, reusable workflow callers, and the exact worktree for each mutation.
- Refresh remote state before making decisions. Record canonical starting heads, active PR bases and heads, check state, and review state; never treat prompt-provided SHAs or an earlier observation as current evidence.
- Preserve independent authority histories. Build stacks within an authority, but never merge, rebase, or cherry-pick one authority's history into another merely to simplify CI work.
- Limit the target to canonical authorities, active descendants expected to land, and workflows they invoke. Do not rewrite abandoned or stale historical branches.
- Do not merge, auto-merge, deploy, change branch protection, or modify release/provider locks unless the user separately authorizes that action.

## Establish a baseline before editing

Inventory active workflow YAML, reusable workflows, scripts, tests, and documentation. Search with `rg` for at least:

`windows-`, `runs-on`, `strategy`, `matrix`, `actions/setup-python`, `python-version`, `venv`, `actions/setup-node`, `node-version`, `bun`, `bunx`, `setup-bun`, `playwright install`, `ms-playwright`, `prepare_chromedriver`, `CHROMEWEBDRIVER`, and `chromium.launch(`.

Classify every match as one of:

- environment compatibility coverage;
- semantic qualification that must remain;
- dependency/package isolation;
- browser/controller behavior;
- managed or contract-shaped input;
- stale or out-of-scope history.

Use recent Actions runs when available to record bootstrap versus test cost: job start to first validation, setup actions, venv creation, dependency installation, browser/driver acquisition, cache restore/save, total runner time, and critical-path wall time. If the API does not expose step timing, report that limitation and use reliable evidence such as matrix count, skipped compatibility jobs, removed downloads, and comparable job durations. Never claim a precise speedup from incomparable runs.

## Apply runner-native changes

Prefer the Ubuntu runner's existing `python3`, Node/npm/npx, Chrome/Chromium, and ChromeDriver.

- Remove Python and Node setup actions, version fields, version matrices, and CI-only version managers when the runner tool satisfies the same contract. Do not replace them with pyenv, another runtime manager, or a selected minor version.
- Remove Bun setup and active Bun commands. Express equivalent repository operations with runner Node/npm/npx only when the operation is genuinely equivalent; do not rewrite unrelated application architecture.
- Collapse OS/runtime compatibility matrices only after mapping each semantic check to its surviving canonical path. Remove compatibility labels/classifiers that only request redundant environments, but preserve runtime, packaging, release-state, trusted-review, and provider qualification semantics.
- Remove a venv only when it is habitual bootstrap. Keep it when isolation itself is under test, system Python cannot safely accept the dependency, or a locked package-installation boundary is the behavior being qualified. Add a short rationale near retained CI venvs.

### Browser-specific decisions

- Keep Playwright when tests depend on Playwright; do not migrate to Selenium.
- Inspect the actual launch mode. `chromium.launch(channel="chrome")` or its equivalent uses runner-installed Chrome. Only remove Playwright browser installation/cache after verifying that the existing test semantics use the system browser.
- Plain `chromium.launch()` commonly requires a Playwright-managed binary. Retain and document that exception when it is genuinely required; “zero Playwright installs” is not a blind goal.
- Prefer `command -v chromedriver` and the runner driver when it satisfies the tested contract. Remove custom Chrome-for-Testing or driver acquisition only after verifying the real-browser path.

## Avoid the two bootstrap traps

### User-site packages and isolated Python

GitHub Ubuntu system Python may install packages into the user site when invoked with `python3 -m pip`. `python3 -I` suppresses the user site, so a workflow can install a controller or build tool successfully and then fail to import or locate it. Before adding a venv or reinstalling packages:

1. Identify the interpreter, installation scheme, and command lookup path used by the failing step.
2. Use the same runner Python without `-I` when user-site visibility is part of the intended non-isolated path, or use a real locked venv when isolation is the semantic requirement.
3. Resolve user-installed console scripts through `PATH`, the interpreter's sibling directory, or the appropriate `sysconfig` user-script path; prefer `python3 -m <module>` when supported.
4. Do not weaken a package-isolation test merely to hide an environment mismatch.

### Managed/generated workflow contracts

Some workflows are materialized from Composition or another managed source. After editing a managed workflow, run the repository's validator and update the generated lock/hash through the existing mechanism. Do not hand-edit generated output without refreshing its identity. A contract may require an exact evidence command such as unqualified `python`; distinguish that contract-shaped input from runtime provisioning. Preserve it, document the exception, and use `python3` everywhere else when that is the optimization contract.

## Preserve coverage with cheap regression protection

Before deleting or collapsing a workflow, list the semantic checks it runs and the surviving workflow that executes each one. Add or update tests that parse YAML/structured workflow data where practical. Assertions should cover properties such as:

- active runners are Ubuntu-only;
- no runtime setup action, version field, or OS/Python/Node matrix remains in the optimized scope;
- no Bun CI dependency remains;
- Playwright controller and browser acceptance remain present;
- retained venvs and browser installs have explicit exception reasons.

Prefer semantic inspection over fragile raw substring tests. Do not demand global zero counts for venvs or Playwright browser installs when exceptions are justified.

## Stack, validate, and hand off

- Use logically separated stacked PRs within each authority, for example compatibility simplification followed by remaining bootstrap/browser cleanup. Each PR should state objective, scope, non-goals, base/head relationship, preserved semantic checks, removed bootstrap work, validation, CI evidence, and dependency on earlier PRs.
- Continue non-conflicting successor work while predecessor CI or review is pending, but refresh the exact base/head relationship before each push. Never hide a defect by changing the base or force-pushing a new head without revalidating affected evidence.
- Run the repository's canonical local preflight for each authority, focused workflow-regression tests first, then the broader local gate. If the local container lacks `pip`, `ruff`, pytest plugins, or domain packages, record the exact missing capability and use remote CI as the runner-native evidence; do not install ad hoc dependencies or alter semantic tests solely to make the container pass.
- Query checks for every in-scope PR at its exact current head. Treat skipped jobs as acceptable only when the repository's aggregate gate proves their applicability; pending, cancelled, or missing checks are not green.
- After the final PR of each new independent authority stack exists, request exactly one whole-stack Codex review covering dependency relationships, duplicated/missing changes, bootstrap consistency, semantic coverage, final workflow behavior, test sufficiency, and unnecessary changes. Do not duplicate an unchanged prior stack review.

Maintain a concise ledger with objective/non-goals, starting/current heads, topology, mutation state, local validation, exact-head CI, review state, blockers, next safe action, and stop boundary. The final report must include before/after evidence, justified exceptions, remaining red checks, review URLs/status, and whether tool limits or local environment gaps affected validation.
