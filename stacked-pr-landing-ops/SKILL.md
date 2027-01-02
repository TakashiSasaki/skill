---
name: stacked-pr-landing-ops
description: Procedures and runbooks for safely rehearsing, retargeting, and landing linear multi-PR Git stacks with exact-head CI reacquisition and adoption separation.
---

# Stacked PR Landing & Evidence Reacquisition Operations

Use this skill when auditing, rehearsing, retargeting, or landing a chain of stacked pull requests without remote drift or broken CI contracts.

## 1. Core Principles & Invariants

1. **Zero Premature Remote Mutation**:
   - Rehearse the entire bottom-up merge sequence locally in a throwaway detached worktree before modifying remote PRs.
   - Never merge, close, or retarget remote PRs during rehearsal.
2. **Bit-for-Bit Tree Equivalence**:
   - The synthetic post-merge tree of the full stack must be identical to the top candidate's tree (`git diff <synthetic_merge_head> <top_candidate_head>` must be empty).
3. **Evidence Invalidation on Base Movement**:
   - Merging PR N into base branch and retargeting PR N+1 cancels in-flight/prior GitHub Actions check runs.
   - Retargeted PRs must reacquire exact-head CI on the new base before merge. Do not attempt batch fast-forward merges without provider check synchronization.
4. **Adoption Stage Separation**:
   - Separate maintainer skill source adoption (`source.json`) from toolchain self-host adoption (`.agent-policy.yml`).
   - Skill source references can point to the landed head immediately; toolchain pins require a formal release.
5. **Dynamic Loader Safety**:
   - For tools and data structures executed in isolated execution environments (e.g. via `importlib.util.spec_from_file_location` without ambient `sys.modules` registration), prefer `typing.NamedTuple` over `@dataclass` when `from __future__ import annotations` is used, preventing `AttributeError: 'NoneType' object has no attribute '__dict__'` in Python 3.12+.
6. **Automated Review Quota Fallback Protocol**:
   - When automated code review quota is exhausted (`unavailable_due_quota`), do not wait for, request, or claim automated review.
   - The user authorizes replacing that gate with an exact-head qualification packet:
     a. **Scope Audit**: Verify diff is strictly confined to intended files and contracts.
     b. **Requirement-to-Evidence Audit**: Verify every requirement is backed by concrete runtime or test evidence.
     c. **Negative Mutation Tests**: Verify checkers reject corrupted, missing, or falsified inputs.
     d. **Deterministic Preflight**: Run local fast test and lint suites (`run_policy_preflight.py fast`).
     e. **Exact-Head CI**: Verify 100% green checks on the exact PR commit head before merge.
7. **Canonical Base Sync & Ephemeral Worktree Pruning**:
   - Immediately after merging PR $N$ into the base branch, synchronize the primary worktree:
     ```bash
     git -C <workspace>/<base> fetch origin --prune
     git -C <workspace>/<base> pull --ff-only origin <base>
     ```
   - Delete ephemeral feature worktrees and prune metadata before creating the next branch:
     ```bash
     git worktree remove --force /tmp/<ephemeral-worktree>
     git worktree prune
     ```
8. **Capability Gating & Empirical Stopping Invariant**:
   - When executing empirical evaluations with coding agents, model trials must be strictly gated on verified environment capabilities.
   - If capability qualification fails (`NOT_QUALIFIED`), honor the predeclared stopping rule: execute **0 model trials** and preserve trial budget.
   - Mark unobserved metrics as `UNAVAILABLE` and classify outcome as `NOT_ESTABLISHED`. Never estimate or synthesize trial tokens or cost data.
9. **Draft-to-Ready Stack Submission Invariant**:
   - When authoring stacked PRs under independent review gates, always create the implementation PR as a Draft (`gh pr create --draft ...`) to prevent premature reviewer pings while local multi-runtime matrix and packaging verifications execute.
   - Once author verification is complete, artifacts are frozen and committed, and the PR is ready for review, convert the PR to open for review using `gh pr ready <pr-number>`.
   - Never merge, rebase, or retarget prior stack branches while a downstream child PR is under review.
