---
name: webmux-web-companion
description: Prioritize Google Search first for everyday web lookups, recent updates, and known Web URLs, and selectively escalate to Webmux (webmux_search, webmux_read, webmux_inspect) only when Google Search results are thin, outdated, or insufficient—or when the task specifically requires X/Twitter access (posts, threads, Japanese realtime reactions, trends), direct PDF/full-text extraction, image OCR, or structured DOM inspection.
---
# Webmux Web Companion

## Summary

Treats `google:search` as the default primary retrieval tool—even when a known Web URL is provided—and selectively escalates to Webmux (`webmux_search`, `webmux_read`, `webmux_inspect`) when bound in the current turn and needed for deeper extraction, multi-engine verification, X/Twitter access, or OCR/DOM inspection.

## When to Use

- Everyday factual lookups, release notes, firmware updates, outage checks, or recent news where `google:search` runs first and Webmux serves as a targeted fallback or corroboration layer.
- A user shares a Web URL (or URL + title) for summarization or verification: check via `google:search` first, then read the full page via `webmux_read` only if search snippets are insufficient or verbatim details are required.
- X (Twitter) posts, threads, `@handles`, Japanese realtime reactions, or current X trends.
- Direct PDF full-text reading, image OCR, or structured DOM extraction.

Do not use this skill when a dedicated workflow fits better, such as in-depth article/thread analysis (`article-deep-explainer`) or multi-stage Canvas report generation (`deep-researcher`).

## Steps

### 1. Prioritize Google Search & Check Webmux Binding

Always start general web lookups, recent-update checks, and known Web URL inspections with `google:search`, then check active tool declarations in the current turn before invoking Webmux.

- **Default (Google-first, including known Web URLs)**: Run `google:search` first (using keywords, URL, title, slug, or domain). If `google:search` already provides clear, verifiable primary information sufficient to answer the prompt, do not call Webmux unnecessarily.
- **When `webmux_*` IS bound in the current turn**:
  - **Escalate from `google:search`** to `webmux_read(target=...)` (for a known Web URL) or `webmux_search` (for broader/multi-engine/Japanese realtime coverage) only when Google Search snippets are thin, outdated, blocked, missing verbatim details (e.g., tables, code, exact quotes, multi-section docs), or show single-engine bias.
  - **Use Webmux directly on the first step** only for targets `google:search` cannot reliably fetch: X/Twitter status URLs, threads, `@handles`, Japanese realtime X posts, X trends, direct PDF URLs requiring full-text reading, image OCR / DOM extraction (`webmux_inspect`), or when the user explicitly requests direct Webmux retrieval.
- **Do NOT call `retriever:expand_tools` with `webmux_*` names**: Custom MCP servers are bound directly by the host environment and return `not_found` in `retriever:expand_tools`.
- **When `webmux_*` is NOT bound in the current turn**: Do not guess or invent tool names. Gather verifiable information with `google:search` (and any built-in browsing tool only if declared in the current turn), explicitly note that Webmux was not bound, and briefly mention that re-sending with `@Webmux` binds it for direct full-page, PDF, or X retrieval.

### 2. Known URL / URL + Title & Insufficient-Retrieval Escalation

When the user provides a URL (or URL + title):

- **For standard Web URLs**:
  1. Run `google:search` first (using the URL, title, slug, or domain) to see whether accessible summaries, official pages, or authoritative snippets already answer the request.
  2. If `google:search` is insufficient (missing body details, paywall/block, stale snippet, or verbatim verification needed):
     - **If Webmux IS bound**: Call `webmux_read(target=...)` directly on the exact URL (do not run `webmux_search` to look up a URL you already have). For long pages (`has_more: true`), use `detail='outline'` with `section_id`, or pass the returned 64-char hex `document_id` in `target` (there is no separate `document_id` parameter) with `offset`. If dynamic rendering or layout noise limits `webmux_read`, escalate to `webmux_inspect` (`mode='selector'` with `selector`, `mode='json'` with `json_schema`, or `mode='ocr'`) and supplement with `webmux_search` / `google:search` for corroborating primary sources.
     - **If Webmux is NOT bound**: Never fill missing body text by guessing. Report what `google:search` confirmed, state the unverified scope, and note that adding `@Webmux` enables direct retrieval.
- **For X/Twitter URLs, `@handles`, or direct PDF links**:
  - **If Webmux IS bound**: Call `webmux_read(target=...)` directly (`detail='conversation'` for X threads + replies; `detail='auto'` for `@handle` profile+timeline; `force_refresh=true` when cached X data may be stale). Note that X reads automatically fall back to Yahoo! Realtime Search on failure.
  - **If Webmux is NOT bound**: Supplement via `google:search` without fabricating unseen post/PDF text, and note the `@Webmux` option.

### 3. Route by Task Type

Pick the smallest accurate combination of tools to minimize latency and unnecessary calls.

- **General lookup, recent updates, or known Web URL**: Run `google:search` first. Escalate to `webmux_read(target=...)` for an exact Web URL when full text is needed, or to `webmux_search(query=..., scope='auto', time_range=...)` when multi-engine or Japanese X corroboration is needed.
  - Note on `webmux_search`: `scope='auto'` already queries SearXNG and Yahoo! Realtime in parallel for Japanese text, `#hashtags`, and `@handles` (use `scope='both'` mainly to force parallel Yahoo! Realtime on English-only queries). Omit `engines`, `categories`, and `language` on Japanese queries unless intentionally overriding the automatic `japanese_web_profile`. `time_range` applies to SearXNG only; `sort` and `oldest_tweet_id` apply to Yahoo! Realtime only.
- **X trends or Japanese realtime reactions**: Call `webmux_search(scope='x_trends')` for current trends, or `webmux_search(query=..., scope='realtime', sort='latest')` for chronological posts.
- **Batch URL/X reading (when direct reading is needed)**: Pass up to 10 items via `webmux_read(targets=[...])`.
- **Images, charts, media, or structured DOM data**: Call `webmux_inspect` with required `url` and `mode`:
  - `mode='ocr'` (recommended `lang='eng+jpn'`; optional 1-based `photo_index` for multi-image X posts)
  - `mode='media'` (X media URLs; `include_inline=false` by default)
  - `mode='selector'` (requires `selector`; use `scope='main'` and `skip_empty=true` to reduce noise)
  - `mode='json'` (requires `json_schema`; optional `selector` base and `skip_empty_items=true`)
  - `mode='screenshot'`, `'pdf'`, or `'html'` when visual/raw inspection is needed.

### 4. Synthesize with Explicit Sources

- Clearly distinguish between `google:search`-verified information, directly read primary content (`webmux_read` / `webmux_inspect`), and unverified scope (paywalled, login-gated, or truncated sections).
- Include explicit source URLs for every key claim, post, or document referenced.

## Gotchas

- Never pass `webmux_*` tool names to `retriever:expand_tools` (custom MCP servers are bound by the host environment and return `not_found`).
- When continuing a saved Crawl4AI document in `webmux_read`, pass the 64-char hex `document_id` in `target`—there is no `document_id` parameter.
- In `webmux_inspect`, always provide `url` and `mode`, plus `selector` for `mode='selector'` and `json_schema` for `mode='json'`.
- When escalating a known Web URL to Webmux, call `webmux_read(target=...)` directly rather than searching for that URL in `webmux_search`.
- Keep responses focused and lightweight; escalate to multi-hop analysis only when asked.
