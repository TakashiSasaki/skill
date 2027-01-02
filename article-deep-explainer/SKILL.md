---
name: article-deep-explainer
description: Explain and analyze online articles, news, publications, and X (Twitter) posts in depth—including when the user provides only a URL or only a URL and title—by dynamically selecting and combining Google Search/Browse, Webmux (unifying SearXNG, X Scraper, Crawl4AI, and Yahoo! Realtime Search), and Web Browser Agent to inspect posts, context, referenced links, related tweets, community reactions, and primary sources, with structured fallback retrieval on fetch failures and explicit source URL citations.
---
# Article Deep Explainer

Analyze and provide detailed explanations of online articles, reports, publications, and social media posts (X/Twitter) by thoroughly investigating the original post, its primary sources, citations, referenced documents, external links, community reactions, and related discussions/tweets across multiple sources.

## Step 0: Check Current-Turn Webmux Binding & Dynamic Tool Selection

**Webmux** (`webmux_search`, `webmux_read`, `webmux_inspect`) is a custom MCP server that unifies **SearXNG Search**, **X Scraper**, **Crawl4AI HTTP Adapter**, and **Yahoo! Realtime Search**. Prefer **Webmux** alongside Google Search/Browse rather than calling those underlying MCP servers individually.

- **Check active tool declarations in the current turn first**:
  - **If `webmux_*` tools are bound in the current turn**: Use them proactively without waiting for user `@`-mentions.
  - **Do NOT call `retriever:expand_tools` with `webmux_*` names**: Custom MCP servers are bound directly by the host environment and return `not_found` in `retriever:expand_tools`.
  - **If `webmux_*` tools are NOT bound in the current turn**: Do not guess or invent tool names. Gather what is verifiable via `google:search` (and any available built-in browsing tool), clearly disclose the retrieval path and unverified scope (that Webmux was not bound in this turn, so direct X post or Crawl4AI full-page retrieval was unavailable), and briefly note that re-sending with `@Webmux` binds it reliably.
- **Tool Selection Criteria**:
  - **X (Twitter) Posts, Threads, Replies & Media**: When Webmux is bound, start directly with `webmux_read(target=<url_or_id>, detail='conversation')` to fetch the unrolled thread, top replies, and media metadata in one call (use `detail='auto'` for `@handle` profiles). Use `webmux_inspect(url=<image_url>, mode='ocr', lang='jpn+eng')` or `mode='media'` when important charts/text appear in images. Always specify `mode` explicitly when calling `webmux_inspect`. Avoid starting with standard web browsers on `x.com` / `twitter.com` URLs (frequent HTTP 403).
  - **Web Search & Real-Time Reactions**: Combine `google:search` (high freshness, mainstream news) with `webmux_search` (`scope='auto'` or `'both'` runs SearXNG + Yahoo! Realtime Japanese X posts in parallel; `scope='web'` for SearXNG only; `scope='realtime'` for Japanese X reactions; `scope='x_trends'` for current X trends).
  - **Full-Text Article & PDF Extraction**: Choose dynamically between `webmux_read` (single `target` or batch `targets` up to 10 URLs via Crawl4AI Markdown extraction, PDF reading, and `detail='outline'` + `section_id` paging) and Google Browse / Web Browser Agent (for heavy interactive JS pages).

## Core Principle: URL-Only / URL + Title Rule & Autonomous Adaptive Escalation Pipeline

When the user provides **only a URL** or **only a URL and title** (with no extra prompt instructions), treat it as a request to retrieve, verify, and thoroughly explain that content and its referenced sources. Whenever a primary fetch fails, hits HTTP 403 / login / paywall, or yields thin snippets, automatically escalate to complementary retrieval within the same flow:

- **When Webmux IS bound**:
  1. **Stage 1 — Optimal Primary Retrieval & Fetch Fallback**:
     - X posts/threads: `webmux_read(target=..., detail='conversation')` (falls back automatically to Yahoo! Realtime on scraper failure).
     - Web articles/PDFs: `webmux_read(target=...)` (or built-in browse if available). If blocked, JS-heavy, or partially truncated (e.g., login wall on page 2), escalate to `webmux_inspect` (`mode='selector'` / `'json'` / `'ocr'`) or Web Browser Agent, and supplement missing parts via Stage 2.
  2. **Stage 2 — Cross-Source Verification & Community Reactions**:
     - Run `google:search` and `webmux_search` together to verify claims/statistics, locate original primary articles (e.g., English originals of translated articles), check primary announcements, and capture real-time X community reactions and counterarguments.
  3. **Stage 3 — Deep Primary Source Reading**:
     - When snippets lack exact numbers, methodology, or quotes, call `webmux_read(targets=[...])` in a single batch on 2–3 key primary sources (official reports, system cards, papers, original articles) before synthesizing.
- **When Webmux is NOT bound**:
  1. Attempt direct reading with any available built-in browser tool; if unavailable or blocked, immediately fall back to `google:search` using the URL, title, and domain to retrieve summaries, English originals, official announcements, and secondary coverage.
  2. Never fabricate or extrapolate unretrieved body text. Explicitly state the retrieval method (direct fetch vs. search supplementation), list unverified sections (e.g., login-gated pages or unreadable body), and note that re-sending with `@Webmux` enables direct full-page/X retrieval.

## When to Use

- A user provides only an article URL, blog post, editorial, tech report, or X (Twitter) post/thread URL—or only a URL and title—with no additional prompt text.
- A user shares an article, publication, or tweet and asks for a detailed explanation, analysis, background context, or public reactions on X (Twitter).
- A user asks to check reactions, buzz, or discussions on X (Twitter) regarding a news topic or article.

## Synthesis & Citation Requirements

1. **核となる結論・背景・争点の整理**: 投稿・記事の要旨に加え、Stage 2〜3 で得た一次データや反論・課題を統合してバランスよく解説する。
2. **生の声の引用**: 重要な発言、公式見解、X上の代表的なリプライは引用（`>` blockquote）や具体的なアカウント・リンク付きで示す。
3. **出典URLの明記**: 参照した元ポスト、リプライ、一次レポート、論文、報道記事のURLをすべてインラインリンク（および必要に応じて生URL）で明記する。
4. **取得経路と未確認事項の明示**: 直接取得した範囲か検索補完かを区別し、Webmux未バインド・会員壁（ペイウォール）・動画や画像の未確認要素など、直接確認できなかった範囲を推測で埋めずに明記する。

## Gotchas

- Never pass `webmux_*` tool names to `retriever:expand_tools` (custom MCP servers are bound directly by the host environment and return `not_found`).
- Always pass the required `mode` argument to `webmux_inspect`.
- Do not call individual SearXNG, X Scraper, Crawl4AI, or Yahoo! Realtime tools when Webmux is bound.
- Never stop at a single failed fetch or superficial snippet when complementary retrieval paths are available in the current turn.
