---
name: agy-mcp-project-job-provenance
description: >-
  Verify job provenance, local conversation binding, effective model reporting,
  and local-vs-cloud sync receipt truth when delegating or inspecting jobs via
  agy-mcp. Use when checking delegated job outcomes, diagnosing missing local
  conversations, or reporting sync status without restarting daemons.
---

# agy-mcp Project Job Provenance & Sync Receipt Guardrails

Use this skill when inspecting delegated `agy-mcp` jobs, verifying whether a job
created or updated a local conversation, or reporting `local_vs_cloud` status.

## 1. Preflight & Non-Interference

1. Confirm the explicit target `cwd` for any job submission; never rely on an
   inherited supervisor working directory.
2. **Do NOT restart** `agy-mcp-sync` or any background sync daemon without
   explicit operator authorization.
3. Inspect job and conversation state using read-only queries first.

## 2. Provenance & Local Conversation Binding

1. **Project ID does not guarantee local binding**: A job's reported project ID
   or workspace metadata only records what was requested or tagged; it does not
   prove the conversation is bound locally or visible in the local store.
2. **Verify against conversation endpoints**: Always cross-check job status and
   trajectory metadata against `list_conversations` and `get_conversation` (or
   the local conversation API) before claiming a conversation exists locally.
3. **Separate requested vs. effective model**:
   - `requested_model` is the CLI flag/parameter passed at submission.
   - `effective_model` and `effective_model_source` come from post-execution
     metadata. If unavailable, report `effective_model: null` and
     `effective_model_source: "unknown"` rather than inferring from the request.

## 3. `local_vs_cloud` Truth & Sync Receipt Caveat

Report local execution state and cloud sync state separately:

- **Local state**: Whether the local job process exited cleanly, trajectory
  steps exist, and `get_conversation` resolves the conversation locally.
- **Cloud state**: Whether a confirmed cloud sync receipt exists.
- **Sync receipt caveat**: Local completion (`done`) does **not** guarantee
  durable cloud sync. Pending cloud receipts can lag behind local trajectory
  completion or remain queued, and may require a manual daemon refresh (only
  when authorized). Never promise durable cloud sync or remote visibility
  without a confirmed receipt.

## 4. Read-Only Verification Commands

```bash
# 1. Check active run-job processes without modifying state
pgrep -af "agy-mcp run-job" || echo "no active run-job"

# 2. Inspect local HTTP health/readiness if configured (placeholder port)
curl -fsS http://127.0.0.1:<port>/healthz || true

# 3. Check for binary/daemon inode mismatch (deleted executable) read-only
ls -l /proc/$(pgrep -f "agy-mcp sync-worker" | head -n1)/exe 2>/dev/null || true
```

## 5. Rollback & Safe Recovery

- If a job's provenance or local binding is unverified, report it as
  **unverified / local-only** rather than retrying destructively.
- If a sync worker shows a `(deleted)` executable or binary mismatch, queue a
  controlled restart of the sync service only after active jobs drain and
  operator authorization is granted.

## 6. Unresolved Risks & Limitations

- SQLite/CLI job summaries can lag behind trajectory step files.
- Pending cloud sync receipts cannot be verified as durable until the sync
  worker acknowledges them; network or auth interruptions leave receipts queued.
