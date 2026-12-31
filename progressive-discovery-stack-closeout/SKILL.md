---
name: progressive-discovery-stack-closeout
description: Qualify an exact-head progressive-discovery authority stack and produce a safe handoff after repairs.
---

# Progressive discovery stack closeout

Use this skill when a progressive-discovery architecture already exists across independent Git authorities and the remaining work is remediation, qualification, stacked-PR evidence, immutable consumer repins, or handoff. Preserve the existing architecture and authority boundaries. Do not merge, adopt a provider release, publish, enable automation, or deploy unless the user explicitly authorizes that action.

## Refresh before changing anything

Read the live heads of every authority and every in-scope PR. Record each PR's exact head and base commit, effective base ref, mergeability, check conclusions, submitted reviews, normal comments, inline comments, reactions, and review-thread state. Check actual ancestry with the commit graph; the PR API's base SHA is not proof that the head descends from it after a retarget or merge. Keep the raw response and a concise evidence table.

## Repair generated mutation safety first

When generated apply has a global preflight followed by writes or deletions, add a first-failing regression that changes one target after preflight and immediately before its mutation. The implementation must independently re-read and revalidate each target at its own mutation boundary:

- the exact planned content or metadata snapshot;
- tracked/untracked and staged/unstaged state;
- generated ownership marker and exclusion/retirement classification;
- the relevant file, inode, and content identity.

A changed, dirty, authored, untracked, or otherwise unsafe target must remain untouched and report `AUTHORITY_NEEDED`. Preserve truthful `applied` and recovery history if an earlier target was already changed; never describe the operation as filesystem-wide atomic unless it is. Include native cleanup and no-follow/no-clobber boundaries when path or descriptor races are in scope.

A requested `--apply` that is refused or incomplete must exit non-zero even if static validation passed. Cover dirty generated, changed-after-plan, authored-at-generated-target, and unsafe-retirement cases at the CLI boundary. A dry-run may exit zero only when its actionable result is truthfully reported and documented.

## Normalize the stack before expensive CI

Put a generic Skill repair in the lowest reusable PR, keep authority-specific self-adoption changes above it, and retain a separate PR only when it is a real contract unit. Restack upper members after lower-head changes, regenerate all projections through the supported toolchain, and require applicable exact-head green evidence for every landable prefix. Do not leave a lower PR red while relying on an upper PR to hide its defect.

Once the canonical Policy revision is stable, repin each consumer from the immutable source through the supported generator. Do not copy Skill files by hand. In Site, the policy lock/configuration and policy-check workflow Action must contain the same exact immutable Policy revision; add or retain a regression against drift and never use a mutable branch.

## Preserve ownership and publication boundaries

Resolve Site-owned progressive-discovery entries through the Site publication catalog or explicit stable Site-owned hrefs. Use an Integration-declared Site slot only when the contract truly makes Integration the owner. Validate against the currently selected immutable historical Bundle instead of silently advancing provider input. Require the normal build to produce a valid JavaScript-independent `/index.md`.

For Composition, keep semantic navigation such as `recipes/index.md` out of reader-document and machine-asset publication sets as appropriate. Machine publication must use a closed explicit inventory of recipe files or equivalent precise paths. Do not weaken the Integration asset validator and do not recursively publish a mixed directory merely because it contains machine files.

## Mechanical qualification

Run the selected canonical Skill from each actual stabilized authority head, preferably in clean detached checkouts so the report revision is unambiguous. A clean authority is `NO_UPDATE_REQUIRED` with an empty actionable plan. Record, for every authority, expected and reachable targets, broken links, orphan indexes, stale generated indexes, `AUTHORITY_NEEDED`, apply errors, and actionable-plan count. `UPDATE_REQUIRED` or `AUTHORITY_NEEDED` is not clean merely because the JSON is syntactically valid. Use apply only when separately authorized, then rerun dry-run to prove idempotence.

For Site manual Pages qualification, keep the automatic lane API-only. If the Actions token cannot read a repository variable and returns HTTP 403, allow a manual fallback only when an explicit, validated workflow-dispatch context is supplied; missing or malformed context, true context, non-variable 403s, and 404-to-403 confirmation failures must fail closed. Compare the deployed static artifact with the exact uploaded artifact, digest, site revision, and immutable cross-authority provenance. This does not authorize publication promotion or provider adoption.

## Review and handoff

For each finding, state validity, exact repair commit, regression evidence, and applicability to the current head before resolving its thread. Superseded-head findings still need an honest disposition. Use one final Codex review request when required, bound to every exact current PR head/base and immutable cross-authority dependency; do not duplicate an equivalent request. After that request and applicable CI finish, hand off without waiting for an unrequested merge or deployment.

The handoff should list authority heads, full PR topology and exact bases, restacked members, canonical Skill SHA and all consumer pins, per-authority audit metrics, mutation-boundary and CLI exit-code results, Site Action identity and `/index.md` artifact evidence, Composition asset closure, Integration graph schema/provenance, every CI and review disposition, pending evidence, and the separate merge/adoption/publication/deployment state.
