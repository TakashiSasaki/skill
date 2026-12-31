---
name: work-process-retrospective
description: "Create concise, evidence-based retrospectives of failures and experiments when a user asks to capture what went wrong, what was tried, and what should be reused."
---

# Work Process Retrospective

Use this skill when the user asks to document failed attempts, false starts, debugging paths, experiments, or lessons learned from a task. It produces a useful record; it does not replace continuing the underlying task when work is still authorized and possible.

## Build the record from evidence

- Reconstruct only the relevant sequence from observable inputs and outputs: user constraints, commands or actions, tool results, changed artifacts, and final state.
- For each meaningful attempt, distinguish what was tried, what happened, what the evidence established, and what changed next.
- Separate an unsuccessful experiment from a product defect, expected rejection, environment or connector failure, mistaken assumption, and successful recovery. State a root cause only when evidence supports it; label unresolved explanations as hypotheses.
- Include successful steps only when they explain the recovery or prevent a misleading account. Keep the record shorter than a raw transcript.
- Preserve exact identifiers, timestamps, exit statuses, and error text when they help reproduce or verify an event. Summarize routine output.

## Extract reusable lessons carefully

- State the condition under which a lesson applies and the concrete action it suggests.
- Generalize only when the event exposes a real invariant or a repeated pattern. Keep one-off mistakes as incident facts instead of turning them into universal rules.
- Record both the corrective action and its verification. If the issue remains open, say what is unresolved and what evidence or decision is still needed.
- Avoid blame, hindsight certainty, and claims that a fix worked without confirming evidence.

## Keep the account safe and scoped

- Describe observable reasoning and decisions; do not provide private chain-of-thought or invent internal motives.
- Omit or redact credentials, tokens, personal data, and unrelated sensitive details.
- Follow the user's requested format and destination. If neither is specified, provide a concise summary in the conversation rather than creating a file or modifying another skill or repository.
- For an ongoing task, record interim findings without interrupting authorized work; update the outcome when new evidence arrives.

## Suggested format

Use only the sections that help the reader:

1. **Goal and scope** — what was being attempted and the relevant constraints.
2. **Attempts and outcomes** — action, observable result, evidence, and next adjustment.
3. **Cause and recovery** — verified cause, what resolved it, and how the result was checked.
4. **Reusable lessons** — context-specific practices supported by the event.
5. **Open items** — unresolved risks, needed decisions, and next steps.

For a small task, a few bullets are enough. Do not force this structure when the user's requested format is clearer.
