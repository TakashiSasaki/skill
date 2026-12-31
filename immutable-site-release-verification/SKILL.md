---
name: immutable-site-release-verification
description: Verify immutable static-site releases and deployed PWA readers against exact source and artifact identities, including self-hosted releases and GitHub Actions consumers. Use for release-path changes and final deployment acceptance; not ordinary PR tracking or general browser bug triage.
---

# Immutable Site release verification

Apply this supplement when PR acceptance and the actual deployment event follow
different workflow paths, or when a deployed reader must be verified against exact
source/artifact identities. Follow the repository's current acceptance and merge
policy. This skill grants no permission to merge, deploy, update upstream locks,
post reviews, or cancel runs. Preserve authorization already supplied by the user.

## Freeze and distinguish the inputs

Use the project's existing identity contracts. For Bundle/Actions deployments,
record the selected upstream release, Bundle schema/identity/content digest, Site
revision, workflow run/attempt, and artifact digest. For self-hosted releases,
record the committed public subtree revision, release target and served-file
hashes; pin any separate API executable independently. Upstream branch HEAD,
adopted release, PR head, merge SHA, and deployed
state are different identities. Do not follow a newer upstream head during final
qualification merely because it exists.

Use the existing immutable-artifact verifier and regeneration path. Do not build a
second downloader/cache or use a rebuilt artifact as evidence about an earlier
failed artifact. A timestamped deployment artifact may differ from an unstamped PR
artifact: its browser consumers must validate the actual bytes being deployed.

## Inspect the manual path before expensive qualification

For GitHub Actions deployments, trace the event through reusable workflows down
to the leaf jobs and scripts:

- A parent allowing `workflow_dispatch` does not make a PR-only leaf reachable.
  Look for `github.event.pull_request.*` guards and inputs such as `site_ref` that
  change classification or suppress acceptance. Preserve same-repository/fork
  restrictions while accommodating the explicitly authorized manual path.
- Check the aggregate gate's `needs` and treatment of failures and skipped jobs.
  Optional regeneration can legitimately skip when an artifact is available;
  required browser/PWA assertions must actually execute.
- For changes to event guards, use a focused event matrix: manual trusted repo,
  same-repo PR, fork PR, foreign repo, and unrelated event. Verify actual job/step
  conclusions at the stable frontier; a green workflow wrapper is insufficient.
- Inspect each browser job's own dependency installation. A checker can import a
  projection helper requiring YAML or syntax-highlighting libraries even when its
  main purpose is browser testing. A fully provisioned development venv hides this.
  Reproduce an import failure in a fresh venv using exactly that job's requirements;
  repair the owning dependency declaration without weakening the checker.

When proving Bundle-only rendering, run the real renderer in an isolated workspace
with provider directories and Integration implementation absent. Removing CLI
arguments or checking imports alone does not prove runtime isolation. Keep Site's
own source/toolchain inputs distinct from provider publication checkouts.

## Keep the acceptance frontier stable

Gather cheap regression evidence during construction. Reserve the full browser/PWA
suite for a stabilized head and the actual final release boundary required by the
repository/user. Correct procedural docs alongside changed CLIs; inspect current
`--help` before copying an old preflight command.

Read failed job logs before another head change. If `gh run view --log-failed`
returns no useful output, retrieve the identified job via
`gh api repos/OWNER/REPO/actions/jobs/JOB_ID/logs`. No log is not a passing check.

A normal cancellation can leave `always()` work running and block a newer run in
its concurrency group. Only if cancellation is authorized, the run is definitively
superseded, and it has no deployment or other external mutation to interrupt,
consider force-cancel after inspecting its live state. Do not routinely cancel runs
as a polling shortcut or restart a live run because a status observation timed out.

Preserve cumulative-review limits. After a repair, request only authorized targeted
remediation/applicability review where needed. An empty `COMMENTED` submission from
the author replying to a thread is not independent acceptance. Bind completed
review evidence to the exact reviewed commit across comments, submissions, threads,
reactions and the latest applicable request.

## Verify the deployed reader

For a self-hosted static release, materialize the committed public subtree into
an immutable release directory and switch the serving symlink atomically. Keep
the prior target for rollback. Do not serve an editable worktree or publish Git
metadata/runtime configuration. Verify actual HTTPS response bytes and cache
headers against that release; source cleanliness alone is insufficient. If a
shared reverse-proxy configuration changes, preserve unrelated domains and
compare the protected routing block before and after the narrow edit.

After an authorized deployment, compare live provenance/freshness metadata to the
frozen release before claiming success. Then exercise the relevant reader behavior
in a real browser; Actions deployment success alone does not prove reader behavior.

Read [Browser probe pitfalls](references/browser-probes.md) when writing or adapting
live checks for language links, embedded source viewers, mobile search, or PWA
cache behavior, including upgrades from an older controlling worker and async
readiness checks. These distinctions prevented false failures in the source sessions.

Persist compact evidence: exact identities, run/artifact IDs, reached assertions,
review applicability, isolated-render result, live-browser results and unresolved
limitations. Refresh report fields rather than leaving early “pending” values under
a later “complete” heading. Do not claim completion when live behavior is unverified.
