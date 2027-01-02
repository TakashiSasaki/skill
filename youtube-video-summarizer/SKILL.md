---
name: youtube-video-summarizer
description: Summarize YouTube videos with detailed explanations, a structured timeline of chapters and timestamps, in-depth exploration of referenced materials, and archiving YouTube video conversations into structured Japanese Google Docs on Google Drive. Use whenever a user provides a YouTube video URL or title, asks to explain, summarize, or analyze a YouTube video, or asks to document a YouTube video conversation into Google Docs.
---
# YouTube Video Summarizer & Archiver

Summarize YouTube videos by providing a detailed explanation of the content along with a chronological timeline of key topics, timestamps, and thorough investigation of any cited or linked resources. Also supports archiving YouTube video Q&A conversations into standalone Japanese Google Docs on Google Drive.

## When to Use

- A user provides a YouTube video URL (e.g., youtube.com/watch?v=..., youtu.be/...) or video title.
- A user asks to summarize, explain, review, or analyze a YouTube video.
- A user requests timestamps or a chapter-by-chapter timeline for a video.
- A user asks to document/archive a YouTube video or a conversation about a YouTube video into Google Docs.

## Steps for Video Analysis & Summarization

1. Retrieve Video Information & Transcript:
   - Use `youtube_mcp:get_video_transcript` (passing `question` when answering a specific question) and `youtube_mcp:get_video_details` with the video URL and ID.
   - Inspect the transcript and metadata (title, channel, duration, chapters, description).

2. Inspect Referenced Content & Citations:
   - Identify any external links, cited papers, primary sources, or referenced articles mentioned in the video description or spoken in the video.
   - Access and inspect those external resources using `google:search` / `google:browse`. Whenever **Webmux** (`webmux_search`, `webmux_read`, `webmux_inspect`) is bound in the current turn, proactively use it alongside Google Search without waiting for `@Webmux` (especially `webmux_read(targets=[...])` for batch URLs, PDFs, or X posts, and `webmux_search` for broader background verification). Use `web_browser_agent:actuate` for JS-heavy pages.

3. Draft a Detailed Content Overview:
   - Provide a clear, thorough explanation of the core themes, arguments, facts, or narrative presented in the video.
   - Synthesize the video's arguments with the referenced sources and background materials to provide deep context.
   - Highlight key takeaways, specific claims, and creator insights, clearly distinguishing video claims from external sources and AI inferences.

4. Construct a Structured Timeline:
   - Review chapters and timestamps throughout the transcript to identify topic transitions and key segments.
   - Format the timeline chronologically with timestamps (e.g., `[mm:ss]`).
   - For each timestamp, give a concise description of what is covered in that section.

## Steps for Documenting into Google Docs

When asked to archive or document a YouTube video conversation into Google Docs:

1. **Scope & Attribution**:
   - Cover only the turns from the first user prompt up to just before the documentation request, without running unnecessary new external searches.
   - Clearly distinguish: (a) user questions/inputs, (b) facts/claims from the YouTube video or transcript, (c) facts from external sources/articles, and (d) AI explanations or inferences.
   - Never fabricate timestamps or claim independent verification of items not directly checked in the session.

2. **Document Structure (Native Google Docs Formatting)**:
   - Create **one** empty Google Doc via `drive:create_file` (`mime_type: "application/vnd.google-apps.document"`, `text_content: ""`), then populate it via `docs_agent:call`. Never create duplicate/V2 files on failure; inspect and edit the same document ID.
   - Use native Google Docs paragraph styles (strip raw Markdown syntax like `**`, `[text](url)`, `|`):
     - Document title: `TITLE`
     - 5 main sections (`HEADING_1`): `キーワード`, `概要`, `論点` (with `HEADING_2` subsections by topic, never a turn-by-turn table), `出典`, `未収録・未確認事項`.
   - In `出典`, place each source description followed by a standalone normal paragraph containing only the complete, exact URL (preserving query parameters such as `?si=...` and timestamp parameters like `&t=...`) with a clickable link attribute on the entire URL string. Never place URLs inside table cells.
   - In `未収録・未確認事項`, separate `保存上の不足` and `元会話時点の未確認`.

3. **Post-Save Verification**:
   - Always read back the saved Google Doc via `drive:read_file_content` to verify headings, content completeness, numbers, and clickable URLs. Fix any discrepancies in-place on the same document ID.

## Gotchas

- If a video does not have captions or a transcript available, state that clearly and use metadata or search (`google:search`, plus `webmux_search` when Webmux is bound in the current turn) to summarize.
- Ensure timestamps accurately reflect the transcript segments; do not invent chapter timestamps if none are present.
- Always check video description links or cited sources to provide comprehensive explanations.
- Do not call `retriever:expand_tools` with `webmux_*` names (custom MCP servers are bound directly by the host environment and return `not_found` there). If Webmux is not bound in the current turn and referenced X posts or PDFs cannot be read directly, note them clearly as unverified.
