# Execution prompt contract

Use this reference to audit a prompt before delivering it. It is a completeness checklist, not a reason to add boilerplate to unrelated tasks.

## Required prompt sections

1. **Title and boundary:** concise emoji-prefixed title, approval prerequisites, authorized actions, exclusions, and whether the prompt is implementation, evidence collection, or handoff.
2. **Context:** repository, authority branches, analysis snapshot, effective adopted revisions, current live-state refresh commands, and drift behavior.
3. **Design:** selected architecture, preserved properties, deleted/narrowed constraints, non-goals, and exact source/generated paths.
4. **Implementation:** ordered same-authority changes, generated regeneration commands, dependency order, safe parallel work, and no cross-history merge/rebase/cherry-pick unless separately approved.
5. **Validation:** prerequisites and commands; positive, negative, stale, transition, authorization and regression cases; trace each test to the workflow or CLI that executes it. Mark commands that were inspected but not run.
6. **Acceptance/recovery:** pass/fail observations, evidence applicability, regression signals, ambiguous-state decision table, smallest blocked operation, rollback/roll-forward, and next safe action.
7. **Review/handoff:** inter-PR consistency and duplicate/missing-change checks, review authorization and request text, bounded acknowledgement check, unfinished results, timestamps, elapsed time, interruptions, and final completion condition.
8. **Repeated title:** repeat the exact emoji-prefixed title at the end so the prompt remains identifiable after extraction.

## Authorization rules

Never convert “recommend review” into permission to request it. For an authorized Codex review, use one nonduplicate request on the relevant final head beginning `@codex review`; bind scope, base/head and purpose; inspect formal reviews, issue comments, inline threads and reactions; treat 👀 as acknowledgement only; then hand off after the bounded check unless the user explicitly selected synchronous completion. Require the reviewer to post precise findings to the relevant `TakashiSasaki/templates` PR or issue.

For Policy changes, separate the currently adopted acceptance process from the proposed future process. The new policy cannot authorize its own source change, generated output, release, or adoption. For external publication/deployment, require explicit owner authorization and keep exact artifact, provenance, head and revocation/kill controls in the prompt.

## Drift rules

A changed branch head should trigger targeted re-evaluation of claims whose inputs changed, not automatic rejection of all evidence or blind reuse of stale evidence. If a required source, setting, artifact, review, or permission is inaccessible, identify the smallest dependent operation and continue safe independent work. Do not hide an architectural choice in a placeholder or tell the implementation agent to decide what is safe.
