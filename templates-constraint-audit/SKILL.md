---
name: templates-constraint-audit
description: "Reassess constraints across independent repository worktrees, trace their real enforcement and costs, and produce an evidence-backed simplification plan with executable prompts."
metadata:
  short-description: "Audit multi-worktree constraints and plan simplifications"
---

# Templates Constraint Audit

Use this skill when a user asks whether repository rules, CI, review, publication, compatibility, or worktree boundaries are materially impeding progress and wants a redesign or executable implementation plan. It is intended for the `TakashiSasaki/templates`-style workspace with five independent authorities (`site`, `integration`, `composition`, `policy`, and `modeling`), but accept an explicitly supplied authority map when the workspace differs.

This is an analysis-and-planning skill by default. Do not modify source branches, request reviews, merge PRs, dispatch workflows, publish, deploy, alter protections, or touch credentials unless the user separately authorizes that exact action. A recommendation to do an action is not authorization. Preserve the five core worktrees on their canonical branches and preserve unrelated feature worktrees.

## Establish the live system

1. Record the UTC start time and identify the target workspace before inspecting files. Read the workspace `AGENTS.md`, each target worktree's local instructions, README, `AUTHORITY.md` when present, policy configuration/lock, canonical source documents, and validation entrypoints.
2. Treat `.bare/` as immutable. Never run blanket Git commands from the workspace root. In each affected core worktree, fetch/prune and fast-forward the canonical branch before relying on it. If a worktree is dirty or diverged, do not reset it; report that fact and continue with safe read-only inspection.
3. Resolve and record the full SHA of every authority branch. A branch name is only a discovery handle. Refresh affected SHAs before final conclusions and identify any drift since the initial snapshot.
4. Separate editable sources, generated projections, adopted consumer pins, provider publication revisions, and runtime artifacts. A current provider branch is not automatically the policy revision adopted by a consumer.
5. Use the connected GitHub capability first for repository settings, rulesets, PRs, comments, reviews, inline threads, reactions, Actions runs/jobs, environments, and variables. If it fails, record the operation and error, then use an authorized read-only fallback such as `git` or `gh`. Treat inaccessible settings as unknown; do not infer absent protection, credentials, or deployment from a failed read.

Give all five authorities substantive coverage. Follow workflow expressions and reusable-workflow calls to the jobs that actually execute and to required-check contexts. A green aggregate, a test file, or a workflow name is not proof that the claimed check ran. Draw a compact transition map from source changes through generation, provider qualification, Integration selection, Site adoption, review, merge, artifact production, and deployment. Label technical dependencies, semantic ownership, authorization dependencies, and historical sequencing separately.

## Reassess constraints causally

Revalidate historical leads instead of inheriting them. For every important constraint, write:

`desired outcome -> protected property -> assumed operating condition -> mechanism -> actual enforcement -> progress cost`.

Classify the premise as an owner requirement, adopted contract, platform limitation, contingent implementation choice, historical assumption, or unsupported habit. Mark each observation, inference, proposal, and missing fact explicitly. Distinguish current blockers from fixed, historical, and hypothetical cases.

For each consequential bottleneck, compare a current-premise simplification with a premise-relaxed alternative. Add a structural alternative when it removes a state machine or handoff instead of adding an exception. Do not relax a mechanism merely because a different mechanism sounds simpler: state the property it protects, attacks or errors prevented, residual risk, and compensating control.

Pay particular attention to compatibility branches that exist only for an owner-disallowed legacy promise; semantic ownership that does not actually require independent Git histories; review identity versus privileged launcher identity; evidence invalidation inputs rather than every changed SHA; duplicated approval gates; risk-class-specific verification; trust assumptions about contributors, build dependencies, and credentials; serial barriers that are not real dependencies; and duplicated instructions that obscure the effective rule. Do not treat markdown as automatically low risk or non-production as automatically trusted.

Measure a representative recent sample when possible. Keep active engineering time, CI queue/startup, runner occupancy, review latency, human handoff, and rework separate. Do not add overlapping job durations or attribute an unexplained PR interval to one rule. If a useful measure is unavailable, state the uncertainty and specify a small measurement instead of inventing a benefit.

Select one coherent recommendation package. Explain interactions, net mechanisms removed/added, new states and human decisions, migration order, safety scenarios, liveness scenarios, rollback, and remaining uncertainty. Keep current-assumption changes separate from premise-changing proposals that require owner or contract approval. Do not redesign topology or policy self-authorization implicitly.

Read [references/audit-method.md](references/audit-method.md) when building the constraint register, dependency map, cost sample, or evidence applicability table.

## Compile executable prompts

Produce one self-contained English implementation prompt whenever the recommendation has a safe common path. Split only at genuine approval, authority, independent-review, or dependency boundaries. The prompt must resolve architecture choices; it must not ask an ordinary agent to “investigate the best approach” or “simplify as appropriate.” Include:

- objective, selected design, non-goals, authorized actions, exclusions, owning branches, analysis SHAs, and deterministic drift refresh;
- exact source symbols/configuration, generated outputs, old constraints to delete or narrow, and behavior to preserve;
- ordered commands with prerequisites, expected observations, and a clear distinction between source-checked and executed commands;
- dependency-aware same-authority PRs, cross-authority adoption order, safe parallel work, and no history crossing without approval;
- positive, negative, stale-state, transition, authorization, and regression tests traced to their executing entrypoints;
- acceptance criteria, evidence applicability, regression signals, recovery, ambiguous-state decision rules, smallest blocked operation, safe remaining work, and escalation text;
- review scope/timing and explicit authorization. A permitted Codex request starts with `@codex review`, binds the actual head/base/scope, checks existing comments/reviews/threads/reactions and bounded 👀 acknowledgement, distinguishes acknowledgement from a completed review, and hands off without waiting unless the user chose otherwise. Tell the reviewer to post precise findings to `TakashiSasaki/templates` on the relevant PR or issue, not only in chat;
- completion and handoff fields: PR stack, review request state, unfinished CI/reviews, start/end/elapsed times, interruptions, and next safe action.

Read [references/prompt-contract.md](references/prompt-contract.md) when drafting or checking these prompts. Simulate an ordinary agent following each prompt; remove choices that still require the architect's reasoning. If evidence is insufficient, provide a bounded read-only evidence-collection prompt with deterministic output instead of presenting an unresolved redesign as executable.

## Report and submission

Match the user's requested report language. If the request calls for the established templates deliverable, write the user-facing report in Japanese and execution prompts/submissions in English. Deliver, in order: decision summary; five-branch coverage and cross-branch model; constraint/assumption analysis; approvals and rollout; copy-ready prompts; GitHub submission and session status. Bind important claims to full SHAs, paths/lines, PR/comment/run identifiers, and timestamps.

Only create or update one analysis issue when the user explicitly authorizes that write. Do not scatter findings across issues or create a tracked Work ledger merely because the audit is complex. After posting, fetch the issue and verify the body, URL, and timestamp. If posting is unavailable, return submission-ready content and say so. Never let the issue or a generated prompt authorize its own implementation, review, merge, publication, or deployment.
