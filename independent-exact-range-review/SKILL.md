---
name: independent-exact-range-review
description: Independently review GitHub pull requests against explicit task-owned commit ranges, then assess live-target freshness and exact-head validation separately. Use when durable review evidence must name the SHAs, files, and limitations actually inspected.
---

# Independent exact-range review

Use this skill when a review must establish exactly which candidate delta was inspected and whether later target movement affects that conclusion. It complements implementation validation and automated-review reconciliation; neither a clean review nor green CI grants merge authorization.

## Bind the review before reading the diff

1. Record the actual session start time in the requested timezone. Refresh repository instructions, authority branch tips, and each live PR's state, head, base branch, mergeability, checks, submitted reviews, inline threads, and ordinary comments. Record retrieval gaps.
2. Keep these commit identities distinct:
   - the task-owned comparison base and candidate head;
   - the PR's current base snapshot and target branch;
   - the actual Git merge base;
   - the live target tip at review time.
   They can differ. Do not infer the intended task range from the PR Files tab or current three-dot comparison.
3. Compare the live PR head with any supplied expected head. If it differs, pause that PR's review until the task-owned base and exact range are recomputed and recorded. Never silently apply an old range to a new head.
4. Fetch or otherwise verify both exact endpoints. Obtain the full `base..head` diff and changed-file list from those endpoints; record ahead/behind and mergeability separately. If the range cannot be established, report a limitation instead of claiming coverage.

## Inspect the owned delta and its context

1. Read every changed hunk and enumerate every changed file in the exact comparison. Do not claim file or semantic coverage based only on a summary, check result, or previous review.
2. Inspect the destination and authority context needed to validate links, ownership, and meaning. Follow relevant repository instructions. Verify that navigation remains optional, existing direct routes still work, and indexes do not duplicate or create normative authority when those properties are in scope.
3. Evaluate only the requested contract. Separate actionable defects from advisory improvements. For each defect, identify impact, exact file and line/hunk, violated contract, and minimal remediation direction. Do not remediate during a review-only task.

## Assess freshness separately from the exact-range review

The exact task-delta conclusion concerns the recorded `base..head`. It does not by itself establish that the candidate is current against today's target. Inspect target movement from the task-owned base or merge base to the live target to the depth required by the request. State the inspected endpoints and scope.

For that movement, assess separately whether it:

- changes text in a task-owned file or overlaps a reviewed hunk;
- changes a linked destination;
- changes the meaning or safety of the navigation;
- makes earlier exact-head validation materially stale;
- requires a refresh before a future landing decision.

Refresh live state if the target moves during review. A behind count alone is not a defect and does not authorize a rebase. Do not say target movement is harmless based only on a prior summary or file-name non-overlap; inspect the relevant current content and history, and state any uninspected portion as a limitation.

## Bind validation and prior review evidence

Inspect current checks and recorded validation, binding each result to its exact head and relevant base or environment. Green CI supports only the properties its jobs exercised; it does not replace hunk review. Do not rerun expensive checks solely to create activity when exact-head evidence still applies. Mark skipped, failed, stale, unrelated, or environment-invalid runs accurately. If target movement invalidates an evidence assumption, say what must be refreshed.

Treat automated review output as supplementary when its coverage does not state the required base, range, files, or limitations. Do not infer missing coverage from the requested prompt or paraphrase a head-only result as range evidence. Do not send an equivalent automated-review request when the task calls for an independent review.

## Collect GitHub evidence without confusing surfaces

- Refresh authority tips and PR head/base/state from live provider data. A local branch or earlier checkpoint is not a live-state source. Use provider compare data for ancestry and ahead/behind, then obtain the requested two-endpoint diff itself; a three-dot PR comparison is not a substitute when its merge base differs. If branch updates are prohibited, use read-only refs and existing commit objects rather than fetching or pulling; report a retrieval limit if either exact endpoint is unavailable.
- Resolve required checks from the active rules for the target branch and inspect check runs on the exact PR head. Match each relied-upon run's `head_sha` and context to the required context. A legacy combined-status response can say `pending` with no status entries while Actions check runs have completed; report those surfaces separately instead of treating either response alone as the full disposition. Record skipped jobs as skipped, not passed.
- Retrieve ordinary comments, submitted review objects, and inline threads as distinct surfaces. For large timelines, first project IDs, URLs, authors, timestamps, and short body excerpts; inspect full text only for relevant records. A top-level comment, bot summary, review submission, and inline thread are different evidence objects.
- When an authorized comment is posted through a connected account, distinguish the reviewer/session from the GitHub comment author and do not imply a formal approval or review object. Confirm persistence using the returned comment ID or a read-back. After recording reviews, refresh heads, targets, mergeability, required checks, comments, review objects, and threads before writing a coordination checkpoint.

## Leave durable, explicit evidence

When the task authorizes GitHub review records, post one record per PR that describes what was actually inspected. Prefer a portable top-level comment when appropriate. Include:

- reviewer/session identity and repository, authority, PR, and base branch;
- exact task-owned base, exact head, and comparison range;
- complete changed-file list, plus inspected context/destination files;
- current live target SHA and the separately inspected freshness range/scope;
- current exact-head CI or validation evidence;
- actionable findings or an explicit no-actionable-findings statement, and any advisories;
- omissions and limitations;
- whether the conclusion applies to the current PR head and whether target movement changes it.

Do not approve your own PR or use a review status that misrepresents the reviewer's identity. If multiple PRs are in scope and requested, add a concise coordination record linking the individual records, current authority and PR SHAs, ranges, outcomes, limitations, outstanding work, next safe action, and stop boundary. Do not create a tracked review ledger unless requested.

## Respect the stop boundary

For review-only work, do not edit source, remediate findings, push, rebase, retarget, merge, enable auto-merge, publish, or deploy. Hand actionable findings to the later coding/maintainer session. If reviews are clean, stop at human landing authorization: clean review evidence is not merge authorization. In the final handoff, give actual start and end times, elapsed duration when requested, exact bindings, posted record links, current findings and limits, target freshness, validation applicability, remaining work, and confirmation of the stop boundary.