10. **Test Runner Umask Hygiene & Fenced Facade Invariant**:
   - **Umask Invariant**: Test runner scripts executing across `/tmp` workspaces must explicitly enforce `os.umask(0o022)` to avoid permission-checking failures (`st_mode & 0o022 == 0`) when the ambient shell umask is `0002`.
   - **Fenced Facade Trace Preservation**: Facades fronting stage-fenced features must evaluate fence status and raise stage refusal exceptions before entering transaction/recovery-management blocks (`_stored` context managers). This avoids false corruption markers and preserves exact stack-trace frame parity against baseline failure comparisons.
11. **Independent Review Delivery via Stacked Draft PR**:
   - Independent review results must never remain solely in chat conversations or unpushed local worktrees.
   - All independent verification deliverables (`REPORT.md`, `README.md`, `summary.json`, `findings.json`, `failure-classification.json`, `blob-comparison.json`, `sdist-input-scope.json`, `artifact-index.json`, `artifacts.json`, `publication-binding.json`, and `independent-evidence.zip`) must be staged strictly under `docs/implementation/evidence/<phase>/independent/`.
   - Push the dedicated review branch (`review/...`) to remote and submit a stacked Draft Pull Request (`gh pr create --draft --base <impl-branch> --head <review-branch>`) targeting the implementation PR.
12. **Git HTTPS Large Blob PostBuffer & Safe CLI Inspection Invariant**:
   - **Large Evidence PostBuffer**: When pushing commits containing binary evidence archives (`*.zip`, often > 1 MB) over HTTPS, `git push` may fail with `unable to rewind rpc post data` / `curl 65 seek callback`. Always run `git config http.postBuffer 524288000` (500MB) before pushing large bundles.
   - **Safe `gh pr view` Inspection**: Avoid calling bare `gh pr view <pr-number>` without `--json`, as the default query requests deprecated `projectCards` and exits with code 1. Always specify `--json url,title,state,isDraft,baseRefName,headRefName`.
13. **GitHub Independent Review Triggering & Directive Protocol (`@codex review`)**:
   - **Independent Review Gate Activation**: In repositories integrated with GitHub review connectors (such as OpenAI Codex / `chatgpt-codex-connector`), author verification alone is insufficient for landing. When an implementation or author-correction PR is published, author verification and evidence are committed, and non-Author independent review has not yet started, trigger an independent review by posting a comment with `@codex review` (or `@codex security review`) via `gh pr comment`.
   - **Structured Review Directives**: Do not post a bare trigger command. Always include structured, high-priority review directives (重点レビュー指示) explicitly detailing:
     a. Exact defect/vulnerability identifiers and target methods under test.
     b. Counterexample cohorts and expected capacity/budget bounds.
     c. Security boundaries, authorization policies, and fail-closed behaviors.
     d. Packaging, sdist contract, and bit-for-bit wheel reproducibility verification.
     e. Explicit evidence artifact directories and Git blob SHA-256 bindings.
   - **Codex Review Lifecycle & Status Monitoring**:
     - *Acknowledgment*: Review connector adds an `EYES` (👀) reaction to the comment.
     - *In-flight Tracking*: Review connector posts/updates a summary comment with `<!-- codex-pull-request-review-summary -->` showing `🔄 Running`.
     - *Completion & Verdict*: Connector posts inline review findings if issues are found, or reacts with `THUMBS_UP` (👍) once all reviews finish with no findings.
     - *Safe Inspection*: Monitor progress safely using `gh pr view <pr-number> --json comments,reviews,statusCheckRollup`.
14. **Pytest Rootdir & Configuration Scoping in Multi-Worktree Repositories**:
    - **Collection Storm Failure**: In bare-repository multi-worktree workspaces (e.g. `<repo>/.bare/` with peer linked worktrees like `main/`, `feat/...`, `fix/...`), executing unadorned `pytest` or `python -m pytest <test>` from within a worktree causes rootdir discovery to climb to the parent workspace directory, collecting thousands of tests across unrelated branches and producing false collection errors.
    - **Explicit Scoping Invariant**: Always execute pytest with the worktree's specific virtual environment Python and explicitly bind both the config file and test path:
      ```bash
      <worktree>/.venv/bin/python -m pytest -c <worktree>/pyproject.toml <worktree>/path/to/test.py
      ```
