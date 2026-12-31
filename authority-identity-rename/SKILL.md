---
name: authority-identity-rename
description: Safely rename an independent Git authority identifier and its branch/ref, with contextual reference classification, generated-projection handling, exact-head validation, and one final Codex review request. Use when a repository has independent authority histories and a branch-backed authority identity; do not use for ordinary terminology or semantic-adoption changes.
---

# Authority Identity Rename

Use this skill for a rename such as an authority identifier and canonical branch changing from `old-name` to `new-name` while preserving the authority's independent history. Treat the user's scope and the repository's local instructions as authoritative; this skill does not authorize downstream adoption, history rewriting, merging authority histories, or unrelated cleanup.

## Refresh before mutation

Identify the target worktree before inspecting or editing. Read the workspace and authority-local `AGENTS.md`, `AUTHORITY.md`, `README.md`, policy files, and any relevant local skills. In a bare-worktree workspace, operate inside the target authority worktree and never infer its branch from the directory name.

Record the coding start time in JST. Refresh GitHub state rather than trusting prompt SHAs or stale remote-tracking refs:

- fetch the current canonical heads with `git ls-remote --heads` or an equivalent authoritative API;
- check whether the old and new branches exist, their exact commits, open PRs, and work branches;
- inspect branch protection/rulesets and workflow assumptions;
- inspect the target authority's identity declarations, local guidance, schemas, fixtures, tests, tooling, and workflows;
- search each other canonical authority head for current references to the old identity.

Verify independent roots/ancestry before mutation. A cross-authority dependency graph is not a Git ancestry stack. Create no cosmetic PR in an authority that has no current old-identity reference.

## Classify occurrences before replacing

Search case-insensitively for the old token and explicit forms such as authority fields, branch refs, mutable GitHub URLs, workflow names, triggers, concurrency groups, checkout refs, enums, fixtures, and generated navigation/index records. Classify every meaningful match:

- Authority identity: rename it. This includes the canonical branch/ref, exact authority identifiers, authority display names, branch-specific CI, and current mutable URLs.
- Ordinary domain terminology: keep it. Plural nouns such as reusable information models, model releases, resource models, and artifact directories may be legitimate.
- Historical/immutable evidence: normally keep it. Do not rewrite commit messages, merged PR discussions, immutable SHA links, or historical reports.
- Generated projection: update its source of truth and regenerate with the canonical generator; do not hand-edit the projection.
- Ambiguous: inspect surrounding schema, prose, URL, or workflow semantics before deciding.

Never apply a repository-wide blind replacement and never create a test that bans the English word globally. Focus regression checks on concrete identity surfaces.

## Rename the canonical branch safely

Immediately before the external write, re-read the old branch and confirm the expected SHA and that the new branch is absent. Prefer GitHub's native branch-rename operation when available:

`POST /repos/{owner}/{repo}/branches/{old-name}/rename` with `new_name={new-name}`.

Afterward verify that the new branch has exactly the former head, the independent root is preserved, the old name is absent from `git ls-remote --heads`, and any old-name API result is only GitHub's redirect rather than a second live ref. Prune stale local remote-tracking refs so `origin/old-name` cannot be mistaken for a live branch. Create the feature branch from the renamed branch; do not create an orphan or import another authority's history.

## Implement the authority-local change

Update only identity-bearing surfaces: authority declarations, display names, branch-local instructions, mutable branch URLs, schema constants/enums, fixtures, tests, scripts, workflow path/name/trigger/concurrency, and current documentation. Preserve ordinary plural/domain wording and the authority boundary. Do not add the renamed authority to Integration provider selection or Site publication merely because the name changed.

If a schema or local artifact changes, update any authoritative content digest in its source record. For generated catalogs, indexes, resource docs, or navigation, edit the source records/generator and run the repository's documented generator. Review authored and generated diffs together.

Use one cohesive authority-local feature branch/PR unless a real dependency requires a stack. Each PR description should include objective, scope, non-goals, exact base/head, relation to the rename, validation, CI state, dependencies, and next safe action. Cross-authority PRs are independent dependency-graph members, not one shared Git stack.

## Shell-safe GitHub mutations

Markdown backticks, `$()` expressions, and other shell metacharacters in PR bodies can be executed or stripped when interpolated into a command string. Prefer a safely single-quoted shell argument (escaping embedded single quotes) or a direct `gh api` form update. Read back the stored PR body and exact base/head after creation or editing; do not assume a successful command preserved the text.

## Validation and handoff

Run the authority's canonical local validation once the edit is stable: pinned dependency installation, generator/check freshness, focused tests, the canonical qualification entrypoint, and `git diff --check`. If the system Python lacks pip, use an already-available isolated environment only if it satisfies the pinned requirements and report that limitation accurately. Inspect exact-head remote CI; do not treat pending, skipped, stale, or unrelated checks as passing.

After the final PR is created, request exactly one cumulative Codex diagnostic review using the repository's established `@codex review` mechanism. Include the PR numbers/links, every exact base/head, branch-rename binding, and checks for dependency topology, missing/duplicated changes, legitimate plural terminology, stale identifiers, workflow correctness, independent histories, unauthorized downstream adoption, generated freshness, tests, and unrelated scope. Read back that the request was posted once, then stop without waiting for the review and leave PRs open and unmerged. Report implementation, validation, review-pending, and merge states separately, along with JST start/end times, elapsed time, intentional residual occurrences, pre-existing inconsistencies left out of scope, and tool limitations.
