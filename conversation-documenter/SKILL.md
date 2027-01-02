---
name: conversation-documenter
description: Document and archive conversations comprehensively into a structured Google Doc. Use this skill MANDATORILY whenever the user asks to save, document, record, or summarize an entire conversation, discussion, or meeting (e.g., 'この会話セッション全体の内容を整理してドキュメントにしてください', 'ドキュメント化して', '会話をまとめてドキュメントにして', '会議の記録をGoogleドキュメントにして', '会話の保存やドキュメント化を指示されたとき'). ALWAYS create a Google Doc in Google Drive and return its link; NEVER merely output the text in the chat.
allowed-tools: drive docs_agent
---
# Conversation Documenter

Synthesizes and documents entire conversations into comprehensive, structured Google Docs with full context, chronological flow, decisions, Q&A, embedded images, key code snippets, and rendered mathematical equations accompanied by raw copyable LaTeX captions.

## Critical Mandate

**ALWAYS create a Google Doc in Google Drive**: When this skill triggers, you MUST create an actual Google Doc file in Google Drive using `drive:create_file` and edit it with `docs_agent:call`. You must NEVER fulfill the request merely by outputting the document text into the chat. The user expects a persistent Google Doc link.

## When to Use

  - User asks to document, record, or organize the conversation into a document (e.g., "この会話セッション全体の内容を整理してドキュメントにしてください", "この会話をドキュメント化して", "議論の流れと決定事項をドキュメントにして", "会話の保存やドキュメント化").
  - User wants a comprehensive archive of a discussion rather than a brief summary.
  - User needs a structured record including background, flow, decisions, resolved issues, open questions, code, images, and math formulas.
  - User asks to turn a long, multi-topic thread into a permanent Google Doc.

## Workflow

### 1. Analyze and Plan

1.  Review the entire conversation history from the start.
2.  Extract all core elements:
      - Primary purpose and background of the discussion.
      - Chronological flow and key transition points.
      - Agreed decisions and conclusions.
      - Questions asked and how they were resolved.
      - Unresolved issues, unknowns, and deferred topics.
      - Concrete next actions and follow-up steps.
      - All shared images (both user uploads and agent-generated visuals).
      - Important code blocks, distinguishing final adopted implementations from exploratory trials.
      - All mathematical formulas and equations expressed in LaTeX.
3.  Formulate an execution plan. If the conversation is long or complex, plan to populate the document in multiple incremental append passes to prevent truncation or skipped details.

### 2. Initialize the Document in Google Drive

1.  Create a new Google Doc using `drive:create_file` with `mime_type: 'application/vnd.google-apps.document'`.
2.  Name the document descriptively (e.g., "[Topic] Discussion Record - YYYY-MM-DD").
3.  Retain the newly created `document_id`.

### 3. Populate Content Incrementally

For dense or long conversations, execute multiple appending steps to avoid hitting generation limits and ensure total completeness:

1.  **Header and Overview Pass**:
    
      - Insert document title, date, participants (if known), and Discussion Objective and Background.
      - Set up the initial table of contents or section outline.

2.  **Flow and Progression Pass**:
    
      - Detail the chronological development of the discussion.
      - Outline the evolution of ideas, trade-offs discussed, and context behind pivots.

3.  **Decisions and Q&A Pass**:
    
      - Document all finalized decisions, agreements, and rationale.
      - List questions raised during the conversation and their specific resolutions.

4.  **Code and Technical Details Pass**:
    
      - Include critical code blocks, configurations, or shell commands.
      - Label code blocks with language and purpose.
      - Clearly identify final working solutions versus intermediate trial snippets.

5.  **Visuals and References Pass**:
    
      - Embed relevant images and diagrams using their exact file reference names via `docs_agent:call`.
      - Add descriptive captions and context explaining why each image was shared.

6.  **Mathematical Equations Pass**:
    
      - For mathematical equations and LaTeX formulas, render the equation as an image to prevent broken rendering in Google Docs.
      - Embed the formula image cleanly in the document.
      - Immediately below each formula image, append a copyable monospace caption with the exact raw LaTeX expression: `LaTeX: <raw_latex_code>`. This guarantees both visual fidelity and effortless reusability.

7.  **Open Questions and Next Steps Pass**:
    
      - List unresolved questions, blockers, and topics requiring further investigation.
      - Enumerate concrete next actions, owners, and targets.

Always specify append behavior explicitly in `docs_agent:call` to preserve earlier sections and prevent overwriting.

### 4. Review and Deliver

1.  Verify that all key discussion topics, questions, code snippets, images, and math formulas from the conversation are included.
2.  Deliver the final response to the user with a clickable link to the generated Google Doc: `[Document Title](https://docs.google.com/document/d/{document_id}/edit)`.
3.  Provide a brief, neutral overview of what was documented.

## Gotchas

  - **Do NOT just reply with text in the chat**: You MUST call `drive:create_file` and create a real Google Doc.
  - Do not condense everything into a high-level summary. The goal is a comprehensive record that allows full reconstruction of the discussion.
  - For long conversations, do not try to write the entire document in one single call. Break it into iterative append calls to ensure thoroughness.
  - When calling `docs_agent:call`, explicitly instruct it to preserve existing content and append new sections.
  - When inserting images, use the exact verbatim file references from the context.
  - Never paste raw complex LaTeX expressions as plain text without proper formatting or rendering, as Google Docs does not natively render LaTeX syntax. Always provide the formula image paired with the raw copyable LaTeX code underneath.
  - Distinguish final working code from buggy or exploratory attempts so future readers know what to use.
