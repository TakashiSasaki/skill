---
name: immutable-source-closure
description: Verify Git-backed immutable source manifests by proving a full commit identity, canonical paths, exact blob identities, and fail-closed handling of tags, replacement refs, missing objects, and mutable fallback. Use for source.json-style pins and their consumer closure.
---

# Immutable source closure

Use this skill when a repository adopts a canonical document or skill through a
`source.json`-style manifest, especially when several independent consumers must
resolve the same immutable snapshot. It verifies object identity and reference
closure; it does not decide whether the source is reviewed, approved, or suitable.

## Verify the contract

- Read the existing manifest schema and validator first. Do not invent fields or
  silently accept fields the schema does not define.
- Keep separate pins for the canonical maintenance source, shared individual-PR
  gate, and generator/toolchain. A matching SHA is not evidence that any of them
  was reviewed or adopted.
- Require the source repository identity, a complete lowercase object ID, canonical
  repository-relative paths, and expected Git blob IDs. Verify each path against the
  exact commit object, not against the consumer worktree or a mutable branch.
- Resolve companion documents referenced by the canonical skill from the same
  immutable snapshot unless the contract explicitly names another immutable pin.
  Check the whole reference closure needed by the consumer.
- Establish where the expected revision/blob values get their authority. A
  consumer manifest and fetched snapshot agreeing with each other proves
  consistency, not that they contain the required trusted implementation. Where
  the adoption contract fixes an expected planner/rule/blob or reviewed source,
  compare against that independently established binding in every production
  verification path. Do not replace the current trust root with candidate claims.

## Fail closed

Use the bundled `scripts/verify_git_source.py` for the local Git object checks when
the repository's schema can supply its arguments. It sets
`GIT_NO_REPLACE_OBJECTS=1`, requires a full commit object (not an abbreviated ID or
annotated tag), validates canonical paths, requires blob objects, and compares the
actual blob IDs exactly. A missing object, malformed ID, path traversal, blob
mismatch, or mutable/non-commit reference is blocked; never fall back to `latest`,
the current branch, a consumer copy, or an unverified network download.

Network retrieval and offline verification are separate. If the object is already
available locally, that is sufficient only after the same immutable identity and
blob checks pass. Verify the remote repository identity separately when the active
contract requires it.

Missing local objects alone are not a terminal blocker when the contract permits
safe retrieval from the verified repository. Fetch the exact immutable object,
then repeat the same commit/path/blob checks; never turn a missing object into a
mutable fallback. The bundled checker is an object-consistency helper, not proof
of remote origin, trust selection, independent review, or live adoption.

## Consumer closure

For every consumer, check that its manifest points to the revision and expected
closure required by its own adoption contract, that its thin shim resolves the pinned content,
and that no same-named consumer file can shadow the canonical relative reference.
Test success, malformed/missing/mismatched fixtures, mutable fallback rejection,
and a source change that invalidates the affected pins/evidence. Do not impose
identical revisions on separate gate/toolchain bindings or on an explicitly
staged self-adoption source. Keep these
offline fixtures separate from live network checks.

Bind the verification receipt to the manifest bytes and the trusted expected
binding actually checked. A later manifest edit invalidates that receipt even
if its pathname is unchanged. Report successful candidate resolution separately
from adoption at the live authority entrance.

Use the script's exit status as a verification result, not as adoption approval.
Report the source revision, each verified path/blob pair, repository identity,
consumer manifests, and any separately pinned gate/toolchain revisions.
