# Staged provider publication and handoff

Use this reference when a provider candidate is absent from the active catalog
and adding it would make a Site manifest incomplete.

## Candidate record

For each candidate, retain one stable provider identity, the canonical source
path, semantic role, current status, provider action, tests, and the reason
publication is deferred. Existing sources should be marked for later
publication; a missing source needs an explicit author-and-publish decision.
Do not infer candidate scope from whichever rows happen to remain in a mutable
matrix. Use the architecture's independently declared candidate set.

## Safe sequence

```text
provider semantic source
        ↓
Site build-only staging prerequisite
        ↓
provider catalog candidate qualified against exact staged Site
        ↓
provider landing
        ↓
later Site active promotion
```

The staging change must preserve active catalog/mapping/lock behavior. Provider
qualification must name the exact staged Site revision and staging identifier.
Only the later Site promotion should advance active integrated exposure.

## Handoff ledger

Keep mutable execution state in one stack-tip Work ledger, not a session log in
the repository. Include:

- exact live starting revisions and the immutable architecture revision;
- ordered PR bases, heads, trees, and semantic responsibility;
- every matrix/candidate disposition and stable source identity;
- active-catalog preservation and the Site staging dependency;
- local commands/results and remote run IDs bound to exact heads;
- stale historical failures and their repaired-head evidence;
- review and merge state separately;
- next safe action, stop boundary, blockers, and remaining human action.

At handoff, leave the stack open and unmerged unless a separate landing
authorization exists. A diagnostic whole-stack review is evidence about
architecture/dependency completeness; it is not per-member acceptance or merge
authorization.
