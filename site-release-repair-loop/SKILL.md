---
name: site-release-repair-loop
description: Diagnose and close exact-head CI or review failures in a stacked static-site release while preserving fail-closed contracts and proving landed provenance. Use when a reviewed Site PR needs a bounded repair after a base retarget or merge-time validation; this does not grant merge authorization.
---

# Site Release Repair Loop

Use this as a supplement to the repository's landing, stacked-PR, and immutable-release skills. It captures the repair patterns that are easy to get wrong when a PR has already been reviewed and a later exact-head or base-context check exposes a defect.

## Invariants

- Treat every commit SHA as a separate evidence frontier. A new head invalidates exact-head CI, browser artifacts, and targeted review unless the repository explicitly proves applicability.
- Keep the Site, provider publication locks, provider authority heads, self-host pins, PR head, merge commit, and deployed revision as separate identities.
- Keep the one whole-stack review separate from later member-scoped remediation acceptance. Do not create a second whole-stack request merely because a bounded repair changed the head.
- Preserve fail-closed behavior. Do not delete assertions, add retries, increase timeouts, waive evidence, or convert a required input into an unchecked fallback.

## Diagnose before editing

1. Refresh the exact PR head/base, target branch ref, mergeability, required checks, provider locks, and all review surfaces (submitted reviews, ordinary comments, inline threads, and reactions).
2. Reproduce the failure against the same built artifact and provider inputs when possible. Trace the claimed evidence path as:

   `workflow -> entry script -> helper/call site -> assertion -> implementation path`

3. Decide whether the product is wrong or the proof is observing a non-contract detail. Keep a browser assertion only when it reaches the intended runtime path and checks a stable contract.

## Reusable repair patterns

### Async navigation and projection state

When a projection is removed asynchronously, synchronize on the semantic boundary (for example, the projection node becoming detached), then compare a stable navigation fingerprint: ARIA label, locale binding, and ordered canonical route/text identities. Do not compare raw `innerHTML` when it includes volatile repository facts such as stars, forks, timestamps, or generated source metadata. Preserve exact semantic equality and add a local negative or repeated-run control; do not mask races with retries or longer timeouts.

### Conditional inputs and mutation safety

For a CLI option needed only by one publication mode, parse it as optional, determine the selected mode, and reject a missing value before any output deletion or assembly begins when that mode requires it. The non-mode path must remain usable. Add both sides of the invariant:

- the non-Site (or otherwise independent) invocation succeeds without the option;
- the Site invocation without the option fails before the assembler/linker can mutate output.

Keep the deeper helper's conditional fail-closed check as a defense in depth; the early check is about side-effect ordering, not about weakening the helper.

### Bounded sibling review findings

After repairing one review finding, inspect nearby invariants that share its root cause: success versus failure completion, required versus optional inputs, pre-mutation versus post-mutation validation, and current versus stale state. A clean targeted review of the old repair head does not close a new finding on the next head. Batch only coherent repairs, push a durable commit, rerun exact-head CI, and request the smallest authorized member-scoped review.

## Exact-head closure

After every repair or base-only retarget:

- push the coherent head before expensive qualification;
- enumerate the exact-SHA workflow runs and wait for terminal aggregate success;
- inspect the relevant job path, not only the wrapper conclusion;
- reconcile current review comments and unresolved threads;
- update the single canonical Work ledger with old head, repair head, run IDs, review applicability, and next frontier.

Do not treat a green run for an older SHA as evidence for the new head. Do not merge while a current-head blocking finding is unresolved.

## Landed release proof

PR qualification and deployment are different evidence layers. After an authorized merge, read the target branch's actual merge SHA, verify accepted heads are ancestors, and observe the push-triggered deployment for that merge SHA. Confirm live `build-provenance` binds the deployed Site merge commit and the selected provider publication revisions. Then probe the deployed reader for the changed routes, neutral/Use/Maintain entry points, localized routes, runtime maps, semantic theme assets, and Service Worker/PWA assets. Report any browser behavior not directly exercised; deployment success alone is not reader proof.

This skill does not authorize merge, deployment, force-push, squash, or provider repinning. Stop at the repository's requested handoff boundary when those permissions are absent.
