# Audit method

Use this reference when the main skill's causal checklist needs a concrete recording format. Keep it compact; record only facts that affect a decision.

## Constraint register

For each selected finding, use a stable ID and record:

| Field | Required content |
|---|---|
| ID / authorities | Short stable identifier and affected branches |
| Source / enforcement | Canonical file and the actual workflow, ruleset, CLI, or consumer path enforcing it |
| Status | Current, historical/fixed, hypothetical, or unverified |
| Outcome/property | Desired result and the property worth preserving |
| Premise | Operating assumption and its classification |
| Failure/cost | Observed failure or delay; separate inference and missing measurement |
| Counterfactuals | Current-premise fix, premise-relaxed option, structural option when useful |
| Selection | Chosen option and why it dominates the alternatives |
| Residual risk | What remains rejected or exposed and the compensating control |
| Approval/prerequisites | Owner, contract, settings, release, adoption, or evidence prerequisite |
| Verification/recovery | Tests and executing entrypoint; rollback or roll-forward path |
| Benefit/complexity/confidence | Expected direction, mechanisms removed/added, and uncertainty |

Do not use test count, number of checks, or PR age as a latency measurement. A job's occupied runner interval is not wall time; overlapping jobs must not be summed as user wait. When a historical PR body supplies timing, label it as reported evidence unless the run/log was independently inspected.

## Dependency and state map

For each edge, label one of:

- **Technical:** a file, artifact, pin, schema, workflow, or toolchain must exist.
- **Semantic:** one authority owns the meaning or lifecycle of another's data.
- **Authorization:** a person, environment, token, or setting must permit a mutation.
- **Historical:** the order exists because of an old workflow, not a current dependency.

Use immutable source SHAs and named generated projections. Record the effective adopted revision separately from the provider's current branch revision. For review and CI evidence, list all inputs that can change the claim: source/tree/diff, base context, pins, workflow, toolchain, environment, permissions, artifacts, and purpose/scope. Reuse evidence only when the current authority permits it and every material input remains applicable.

## Safety and liveness table

Test at least one scenario for each class relevant to the recommendation:

| Scenario | Expected result |
|---|---|
| Legitimate low-risk change | Finishes through the selected cheap path |
| Sensitive or unknown change | Expands or blocks verification as required |
| Stale head/base/artifact | Rejects only the affected operation and explains the next action |
| Valid transition | Completes after the approved migration order |
| Invalid format/path/digest | Fails closed without accepting a look-alike |
| Missing authorization or credential | Read-only work may continue; mutation/deploy is blocked |
| Unavailable external result | No invented success; independent safe work remains possible |

## Evidence labels

Use `O` for directly observed data, `I` for an inference supported by observations, `P` for a proposal, and `U` for missing or inaccessible evidence. A rule written in a README is not automatically executable; a green aggregate is not proof of a particular job; a platform setting read failure is not “off.”
