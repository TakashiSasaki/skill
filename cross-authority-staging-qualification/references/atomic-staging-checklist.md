# Atomic staging checklist

Use this reference when a compatibility build must stage two or more provider publications together.

## Required success path

- Select an explicit ordered ID list.
- Load and validate every mapping before writing.
- Apply all selected mappings to an in-memory manifest and locale model.
- Validate the combined model using the ordinary Site validators.
- Commit the prepared files to the disposable qualification root.
- Run provider-dependent tests and downstream assembly against that same root.

## Required failure paths

The materializer should leave both target files byte-for-byte unchanged when:

- any ID is unknown or empty;
- an ID is selected twice;
- a selected publication key, destination, title, or localized label conflicts with another selected mapping;
- a mapping is already active;
- an insertion anchor is absent;
- combined manifest or locale validation fails;
- the second file replacement raises an I/O error.

For the last case, test that the first replacement is restored, a concurrently changed target is not overwritten during rollback, and operation-owned temporary files are removed.

## Required workflow checks

Add a workflow-level regression that inspects the actual reusable workflow contract:

- the staged copy is created before provider-dependent integration tests;
- the selected IDs are explicit and complete;
- the integration tests read the staged root;
- preparation, translation publishing, and downstream validators use the same root/locale overlay;
- no-staging builds preserve the active publication path;
- deployment jobs do not consume build-only staging.

## Failure interpretation

`translation link does not resolve to a published canonical document` during provider integration usually means one of:

1. the provider catalog/translation identity is wrong;
2. the selected Site mapping is missing or incomplete;
3. the mapping exists but is materialized after the test reads the manifest;
4. the test reads a different manifest than the one later assembled.

Prove which case applies from the exact checkout and call graph before editing. A staging ID supplied to a later build step does not fix case 3 or 4.
