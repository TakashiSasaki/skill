# Browser and PWA failure triage

Use this reference after a real-browser or PWA job fails in a workflow whose
applicability and artifact provenance are under review.

## Preserve the evidence frontier

Record the exact PR head, workflow run and attempt, failed job, artifact ID and
digest, producer job, and artifact timestamps before rerunning anything. Fetch
the job log directly when the aggregate run view does not expose useful failure
output. Keep the original artifact; do not let a rerun silently substitute a
new build.

## Classify the failure

- **Contract/provenance failure:** a manifest, identity, digest, source pin,
  archive safety check, or applicability decision is wrong. Fix the contract
  and add a regression case.
- **Deterministic browser failure:** the same assertion fails with the same
  retained payload. Inspect the implementation and test path; do not relax the
  browser gate.
- **Intermittent runner/browser failure:** a retained immutable payload passes a
  same-job rerun or an isolated diagnostic, with no source or provenance change.
  Report it as intermittent and retain the run IDs; do not call the original
  failure a code fix.

Service Worker/PWA activation failures often need this evidence because a
runner can lose a race without changing the payload. A passing rerun supports a
flake diagnosis only when it uses the same artifact and exact source/head.

## Safe follow-up

Prefer, in order:

1. inspect the failed assertion and browser console/log;
2. rerun the failed job or attempt against the same immutable artifact;
3. run a manual or diagnostic browser check against that retained payload when
   the normal workflow cannot expose the needed observation;
4. change code, timeout, or classifier only when the evidence identifies a
   deterministic defect or an explicit contract gap.

If the workflow cannot retain or identify the same payload, the result is
evidence-insufficient. Do not use a green run from a different build to close
the original failure.
