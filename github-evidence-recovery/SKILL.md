---
name: github-evidence-recovery
description: Recover read-only GitHub PR, Actions, artifact, and review evidence after a lookup fails; use when gh or a connector omits a field or log, not as authorization to repeat mutations.
---

# GitHub evidence recovery

Use this skill when a GitHub evidence lookup fails because a CLI projection, connector, or log endpoint does not expose the needed data. It helps recover the same evidence through a supported read path while preserving the transaction's exact identity.

This skill does not authorize dispatches, reruns, variable changes, comments, merges, approvals, or deployments. Correct a failed read without repeating its preceding side effect. If a mutation's outcome is unclear, inspect remote state first; if its exact result cannot be established, stop before another mutation.

## Keep identity attached to each lookup

Carry the repository and exact object identifiers across fallbacks:

- PR number, base branch and SHA, head branch and SHA;
- workflow run ID and attempt, then the job ID within that run;
- artifact ID and owning run;
- exact issue-comment ID for comment body or reaction checks.

Do not substitute a latest run, a PR-level reaction, or a similarly named artifact when the requested evidence is bound to an exact head, attempt, artifact, or comment.

## Recover the read path

### Unsupported `gh --json` fields

Treat `Unknown JSON field` as a CLI schema mismatch, not a GitHub failure. Use the command's reported list of available fields or its `--help` output, then request only supported fields. For canonical properties omitted by the CLI, use the matching REST resource, for example:

- workflow attempt: `GET /repos/{owner}/{repo}/actions/runs/{run_id}` (`run_attempt`);
- PR base SHA and merge state: `GET /repos/{owner}/{repo}/pulls/{number}` (`base.sha`, `merged`, `merged_at`);
- PR conversation: `GET /repos/{owner}/{repo}/issues/{number}/comments`.

Do not keep guessing field names from another `gh` version. In one publication closeout, `gh run list` rejected `attempt`, `gh pr list` rejected `baseRefOid`, and `gh pr view` rejected `merged`; supported projections plus REST supplied the needed evidence.

### Missing Actions logs

`gh run view --log` can show the caller workflow while omitting logs for a reusable or nested job. First list jobs for the exact run, identify the target job ID, then use the GitHub connector's job-log read or `GET /repos/{owner}/{repo}/actions/jobs/{job_id}/logs`.

Inspect the returned content instead of trusting the filename or assuming it is a ZIP. A direct job-log response may be decoded text even if a local file was given a `.zip` suffix. If `file` is unavailable, use basic readers such as `od`, `sed`, or `rg`. Keep the run ID and job name beside any extracted evidence.

### Artifact and file digests

Separate the artifact archive digest from the SHA-256 of a file inside it. Fetch artifact metadata for the exact run, download by run ID, list the archive members, and hash the specific expected file. When provenance requires equality with a PR file, fetch that file at the exact PR head and compare bytes; do not rely on matching names or descriptions.

Before writing a digest into a durable comment, cross-check it against the artifact API or computed file hash. If a posted checkpoint contains a transcription error, update the existing comment by its exact ID rather than adding a duplicate checkpoint.

### Exact-comment acceptance

For review-request acceptance, fetch the exact request comment and its reactions by comment ID. A PR-level reaction query is not a substitute. If acceptance is asynchronous, check the exact comment again and inspect the Codex review summary/result. Never post a duplicate request solely because the first reaction lookup was empty; stop at the task's requested review boundary.

## Side-effect and retry discipline

If the command that initiated a workflow succeeded but the follow-up run lookup failed, do not dispatch again. Query the exact workflow and branch, then identify a run created after the recorded dispatch time with the expected event and head. Verify its inputs from run metadata or logs before proceeding.

After any failed write or ambiguous provider response, read back the exact remote object through an independent supported path before deciding what to do. Preserve required ordering for privileged operations: if a job has terminated and the task requires re-locking, do that before log, artifact, PR-CI, or review inspection.

If identity, provenance, or mutation outcome remains ambiguous after supported read fallbacks, report the exact lookup failure and stop. Do not weaken exact-head or fail-closed gates to compensate for a limited client.
