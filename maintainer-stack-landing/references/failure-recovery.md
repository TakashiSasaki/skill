# Failure recovery patterns

This reference records reusable recovery decisions for an authorized stacked-PR
landing. It is intentionally repository-agnostic; use the repository's own
contracts and workflow names where they differ.

## 1. Trace transport identity before changing release inputs

If a controller cannot consume an artifact, compare the exact producer metadata
with the controller's expected identity before changing a lock or regenerating a
Bundle. Check at least:

- repository and workflow identity;
- workflow path as returned by the API, including the `.github/workflows/`
  prefix;
- producer revision, run ID, run attempt, artifact ID, and artifact digest;
- the workflow definition/ref used by the trusted controller.

An error such as “workflow path mismatch” can be a canonicalization defect: a
`GITHUB_WORKFLOW_REF`-derived filename may omit the directory prefix while the
GitHub API records the full repository-relative path. Normalize both sides to the
contract's canonical path rather than weakening the comparison.

After fixing the controller, search every downstream workflow and reusable-workflow
caller for the old exact controller pin. Merging the controller does not update
callers. If a consumer pin must move, make that a separately scoped PR in the
consumer authority, with its own exact-head CI and post-merge checks.

## 2. Distinguish controller changes from release changes

Do not update a Site lock merely because a trusted controller or transport pin
changed. First prove whether the change affects producer code, Bundle schema,
Bundle identity/content digest, qualification inputs, or only transport/path
binding. Preserve an existing lock only when the repository contract proves the
old artifact and evidence remain applicable. If producer identity, bytes, digest,
or evidence applicability changes, keep the old release distinct and qualify a
new one; never declare `NO_CHANGE` from semantic similarity alone.

## 3. Diagnose CI failures at the same head

For a failed exact-head workflow:

1. Confirm the run and job IDs and wait for the run to reach a terminal state.
2. Read the failed job log. A live run may have no logs yet; after completion,
   retrieve the job log through the Actions jobs API if the CLI's `--log-failed`
   output is empty.
3. Compare the failure with the changed files and a prior applicable run. A
   timeout in an existing browser probe is not automatically a code regression,
   but it is not a pass either.
4. Only after identifying a bounded transient failure, rerun failed jobs at the
   unchanged head. Keep the aggregate/final gate in the run; do not rerun all
   green jobs or create a new head just to obtain green checks.
5. Accept the PR only when the rerun's failed job and all dependent aggregate
   gates are successful, and record the run attempt.

The exact head is part of the evidence. A retry on a new commit, a different
artifact, or a different workflow revision is a new qualification and cannot
repair the old evidence.

Useful GitHub CLI/API fallbacks:

- `gh run view RUN --job JOB --log-failed` can be empty while a run is live or
  when logs are not yet exposed; use
  `gh api repos/OWNER/REPO/actions/jobs/JOB/logs` after terminal completion.
- Some `gh run view --json` versions do not expose `attempt`; query the run API
  directly and record its `run_attempt`.
- Poll the same run ID. Do not start another run solely because an observation
  command timed out.

## 4. Treat aggregate failures as evidence failures, not independent defects

If an aggregate qualification job fails because one child result is `failure`,
inspect the child first. Re-running only the aggregate cannot make the child
truthful. Conversely, when the failed child succeeds on the same-head retry,
the aggregate must be observed again before accepting the stack.

Skipped, cancelled, missing, or unknown child results remain non-success unless
the repository's own aggregate contract explicitly classifies them as acceptable.

## 5. Reconcile live events without creating side effects

Provider dispatches and workflow-run events can be duplicated, cancelled, or
arrive after a newer consumer base. Use the event's immutable provider revision,
workflow/run identity, and the trusted controller revision as the idempotency
inputs. A failed shadow reconciliation that stops before promotion is evidence of
fail-closed behavior, not evidence of a successful adoption.

Before replaying an event, inspect the actual repository state for existing runs,
PRs, releases, artifacts, and deployments. Prefer a read-only or shadow replay
when the contract provides one; never replay merely to make a report look green.

### Self-run completion cycle

For `Bundle workflow run was not successful`, compare the consumed artifact's
run ID with the controller's current parent run. A reusable qualification job
may succeed and publish an artifact while the enclosing workflow is still
running. If a downstream job in that same run requires the producer run to be
`completed/success`, it creates a circular completion dependency. Confirm the
IDs, job states, pinned transport check and failed step in actual logs before
classifying this; a retry of the unchanged topology is not a transient repair.

Do not weaken completed-run acceptance or replace real artifact transport with
a mock. A repair needs the owning controller's authorized scope, such as a
properly bound later-run handoff under its existing trust contract. If the
controller is outside the current task, record the defect and next safe action
on the existing provider surface without enabling automation or changing
publication selection.

Report required authority qualification separately from optional shadow
reconciliation. Establish the distinction from the actual workflow/gate contract,
not from whichever result is convenient. Inspect automation mode, authorization,
promotion job, adoption PRs and deployment state. `promotion skipped` and a red
shadow controller are not successful adoption; neither necessarily invalidates
an unrelated, fully qualified maintenance merge. Keep the red transaction visible
in the final report even when the scoped maintenance work is complete.

## 6. Guard the merge itself and prove the result

Immediately before each merge, refresh the PR head, base, mergeability, required
checks, and review applicability. Use the provider's exact-head merge precondition
and explicit merge-commit method. If the head changed, stop and reacquire the
snapshot.

Immediately afterward, verify the PR's `merged` state, merge commit, parent/history
shape, authority ref, and post-merge workflows. A successful merge API response or
green PR run alone is not proof that the default branch now contains the accepted
tree.
