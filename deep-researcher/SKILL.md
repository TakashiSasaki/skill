---
name: deep-researcher
description: Conducts thorough, multi-step deep research and exploratory analysis on any topic—including investigations starting from a bare URL or a URL plus title—by dynamically selecting and combining Google Search/Browse, Webmux (unifying SearXNG, X Scraper, Crawl4AI, and Yahoo! Realtime Search), and Web Browser Agent, with structured fallback retrieval on fetch failures, generating a structured comprehensive report in Canvas with explicit source citations.
---
# Deep Researcher

## Summary

Conducts exhaustive, exploratory, and highly analytical investigations on complex topics. Dynamically combines Google Search/Browse and Webmux (when bound in the current turn) to gather primary evidence, handle URL fetch failures with structured fallback retrieval, evaluate opposing viewpoints, and compile a comprehensive, citation-backed report presented in Canvas.

## Step 0: Check Current-Turn Webmux Binding & Dynamic Tool Selection

**Webmux** (`webmux_search`, `webmux_read`, `webmux_inspect`) is a custom MCP server unifying **SearXNG Search**, **X Scraper**, **Crawl4AI HTTP Adapter**, and **Yahoo! Realtime Search**. Prefer **Webmux** alongside Google Search/Browse rather than calling those underlying MCP servers individually.

- **Check active tool declarations in the current turn first**:
  - **If `webmux_*` tools are bound in the current turn**: Use them proactively alongside `google:search` from Round 1 without waiting for user `@`-mentions.
  - **Do NOT call `retriever:expand_tools` with `webmux_*` names**: Custom MCP servers are bound directly by the host environment and return `not_found` in `retriever:expand_tools`.
  - **If `webmux_*` tools are NOT bound in the current turn**: Do not guess or invent tool names. Proceed with `google:search` (and any available built-in browsing tool) while transparently noting that Webmux was not bound in this turn and that including `@Webmux` enables direct SearXNG / X / Crawl4AI coverage if deeper multi-engine or full-page/X retrieval is desired.
- **Combine Google Search/Browse and Webmux**: Use both complementary sources whenever both are bound to minimize single-engine ranking bias, verify freshness, and capture real-time community discussions.

## URL-Only / URL + Title & Fetch-Failure Fallback Rule

When a research request starts from only a URL, or only a URL and title, and direct content retrieval fails, is blocked (HTTP 403, login/paywall), or yields incomplete text:

- **When Webmux IS bound**: Call `webmux_read(target=...)` directly; if blocked, JS-heavy, or truncated, escalate to `webmux_inspect` (`mode='selector'` / `'json'` / `'ocr'`) or Web Browser Agent, and run `webmux_search` + `google:search` in parallel to locate original primary documents (e.g., English originals, whitepapers, filings) and corroborating sources.
- **When Webmux is NOT bound**: Fall back to `google:search` using the title, URL slug, and domain to locate primary originals and accessible secondary sources. Explicitly distinguish direct reads from search-supplemented findings, report any unverified/paywalled scope without guessing, and briefly note that re-sending with `@Webmux` enables direct retrieval.

## When to Use

- User asks to "deep research" or "thoroughly investigate" a topic, technology, company, market, or policy.
- User requests an in-depth, exploratory report with comprehensive analysis, background context, counterarguments, and future outlook.
- User wants an exhaustive multi-source investigation rather than a surface-level summary.

## Optimal Tool Selection & Adaptive Escalation

Select the best-fit tool dynamically based on target platform strengths and limitations, and switch or escalate when results are thin or blocked:

