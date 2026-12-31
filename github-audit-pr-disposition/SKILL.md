---
name: github-audit-pr-disposition
description: Clean audit-only GitHub PRs and disposition ownership findings from live contracts. Use when an audit checkpoint accidentally carries implementation changes or when provider/consumer ownership must be decided from current repository evidence; do not use for ordinary security scans or merge authorization.
---

# GitHub audit PR disposition

Use this skill for the narrow workflow in which an audit PR must remain an audit checkpoint while its findings are reconciled against the current architecture. It complements exact-head, stacked-PR, and review-reconciliation skills; it does not grant permission to merge, deploy, remove implementation, or migrate authority boundaries.

## Safety boundaries

- Treat GitHub live state as canonical. Re-fetch the target branch, PR base/head, mergeability, changed files, commit graph, workflow runs, reviews, ordinary comments, inline threads, and reactions before reasoning.
- Use the authenticated GitHub connector as the mutation path. If it fails, stop immediately; do not continue mutations through a CLI, raw HTTP, or another mechanism.
- Keep audit disposition separate from implementation repair. Never delete a generator, schema, worksheet, or test merely because an audit finding names a provider-owned semantic area.
- Do not weaken fail-closed CI, remove regression assertions, or make an empty audit diff green by changing product CI. A CI-design defect belongs in a separate justified change.
- Preserve canonical authority branches and independent history. A branch-head rewrite is acceptable only when explicitly in scope and when it restores a known audit checkpoint without changing the canonical base; otherwise use a normal revert or stop and report the topology.
- Do not request a second whole-stack review when repository policy says an existing whole-stack review plus bounded current-head evidence is sufficient. Do not claim that a repaired head was independently reviewed if it was not.

## 1. Establish the live checkpoint

Record start time in JST. Then capture, for the audit PR and every related remediation PR:

- open/closed/merged/draft state, mergeability, base branch and exact base SHA, head branch and exact head SHA;
- canonical target branch head and any independent provider/policy heads;
- exact changed filenames and diff, including whether the audit PR is actually empty;
- exact-head workflow runs and relevant jobs, with terminal conclusions;
- submitted reviews, ordinary PR comments, inline review threads and resolution state, and PR/comment reactions.

Do not treat a handoff SHA, a successful workflow, a resolved thread, or an empty `reviews` result as a complete state by itself. Keep historical review evidence separate from current-head evidence.

## 2. Restore an audit-only PR

When an audit PR claims to contain no repository changes but has implementation commits:

1. Locate the audit checkpoint commit and compare its tree with the current intended audit base. Confirm whether the checkpoint itself has zero changed files.
2. Identify the later implementation commit(s) and list every changed path. Classify changes that weaken validation separately from legitimate audit metadata.
3. Restore the branch to the checkpoint when that is the smallest coherent result and the task explicitly authorizes the branch correction. If using a revert instead, preserve the checkpoint and document the added revert commit. Never rewrite the canonical base.
4. Re-fetch the PR. Verify the final head, commit count, changed-file list, patch, and base/head relationship. The final audit PR must not carry unrelated implementation changes.

If the base moved and an empty diff is no longer possible, do not manufacture one. Preserve audit history, describe the exact residual diff and ancestry, and stop before a cross-branch reconstruction unless the user authorizes it.

An empty audit PR may cause path classifiers or required workflows to fail because they intentionally reject empty path input. Record that as a separate CI-design issue; never retain an unsafe classifier change just to make the audit checkpoint green.

## 3. Disposition ownership findings from contracts

Inspect the current live versions of the ownership lock, authority model, coexistence policy, maintenance guidance, named generator/resolver, relevant tests/workflows, and provider-managed schemas/validators. Answer these questions from code and contracts, not filenames:

- Does the consumer implement provider semantics, an independent resolver/planner, or duplicate schemas/validators?
- Does it mutate `managed` or `generated` provider material, or only concrete files explicitly handed off as `seed`?
- Does the provider validate the resulting seed instances with provider-owned schemas/validators?
- Is the input product/navigation data legitimately consumer-owned?
- Does the provider documentation define `seed` as consumer-editable/consumer-owned after initial materialization?
- Would moving the consumer projection into the provider force the provider to know consumer-specific product data and invert the boundary?

Distinguish at least these layers:

`provider-owned semantic contract` → schemas, validators, Composer behavior, and initial seed handoff

`consumer-owned materialized instance` → customized concrete values written into paths whose lock ownership is `seed`

Disposition a finding as `NOT APPLICABLE / FALSE POSITIVE` only when the evidence shows the consumer writes explicit seed material, has no independent provider authority, and remains covered by provider validation. Otherwise classify it as valid, evidence-insufficient, or requiring a separate cross-authority design. Do not implement a large migration inside the audit PR.

## 4. Record the disposition

Add one concise durable PR comment on the audit PR. Include:

- finding ID and final disposition;
- exact lock paths and ownership values;
- the authority-model distinction between semantics and materialized seed;
- the maintenance/generator responsibility;
- the validation path and relevant test/workflow evidence;
- whether an independent resolver/schema authority or managed mutation path exists;
- the reason a proposed migration would preserve or violate the provider/consumer boundary;
- the corrected audit head and whether the implementation diff is empty.

Do not create a synthetic inline thread for a body-only finding. Preserve existing review history, and resolve only an actual thread after its disposition or remediation is evidenced.

## 5. Closeout of a dependent remediation stack

For related remediation PRs, qualify each exact current head independently:

- verify dependency order and base/head ancestry;
- bind all required CI to the exact head and inspect the job that exercises the claimed path, especially the actual generated artifact for browser checks;
- for locale or viewport findings, verify every declared locale × viewport case and the full landing → click → fragment → target → TOC/permalink → visibility path, not merely the last loop value;
- reconcile old Codex findings against the repaired head and state explicitly when the sole prior finding was remediated with current-head evidence;
- report unresolved threads, reactions, stale evidence, and any new findings separately.

If all applicable exact-head checks are green and no current actionable finding remains, report `MERGE_READY / HUMAN_HANDOFF`. Do not merge unless the user separately authorizes it.

## Required final report

Report start/end JST and elapsed time; canonical and audit heads before/after; each related PR's exact state and base; exact-head CI and relevant browser job; reviewed SHA and finding/remediation SHA; unresolved threads/reactions; audit changed-file result; files restored/removed; ownership evidence and disposition; separate empty-audit CI failures; unchanged related audits; pending human action; and the explicit stop boundary.