15. **ADR 0031 Catalog Table Invariants & Provider Intake Grant Completeness**:
    - **Table Disjointness**:
      - `core.sqlite3` manages the authoritative Git catalog and stores repositories in table `repositories` (`repository_uuidv4`, `configuration_json`).
      - `context.sqlite3` manages provider metadata and stores repository configuration in table `repository_context` (`repository_uuidv4`, `configuration_json`), mapping claims in `resource_repository_relations`, and relations in `resource_relations`. Direct queries for `repositories` on `context.sqlite3` fail with `no such table: repositories`.
    - **Provider Intake Grant Completeness**: When admitting provider issue intake batches linked to repositories (`{"id": ..., "repository": {"id": ...}}`), local receiver grants (`DependencySet`) must explicitly include *both* the issue's `ResourceKey` and the repository's `ResourceKey` (`ResourceKey.from_native(service, "repository", <id>)`). Omitting the repository resource key triggers immediate `AdmissionRefused("PERMISSION_DENIED")`.
16. **Outside-Checkout Wheel Distribution Verification Protocol**:
    - When validating wheel and sdist integrity (`scripts/verify_access_distribution.py`), execute the verification script using the locked worktree virtual environment.
    - The script builds direct and sdist-derived wheels via `hatchling`, asserts byte-for-byte wheel hash equivalence, installs them into temporary virtual environments outside the checkout, and tests native SQLite loading without runtime overrides, ensuring zero runtime dependency leakage (e.g. `httpx`).
17. **Rollup Integration PR Garbage Collection & Dangling PR Closure Invariant**:
    - In repositories using Rollup Integration PRs (combining parallel workstreams, review branches, and evidence into a single PR targeting `main`), GitHub does NOT automatically close intermediate stacked PRs whose base was set to an intermediate feature branch.
    - Landing an integration milestone into `main` requires immediate execution of the **Post-Landing PR Reconciliation Runbook** (Section 6) to audit all open PRs, classify them against `main` ancestry (`git merge-base --is-ancestor <head_sha> main`), and batch-close landed/superseded branches with descriptive justification comments.
    - Never leave intermediate or superseded stacked PRs dangling open post-merge.

---

## 2. Local Rehearsal Runbook

### Step 1: Create Disposable Worktree
```bash
git worktree add --detach /tmp/landing-rehearsal <canonical-base-head>
```

### Step 2: Simulate Bottom-Up Merges
For each PR $1 \dots N$ in stack order:
```bash
# Verify merge base matches previous synthetic HEAD
git merge-base HEAD <pr_head_sha>

# Merge without fast-forward to simulate PR merge commit
git merge --no-ff -m "Merge pull request #<number> from <branch>" <pr_head_sha>

# Verify resulting tree matches the candidate PR tree
git rev-parse HEAD^{tree}
git rev-parse <pr_head_sha>^{tree}
```

### Step 3: Validate Cumulative Tree & Fast Preflight
```bash
# Compare final synthetic tree with top PR candidate
git diff HEAD <top_pr_head_sha>

# Run repository fast preflight on synthetic landed commit
python3 scripts/run_policy_preflight.py fast
```

### Step 4: Clean Up Rehearsal Worktree
```bash
git worktree remove /tmp/landing-rehearsal && git worktree prune
```

---

## 3. Real Landing Execution Protocol

When landing is authorized by a human:
1. **Merge Bottom PR (PR 1)** into canonical base via GitHub (`gh pr merge 1 --merge`).
2. **Retarget Next PR (PR 2)** to canonical base (`gh pr edit 2 --base <canonical-base>`).
   - *GraphQL Deprecation Fallback*: If `gh pr edit` fails due to deprecated GraphQL fields (e.g. `projectCards`), update via the GitHub REST API:
     ```bash
     gh api -X PATCH repos/:owner/:repo/pulls/2 -f base=<canonical-base>
     ```
3. **Await Fresh CI Reacquisition**: Monitor `gh pr checks 2` until all checks pass.
4. **Verify Mergeability**: Confirm `mergeable == "MERGEABLE"` and merge PR 2.
5. **Repeat** sequentially through the top PR.
6. **Synchronize Base & Prune Worktrees**: After all PRs are landed, fast-forward pull the base branch in the canonical worktree and prune all ephemeral worktrees.

---

## 4. Post-Landing Adoption Separation (B1 Pattern)

1. **Stage 1 (Skill Adoption - B1a)**:
   - Derive source closure dynamically from `SKILL.md` using `required_source_closure_paths()`.
   - Update `.agents/skills/<name>/source.json` to the newly landed commit SHA.
   - Verify with `verify_trusted_source_reference()` and run clean-consumer tests.
