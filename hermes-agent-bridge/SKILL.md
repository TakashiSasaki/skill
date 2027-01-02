---
name: hermes-agent-bridge
description: Interact with and manage Hermes Agent messaging bridge across connected platforms like Telegram, Slack, and local sessions. Use when the user asks to inspect Hermes conversations, read recent messages, send messages to channels or topics, monitor bridge events, or handle execution approval requests.
---
# Hermes Agent Bridge

A skill for interacting with Hermes Agent messaging bridge across external platforms such as Telegram, Slack, and local runtime sessions.

## When to Use

- Inspecting active Hermes conversations, session IDs, or channel targets.
- Reading conversation history and message turns from Telegram topics, Slack threads, or local sessions.
- Sending outbound messages to designated Telegram topics, Slack channels, or user direct messages.
- Monitoring bridge events (new messages, approval requests) via event polling or long-poll waiting.
- Reviewing and responding to pending tool execution or plugin approval requests from Hermes.

## Core Concepts

Understanding Hermes-specific terminology is essential for proper routing:

- **Channel / Target**: An external communication endpoint. Targets follow the format `platform:chat_id` or `platform:chat_id:thread_id` (e.g., `telegram:-1004380197967:15`, `slack:C0CBNSW3DH8`). Telegram topics and Slack threads are individual target endpoints.
- **Session**: A distinct conversation transcript and memory state stored in Hermes state database. Session keys follow the pattern `agent:main:<platform>:<chat_type>:<chat_id>:<thread_id>`. A session persists indefinitely until explicitly reset with `/new` or `/reset`.
- **Bot Persona & Self-Echoes**: The bridge operates through the Hermes bot account on each platform. Calling `messages_send` posts a message from the bot into the chat room. Hermes automatically ignores messages sent by its own bot to prevent infinite self-echo loops. Do not attempt to use `messages_send` as a mechanism to prompt Hermes Agent for answers.

## Workflows

### 1. Discovery and Inspection

To inspect connected platforms and discover active session keys:

- List available destination targets with `channels_list`. Filter by platform name if needed (e.g., `platform="slack"` or `platform="telegram"`).
- List active conversation sessions with `conversations_list`. This provides `session_key`, `platform`, `chat_type`, `display_name`, and timestamp.
- Retrieve full conversation details for a specific thread using `conversation_get(session_key=...)`.

### 2. Reading Conversation History

To review recent messages, user questions, or Hermes assistant responses:

- Call `messages_read` with `session_key` and optional `limit`.
- Messages return in chronological order with `role` (`user`, `assistant`), `content`, and `timestamp`.
- Use `attachments_fetch` with `session_key` and `message_id` to inspect non-text media (images, files) attached to a specific turn.

### 3. Sending Outbound Messages

To post messages to a platform conversation:

- Always confirm target and exact message content with the user before sending outbound communications.
- Use `messages_send(target=..., message=...)`. Provide the target identifier obtained from `channels_list` (e.g., `telegram:-1004380197967:15`).

### 4. Event Monitoring

To observe live conversation activity without continuous querying:

- Call `events_poll(after_cursor=...)` to retrieve recent events since a known cursor.
- Use `events_wait(after_cursor=..., timeout_ms=30000)` for near real-time blocking notification of incoming events.
- Handled event types include `message`, `approval_requested`, and `approval_resolved`.

### 5. Managing Permissions and Approvals

When Hermes pauses on potentially sensitive tool executions (e.g. recursive delete, shell scripts):

- Check for open requests with `permissions_list_open`.
- Review the pending execution details and prompt the user for approval.
- Call `permissions_respond(id=..., decision=...)` where decision is `allow-once`, `allow-always`, or `deny`.

## Gotchas

- **Do Not Prompt Hermes via Bridge**: `messages_send` posts into external platform rooms as the bot. It does not trigger an LLM inference turn from Hermes Agent.
- **Always Confirm Before Sending**: Sending external messages to Slack or Telegram modifies external state and contacts real users. Get explicit user confirmation on destination and message body before invoking `messages_send`.
- **Topic and Thread Isolation**: In Telegram forum supergroups and Slack channels, every topic or thread maps to an independent session key. Always use the full identifier including thread ID to target the correct thread context.