- **Google Search & Browse**: Best for breaking news, mainstream media, corporate/government portals, and high-freshness URL verification.
- **Webmux Search (`webmux_search`)**: Runs **SearXNG** (multi-engine web search uncovering niche technical forums and academic literature) and **Yahoo! Realtime Search** (recent Japanese X/Twitter posts) in parallel via `scope='auto'` or `'both'`, or checks X trends via `scope='x_trends'`.
- **Webmux Read (`webmux_read`)**: Unified reader for Web pages, PDFs, X posts/threads/conversations (`detail='thread'`, `'conversation'`, `'post'`), and X user profiles/timelines (`@handle`). Batch up to 10 URLs via `targets` and use `detail='outline'` + `section_id` paging for long reports/papers.
- **Webmux Inspect (`webmux_inspect`)**: Always pass the required `mode` argument: `'ocr'` (text in images), `'media'` (X post media), `'selector'` / `'json'` (structured DOM extraction), or `'screenshot'` / `'pdf'`.
- **Web Browser Agent**: Use when pages require full JavaScript execution, dynamic rendering, or multi-step UI navigation.

## Workflow

### 1. Deconstruct the Query and Formulate Research Plan

- Break down the target topic into core investigative dimensions:
  - Fundamental definitions, historical background, and context.
  - Current landscape, major players, technical architectures, or key mechanisms.
  - Underlying drivers, incentives, and economic or societal factors.
  - Key debates, opposing viewpoints, risks, limitations, and trade-offs.
  - Future trajectories, open questions, and strategic implications.
- Identify specific hypotheses or uncertainties that require concrete verification.

### 2. Multi-Hop Investigation with Adaptive Tool Routing

- Execute iterative rounds of search and deep crawling/browsing. Never rely on search snippets alone:
  - Round 1: Combine `google:search` and `webmux_search` (when bound) in parallel to map the landscape, reduce search bias, and capture both web sources and real-time X discussions.
  - Round 2: Primary source verification (official documentation, whitepapers, academic papers, regulatory filings, statistical datasets). Use `webmux_read(targets=[...])` (when bound) or Google Browse to verify exact figures.
  - Round 3: Edge cases, counterarguments, failures, social sentiment, and dissenting opinions (`webmux_search`, `webmux_read` on X conversations, `google:search`, or Browser Agent as appropriate).
- Strive for claim-source fidelity: every factual assertion, statistic, and quote must trace back to a verified, authoritative source, distinguishing directly read sources from search-supplemented summaries and unverified gaps.

### 3. Critical Synthesis and Analytical Depth

- Avoid passive information aggregation. Provide rigorous synthesis:
  - Analyze causality: Explain why certain phenomena occur, not just what is happening.
  - Compare trade-offs: Structure comparisons using balanced evaluation tables or matrix frameworks.
  - Weigh confidence: Distinguish between proven empirical consensus, emerging trends, and speculative claims.

### 4. Deliverable Generation in Canvas & Citing Source URLs

- Format the final deliverable as a clean, publication-grade Markdown document.
- **出典URLの明記・併記**: リサーチ結果や引用情報には、参照したWebページ、論文、SNSポストなどの具体的なURLを省略せず必ず併記すること（会話内での要約提示時も直接URL文字列を分かりやすく記載する）。
- Save the file and present it via Canvas so the user can interactively review and edit it.
- Provide a concise executive overview in chat, highlighting that the report can be exported directly to Google Docs from Canvas.

### Document Structure Guidelines

1. Executive Summary (core thesis, high-level takeaways)
2. Background and Strategic Context
3. Core Deep-Dive Analysis (thematic subsections with verified data points)
4. Comparative Analysis and Trade-off Matrix (Markdown tables)
5. Counterarguments, Criticisms, and Risk Factors
6. Future Outlook and Open Questions
7. Comprehensive Source References (linked citations with raw URLs and context)

## Gotchas

- Never pass `webmux_*` tool names to `retriever:expand_tools` (custom MCP servers are bound directly by the host environment and return `not_found`).
- Always pass the required `mode` argument to `webmux_inspect`.
- Do not call SearXNG Search, X Scraper, Crawl4AI, or Yahoo! Realtime Search individually when Webmux is bound.
- Combine Google Search and Webmux for broader coverage whenever both are bound.
- Ensure all external links point to specific, authoritative articles rather than generic homepages, and keep raw URLs visible.
- Maintain a neutral, rigorous, and analytical tone throughout.