2. **Stage 2 (Toolchain Self-Host - B1b)**:
   - Keep `.agent-policy.yml` pinned to the released toolchain until the release workflow publishes the new distribution.

---

## 5. GitHub Independent Review Triggering Runbook (`@codex review`)

### Step 1: Verify PR Readiness & Clean Check State
Confirm that Author verification, regression tests, and evidence artifacts are committed and pushed to the PR branch:
```bash
gh pr view <pr-number> --json headRefOid,state,isDraft,statusCheckRollup
```

### Step 2: Post Review Request with Structured Directives
Use `gh pr comment` to request independent review with focused investigation areas:
```bash
gh pr comment <pr-number> --body "@codex review

Please perform an independent review of this Author correction PR targeting \`<target-branch>\`.

### Focus Areas for Review:
1. **Defect Resolution & Bound Enforcement**:
   - Verify that [specific method/class] strictly bounds resource usage before allocation.
2. **Counterexample Elimination**:
   - Verify against independent test cases [Cases 1..N] that failure conditions no longer trigger.
3. **Security Boundaries & Invariants**:
   - Verify fail-closed behavior on missing authorization or invalid wire identifiers.
4. **Packaging & Wheel Reproducibility**:
   - Verify sdist contract compliance and bit-for-bit identical wheel reproduction.
5. **Evidence Integrity**:
   - Verify complete-byte SHA-256 digests in \`docs/implementation/evidence/<phase>/\`."
```

### Step 3: Monitor Review Lifecycle
Verify that the review bot acknowledges the request:
```bash
# Check for 👀 reaction and "Running" summary table
gh pr view <pr-number> --json comments
```
Await completion. If findings are reported, reproduce them independently on the branch, implement fixes, update regression suites, and re-trigger review.

---

## 6. Rollup Integration Landing & Post-Landing PR Reconciliation Runbook

Use this runbook when an integration milestone combines multiple parallel feature and review branches into a unified candidate PR targeting `main` (e.g. PR #175, PR #178).

### Step 1: Land Top-Level Integration PR
1. Fast-forward or merge the non-Author independent review evidence commit into the integration branch.
2. Confirm 100% green CI checks on the exact final head commit:
   ```bash
   gh pr checks <integration-pr-number>
   ```
3. Merge the integration PR via GitHub:
   ```bash
   gh pr merge <integration-pr-number> --merge \
     --subject "Merge PR #<num>: reviewed <phase> integration" \
     --body "<structured summary of features, resolved failures, and review status>"
   ```
4. Synchronize the canonical `main` worktree:
   ```bash
   git -C <workspace>/main fetch github --prune
   git -C <workspace>/main pull --ff-only github main
   ```

### Step 2: Audit All Open PRs Against `main`
Inspect all open PRs and determine their relationship to `main`:
```python
import json, subprocess

prs = json.loads(subprocess.check_output(["gh", "pr", "list", "--state", "open", "--limit", "100", "--json", "number,title,headRefName,baseRefName"]))
bare_git = ["git", "--git-dir=<path-to-bare-repo>"]
main_sha = subprocess.check_output([*bare_git, "rev-parse", "main"]).decode().strip()

in_main, superseded, active = [], [], []
for pr in prs:
    num, head = pr["number"], pr["headRefName"]
    try:
        head_sha = subprocess.check_output([*bare_git, "rev-parse", f"github/{head}"]).decode().strip()
        is_ancestor = subprocess.run([*bare_git, "merge-base", "--is-ancestor", head_sha, main_sha]).returncode == 0
        if is_ancestor:
            in_main.append(num)
        else:
            superseded.append(num)
    except Exception:
        active.append(num)
```

### Step 3: Batch-Close Landed and Superseded PRs
1. **Landed Ancestors (Already in `main`)**:
   ```bash
   gh pr close <num> --comment "Closed: This change was already integrated and landed on main via PR #<integration-pr> (commit <main_sha>)."
   ```
2. **Superseded / Intermediate Trials**:
   ```bash
   gh pr close <num> --comment "Closed: Superseded by subsequent integration milestone (PR #<integration-pr>)."
   ```
3. **Verify Zero Dangling Open PRs**:
   ```bash
   gh pr list --state open
   ```

