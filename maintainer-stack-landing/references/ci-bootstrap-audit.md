# CI bootstrap audit

Use this reference when a landing removes setup actions, version matrices,
browser downloads, toolchain installers, or other CI bootstrap work. The goal is
to prove that startup work was removed without reducing semantic qualification.

## Separate bootstrap from the semantic boundary

- Treat repository-owned setup as removable only when the runner-provided tool
  has the required interface and the workflow still tests the intended runtime.
- Preserve locked virtual environments when they are the dependency-isolation
  boundary, even if runner Python is used elsewhere.
- Preserve controller packages such as the Playwright Python package when tests
  still use Playwright. A controller package is not the browser executable.
- Do not replace a real browser check with a structural check, a mock, or a
  different browser engine merely to make the optimized path pass.

## Distinguish browser acquisition paths

Inspect the actual launch mode rather than inferring it from a workflow name:

- `chromium.launch(channel="chrome")` uses the runner's installed Chrome. A
  `google-chrome --version` check verifies availability; it is not a Chrome-for-
  Testing download.
- Plain `chromium.launch()` normally requires the Playwright-managed browser
  installation. If the workflow retains `playwright install` or a browser
  cache for this path, record it as a separate conditional dependency.
- Removing Chrome-for-Testing metadata/archive downloads and custom driver
  preparation does not justify removing browser acceptance or changing its
  controller semantics.

## Audit active workflows, not only the diff

At the exact candidate head, inspect reusable workflows and their callers for:

- setup actions and version matrices for Python, Node, Bun, or browsers;
- explicit `python-version`, `node-version`, `bun`, or browser archive inputs;
- Playwright install/cache steps and the scripts that invoke them;
- runner inventory checks and dependency-boundary checks;
- conditional classifiers that decide whether a browser/build/PWA lane runs.

Count forbidden bootstrap patterns repository-wide, then classify every
remaining match as either a semantic isolation boundary, a controller
dependency, or an explicitly justified compatibility case. Do not weaken a
semantic check or delete a test just to reach a zero count.

## Handle red checks without scope expansion

For a remaining red installer or toolchain check:

1. Confirm the failure at the current exact head and compare its inputs with the
   optimization diff.
2. Determine whether it is caused by the optimization or by an independent
   release/toolchain alignment mismatch.
3. Check whether the repository's active ruleset makes that check merge-required.
4. If it is independent and non-required, record the exception without calling
   it green, skipping it, changing a release pin, or promoting a release.
5. If it is merge-required, keep that authority blocked while landing unrelated
   authorities; do not bypass protection or make speculative release changes.

## Requalify after a stack base changes

When a successor is retargeted after its predecessor lands, re-run or re-check
base-sensitive classification and bootstrap audits. A changed base can alter
changed-path classification, reusable-workflow inputs, browser/build/PWA
requirements, and the applicability of earlier results even when the successor
head is unchanged. Record which exact-head evidence remained applicable and
which evidence was reacquired.
