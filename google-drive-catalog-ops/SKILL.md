---
name: google-drive-catalog-ops
description: Operational runbook for building, periodically updating, enriching, and auditing private read-only Google Drive SQLite catalogs via a 3-tier extraction waterfall (Drive API/MCP, PyMuPDF, tesserocr, RapidOCR), deterministic classification (evidence-1.5 + vocabulary 1.1.0 + unit_tagging), and low-LLM-cost detached batch execution. Works alongside maintain-drive-catalog.
---

# Google Drive Catalog Operations (`google-drive-catalog-ops`)

Host-independent operational runbook for scaling private, read-only Google Drive SQLite catalogs (Schema v4) with a proven 3-tier extraction waterfall, deterministic multi-facet classification, and low-LLM-cost batch execution.

---

## 1. Triggers & Scope

Use this skill when:
- Collaborating across multiple agents on **one single canonical** private read-only Google Drive SQLite catalog (`<DB_PATH>`).
- Incrementally enriching, auditing, or classifying that shared catalog (never creating duplicate per-agent catalogs).
- Running resumable multi-tier PDF/document text extraction (Google Drive MCP snippets → local `PyMuPDF` → local `tesserocr` OCR → Tier 3.2 ONNX `RapidOCR`).
- Running repeatable periodic catalog updates (`--inventory-mode incremental` or `full`) against live Google Drive while protecting manual edits and keeping backups bounded.
- Designing or safely rolling out deterministic classification rule updates (e.g., `evidence-1.5` with `vocabulary 1.1.0` and `unit_tagging.py`) while protecting manual edits.
- Scheduling long-running (>5 min) extraction or OCR batches without holding an active LLM session in polling loops.

**Relationship to `maintain-drive-catalog`**:
- `maintain-drive-catalog` defines the canonical SQLite schema, `catalog.py`/`body_index.py` contracts, packet schemas, and privacy invariants.
- For the complete Schema v4 table/view/index reference and architectural rationale, see `maintain-drive-catalog/references/schema.md`.
- For parameterized GET-only Google Drive API v3 metadata backfills (`inventory_hashes`, `inventory_versions`, `inventory_descriptions`), use `google-drive-catalog-ops/scripts/backfill_drive_metadata.py` (`--dry-run` default, `--apply` to commit).
- For repeatable end-to-end periodic updates (inventory sync → subtree triage → delta extraction → `sync_vocabulary.py` → `unit_tagging.py` → `evidence_v15.py` → `body_index.py` → `finish --deep` → backup rotation), use `google-drive-catalog-ops/scripts/periodic_update_drive_catalog.py` (`--dry-run` default, `--apply` to commit).
- `google-drive-catalog-ops` provides the single-canonical-catalog handoff protocol, scalable extraction triage waterfall, exact Quality Gate v2 thresholds, non-destructive local OCR runbook, deterministic taxonomy/rule patterns, and detached batch operations built on top of those contracts.

---

## 2. Strict Safety Guardrails

1. **Single Canonical Catalog & Cross-Agent Anti-Duplication**:
   - All agents (`agy`, `hermes`, `codex`, etc.) maintain **one single canonical catalog (`<DB_PATH>`)** sequentially — **never** create separate per-agent catalogs and **never** re-fetch or re-OCR documents already stored with a matching `modified_utc` in `<DB_PATH>` or recorded in existing resumable `*_done.log` / `*_staged.jsonl` files.
   - **Mandatory Pre-Work Discovery & Handoff Protocol**:
     1. Query shared memory (e.g., Mnemosyne canonical catalog key such as `workflow:drive-catalog:canonical`) *before* initializing or fetching anything, to obtain the canonical `<DB_PATH>`, script locations, and latest handoff state.
     2. Never run `catalog.py init` when a canonical catalog already exists.
     3. Check active background jobs (`systemctl --user list-units 'drive-catalog-*'`) and `catalog.py --db <DB_PATH> status` (confirming no open runs and `verified: "deep"`) before starting a new batch or write.
     4. Select work strictly from `<DB_PATH>`'s `content_queue` / `plan` / version-matched `content_records` so previously fetched items are skipped deterministically.
     5. After `finish --deep`, update the shared memory handoff key (with optimistic concurrency / version guard) recording the latest closed run ID, active rule version, and aggregate counts only (zero PII/document content).
2. **Read-Only Drive Enforcement**:
   - **Never** use read-write mounts (e.g., `rclone` FUSE mounts) for catalog scans.
   - Use strictly **GET-only** Google Drive API v3 calls (`GET /files/{id}?fields=...`, `GET /files/{id}?alt=media`) or a read-only allowlisted Google Drive MCP client.
   - Drive API v3 metadata queries (`fields=`) SHOULD request `description,md5Checksum,sha1Checksum,sha256Checksum,headRevisionId,version`, persisting returned values into `inventory_hashes`, `inventory_descriptions` (files & folders; treat `description` as user text subject to zero-PII logging), and `inventory_versions.content_hash` (strongest available digest).
   - **No Hash-Only Downloads (Metadata-First Checksum Policy)**: Never download file binaries solely to compute checksums. Save Drive-computed `md5`/`sha1`/`sha256` whenever Drive API metadata provides them (and leverage them opportunistically for change detection, exact-duplicate skipping, and integrity checks); compute local `sha256` only as a byproduct when already downloading a file for Tier 2 `PyMuPDF` or Tier 3 local OCR / text extraction.
   - Never create, move, rename, delete, relabel, change sharing settings, or write back to Google Drive.
   - Keep OAuth access tokens in memory only; refresh periodically (~20 min / `1200s`) or on HTTP `401`. Never persist tokens to disk or logs.
3. **Immutable Baseline, Working Copy & Fail-Closed Mount Guard**:
   - Never modify an immutable baseline DB (`<BASELINE_DB>`). Always fork a working copy via `catalog.py copy`.
   - Before reading or writing any external data mount (`<DATA_MOUNT>`), verify `mountpoint -q <DATA_MOUNT>` and **fail closed** if unmounted.
   - Set `umask 077`, enforce `0700` on private working/temp directories (`<WORK_DIR>`), and `0600` on SQLite files, JSONL staging outputs, logs, and backups.
4. **Zero Secrets, PII, or Document Bodies in Logs & Skills**:
   - Never print or write document bodies, snippets, filenames, folder paths, Drive file IDs, URLs, credentials, headers, or cookies to stdout, progress JSON, summary JSON, Git commits, or skill files.
   - Validate every staged JSONL record with `inventory.identifier()`, `inventory.timestamp()`, and `inventory.guard_envelope()`, rejecting forbidden fields (`url`, `viewUrl`, `download_url`, `file_uri`, `token`).
5. **Non-Destructive OCR Cache & Temp PDF Cleanup**:
   - Never `unlink()`, rename, or mutate cached page images or sidecar metadata inside `<CACHE_DIR>`.
   - Stream temporary PDF downloads into a `0700` scratch directory (enforcing a per-file size cap, e.g., `500 MB`) and unconditionally delete every temporary PDF inside a `finally` block (`tmp_pdf.unlink(missing_ok=True)`).
6. **Single-Writer SQLite Rule**:
   - All extraction and OCR workers open `<DB_PATH>` strictly read-only (`file:<DB_PATH>?mode=ro`, `uri=True`) and write append-only resumable JSONL staging files.
   - Only a single integrator process runs `catalog.py ... --apply` and `body_index.py` sequentially against `<DB_PATH>`.

---

## 3. Proven 3-Tier Extraction Waterfall & Quality Gate v2

### Tier 1: Google Drive MCP Metadata + Snippet (`drive-mcp-text`)
- **RPC**: Call `get_file_metadata(fileId, snippetVerbosity="MAX_ALLOWED")` to obtain live metadata (`modifiedTime`, `fileSize`, `mimeType`, `trashed`) and `contentSnippet` in a single RPC without downloading binary payloads.
- **Pre-Gate Live Metadata Checks**:
  - Transport/tool errors → `error_rpc_or_http`
  - `trashed == true` → `hold_trashed`
  - `mimeType != expected` → `hold_mime_changed`
  - ISO-8601 `modifiedTime` or `fileSize` mismatch vs. catalog DB → `hold_version_changed`
- **Exact Quality Gate v2 Thresholds** (evaluated in strict order; ratios divide by `max(1, non_ws_chars)`):

| Order | Condition | Gate Label | Action |
|---:|---|---|---|
| 1 | `non_ws_chars == 0` | `fail_empty` | Fallback to Tier 2 |
| 2 | `non_ws_chars < 30` | `fail_too_short` | Fallback to Tier 2 |
| 3 | `cmap_garbage_ratio >= 0.05` | `fail_cmap_garbage` | Fallback to Tier 2 |
| 4 | `fffd_ratio >= 0.01` OR `latin1_mojibake_ratio >= 0.04` | `fail_mojibake` | Fallback to Tier 2 |
| 5 | (`non_ws_chars >= 80` AND `ascii_punct_ratio >= 0.35`) OR `noise_ratio >= 0.02` | `fail_punct_garbage` | Fallback to Tier 2 |
| 6 | `jp_chars == 0` AND `wrong_script_marks >= 5` AND `ascii_punct_ratio >= 0.20` | `fail_wrong_script_ocr` | Fallback to Tier 2 |
| 7 | `chars >= 70_000` OR (`size_bytes >= 10_000_000` AND `chars < 500`) | `warn_possible_truncation` | Stage as `status="partial"` |
| 8 | `jp_ratio >= 0.05` | `pass_japanese` | Stage as `status="ok"` |
| 9 | `jp_ratio < 0.05` AND `ascii_alpha_ratio >= 0.45` AND `ascii_punct_ratio < 0.25` AND `latin_ext_ratio < 0.02` | `pass_english_ascii` | Stage as `status="ok"` |
| 10 | Otherwise | `review_other` | Fallback to Tier 2 |

- **Metric Character Classes**:
  - `jp_chars`: Hiragana/Katakana (`U+3040..30FF`) + CJK Unified Ideographs (`U+3400..9FFF`).
  - `cmap_garbage_ratio`: Combining Diacriticals (`U+0300..036F`) + Indic/Arabic/Hebrew/etc. (`U+0590..0DFF`) + Private Use Area (`U+E000..F8FF`) + IPA Extensions (`U+0250..02FF`). **Explicitly excludes Greek (`U+0370..03FF`)** so mathematical/scientific PDFs are not falsely rejected.
  - `latin1_mojibake_ratio`: Latin-1 Supplement (`U+00C0..00FF`) + `U+2020`, `2021`, `2026`, `2030`, `2039`, `203A`.
  - `latin_ext_ratio`: `U+00C0..024F`; `wrong_script_marks`: `U+0100..024F`, `U+00BA`, `U+00AA`, `U+2013`.
  - `noise_ratio`: `\ufffd`, control chars (`\x00-\x08`, `\x0b`, `\x0c`, `\x0e-\x1f`), or 2+ repeated geometric/symbol glyphs.
- **Empirically Proven Tier-1 Failure Modes**:
  - `Type0:Identity-H` broken CMap glyph mapping (`cmap_garbage_ratio >= 0.05`).
  - `Type0:90ms-RKSJ` Shift-JIS decoded as Latin-1 mojibake (`latin1_mojibake_ratio >= 0.04`).
  - PDFs `> 32 MB` (`32_000_000` bytes) returning `0` chars; large/long PDFs (`>= 70,000` chars or `> 100` pages) silently truncated without `\f` page breaks or layout coordinates (`partial`).
  - Images returning `0` chars or English `[...]` AI captions instead of verbatim OCR; `HEIF` and `GIF` unsupported.

### Tier 2: Local `PyMuPDF` Text Recovery & OCR Queue Generation
- Processes Tier-1 fallbacks (`<= 32 MB`) and pending PDFs `> 32 MB` (up to `500 MB` safety cap).
- Verifies live Drive metadata (`modifiedTime`, `size`) via GET, streams binary via `alt=media` to a `0700` temp file (computing SHA-256), and deletes the temp PDF in `finally`.
- Extracts per-page text with `PyMuPDF` (`fitz`), calling `fitz.TOOLS.store_shrink(100)` periodically and escaping lone surrogates before JSON serialization.
- **Per-Page Cleanliness Gate (`is_page_clean`)**: `non_ws_chars > 0`, `cmap_garbage_ratio < 0.05`, `latin1_mojibake_ratio < 0.04`, `fffd_ratio < 0.12`.
- **Zero-Text Page Triage**: Pages with `0` non-whitespace chars are placed in `missing_pages` (OCR-needed) if `page.get_images(full=False)` is truthy or `len(page.get_drawings()) > 10`; otherwise recorded as `blank_pages`.
- **Document Routing & Queue Emission (`<OCR_QUEUE_JSONL>`)**:
  - Zero clean text pages → enqueue `priority="full_ocr"`.
  - Mix of clean text pages + `missing_pages` → stage `pdf-text` (`status="partial"`) and enqueue `priority="missing_pages"`.
  - All pages clean (`cmap < 0.05`, `latin1 < 0.04`, `fffd < 0.01`) → stage `pdf-text` (`status="ok"`).
  - Clean text with `0.01 <= fffd < 0.12` and (`jp_ratio >= 0.10` or `ascii_alpha_ratio >= 0.45`) → stage `status="partial"` with optional `optional_fffd` queue entry.

### Tier 3: Local Non-Destructive `tesserocr` OCR
- **Runtime & Thread Guardrails**:
  - Export `OMP_THREAD_LIMIT=1`, `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1` before importing OCR/imaging libraries.
  - Use thread-local `tesserocr.PyTessBaseAPI(path=<TESSDATA_DIR>, lang="jpn+eng", oem=OEM.LSTM_ONLY, psm=PSM.AUTO)` with bounded worker concurrency (`--workers {1,2,3}`). Explicitly pin `oem=OEM.LSTM_ONLY` and separate `tessdata` directories when comparing model packs (`tessdata_fast` vs. `tessdata_best`).
  - **OS-Standard Python Strategy**: Prefer the OS-standard `python3` with system packages (`tesseract-ocr`, `python3-tesserocr`, `python3-pil`, `python3-fitz` / `pymupdf`) when available, avoiding multi-virtualenv drift across workers and systemd units.
- **Rendering, Adaptive PSM Fallback & Model Trade-offs**:
  - `cache` mode: opens pre-rendered page images from `<CACHE_DIR>` strictly read-only (`L` or `RGB`), reusing existing text/ocr/blank/provenance fields without mutating cache files.
  - `queue` mode: reads `<OCR_QUEUE_JSONL>`, downloads temp PDFs (deleted in `finally`), keeps clean text-layer pages, and renders target pages via `PyMuPDF` grayscale (`fitz.csGRAY`, `alpha=False`) scaled to `1500 px` on the long side (`scale = 1500 / max(width, height, 1.0)`), calling `fitz.TOOLS.store_shrink(100)` every 20 pages.
  - Runs `PSM.AUTO` (`psm=3`) first; retry with `PSM.AUTO_OSD` (`psm=1`) when `MeanTextConf() < 55–60` (preferred over `< 40`, which can miss borderline rotated scans whose initial confidence lands near `40`), adopting the retry only if `conf_fb > conf` and text is non-empty (or the first pass was empty).
  - **CPU Latency Trade-off (`tessdata_fast` vs. `tessdata_best`)**: `tessdata_best` is substantially slower on CPU than `tessdata_fast` and does **not** substitute for `PSM.AUTO_OSD` rotation handling; keep `tessdata_fast` as the bulk baseline and escalate hard pages to Tier 3.2 ONNX OCR rather than switching bulk runs to `tessdata_best`.
- **Dynamic Provenance Fields**:
  - Record runtime-queried `tesseract_version`, `tesserocr_version`, `tessdata_sha256` (16-hex SHA-256 prefix per `.traineddata` file: `jpn`, `eng`, `osd`), per-page `ocr_engine` (`tesseract-<ver>-tesserocr-<ver>-jpn+eng-psm<N>`), `confidence` / `ocr_confidence`, `layout` (`size` + `RIL.TEXTLINE` boxes), and `psm_per_page`.
- **CLI Flags & Resumable Output Separation**:
  - Standard worker flags: `--mode {cache,queue}`, `--limit <N>`, `--max-pages-per-doc <N>`, `--workers {1,2,3}`, `--priority full_ocr,missing_pages`.
  - Separate resumable state files per mode/wave (e.g., via `--out-prefix <PREFIX>` emitting `<PREFIX>_staged.jsonl`, `<PREFIX>_done.log`, `<PREFIX>_errors.jsonl`, `<PREFIX>_progress.json`) so a later uncapped multi-page OCR wave does not skip partially-OCRed documents recorded in an earlier `--max-pages-per-doc` wave's `done.log`.

### Tier 3.2: ONNX CPU OCR Fallback (`RapidOCR` / `NDLOCR-Lite`)
- **Scope & Isolation**: Use as a CPU-only rescue tier for low-confidence (`ocr_score < 40`), rotated, or vertical CJK/Japanese pages without requiring a GPU or VLM. Install ONNX Runtime and OCR packages in an isolated wheel-only virtualenv (built from OS-standard `python3` with headless imaging dependencies), keeping OS-standard Python clean.
- **Engine Selection & Trade-offs**:
  - **`RapidOCR` (`PP-OCRv6` multilingual/Japanese)**: Preferred general-purpose rescue engine for rotated and mixed-layout CJK+Latin scans (fast init, modest RAM, handles 90°-rotated pages without separate OSD). Be aware that multilingual CJK models may occasionally emit Simplified Chinese glyph variants for Japanese kanji and output text blocks out of visual reading order on rotated scans.
  - **`NDLOCR-Lite`**: Optional specialist for **non-rotated** vertical Japanese print (cleaner Japanese kanji variants and reading order), at higher memory cost; avoid using it on strongly rotated pages where it can hallucinate spurious text/digits.
- **Thread, Scaling & History Guardrails**:
  - Unset `OMP_THREAD_LIMIT`, `OMP_NUM_THREADS`, and `OPENBLAS_NUM_THREADS` before importing `onnxruntime` so Tesseract's single-thread guard does not bottleneck ONNX CPU inference.
  - Scale `0..1` line-mean confidence scores to `0..100` (`ocr_confidence`) so downstream `evidence-1.4` confidence thresholds remain aligned.
  - Apply JIS X 0208-guarded Simplified-Chinese → Japanese Shinjitai normalization (`maintain-drive-catalog/scripts/cjk_jp_norm.py`) to `text` for search/classification recall while preserving the verbatim raw OCR output in `source_text` whenever any character is normalized. (Only non-JIS-X-0208 source characters mapped to JIS-X-0208 targets are altered, so standard Japanese kanji are mathematically untouched.)
  - Reconcile any empty-string `ocr`/`text` placeholders carried over from prior runs into `blank_pages` before running `page_map` / page-coverage validation.
  - Keep `method` compatible with `catalog.py` (`pdf-ocr`, `pdf-mixed`, `image-ocr`) while stamping per-page and `extra.ocr_engine` provenance (plus runtime package versions) so prior `tesserocr` records remain preserved in `content_records` history. Only stage updates when non-empty text is recovered and confidence or character yield improves.

### Tier 3.5: Selective Local VLM OCR Fallback & CPU/ARM64 Pitfalls
- **Scope & Routing**: Keep `tesserocr` as the primary bulk OCR engine on CPU-only hosts. Restrict local VLM OCR (`llama-server` + compact multimodal GGUF) strictly to small, high-value low-confidence fallback sets (e.g., `ocr_score < 40`, handwriting, or complex tables — tens of pages), or offload larger batches to a GPU peer. Record host-specific throughput/RAM benchmarks and GPU peer endpoints in shared memory (e.g., Mnemosyne) rather than in this host-independent skill.
- **CPU / ARM64 Thread & Projector Quantization Pitfalls**:
  - Never let `tesserocr`'s `OMP_NUM_THREADS=1` / `OMP_THREAD_LIMIT=1` leak into `llama-server`; unset them and pass explicit thread flags (e.g., `-t <N> -tb <N> -np 1`).
  - On ARM64 CPUs lacking hardware `bf16` instructions (e.g., `asimddp` without `bf16`), avoid `mmproj-BF16` vision projectors (which incur severe software-emulation slowdowns) and use quantized integer dot-product projectors (e.g., `mmproj-Q8_0`).
- **Degeneration Guard & History Separation**:
  - Guard against VLM repetition/whitespace loops (`finish_reason="length"` with very few non-whitespace chars) using `repeat_penalty` and a stripped-chars-to-tokens sanity check before accepting output.
  - Persist VLM outputs under a separate extractor (e.g., `extractor="vlm-ocr"`) in `content_records` so existing `tesserocr` history is preserved.

### Offline Subtree Structural Triage (`subtree_triage.py` `0.2.0`) & Adaptive Media Probe
Run `<SKILL_SCRIPTS>/subtree_triage.py` strictly read-only (`?mode=ro`) at **0 LLM / 0 Drive API cost** before large extraction or OCR waves to collapse non-document subtrees and prioritize actionable `pending` items:
- **Safe Structural Layer (`--mode safe`, default)**:
  - `SKIP_INTERNAL_APP_STORE` (`git_internals`, `app_index_or_cache`) → `SKIP`.
  - `MANIFEST_ONLY` (`ide_or_code_project`, `latex_project`, `ebook_or_app_bundle`; protects PDFs/Office docs and entry manifests) → `KEEP_ENTRY` / `DEFER_COMPONENT`.
  - `SAMPLE_ONLY` (`bulk_web_or_html_archive`, `K=5`) → `KEEP_ENTRY` / `KEEP_SAMPLE` / `DEFER_BULK_SAMPLE`.
  - `INDIVIDUAL_REVIEW` for all other folders, including small image/receipt folders (`< bulk_media_min`).
- **Adaptive Media Probe & Escalation (Camera Rolls / `bulk_media_or_photo_dump`)**:
  - In `--mode safe`, large image folders enter `PROBE_SAMPLE` (selecting `K=5` deterministic `KEEP_PROBE` images; never silently discarding camera rolls). Use `--mode aggressive` only when direct `SAMPLE_ONLY` (`K=3`, `DEFER_BULK_SAMPLE`) is explicitly desired.
  - Combine `--probe-from-db` (reuses existing `content_sources`/`content_records` at zero cost) and/or `--probe-results <PROBES_JSONL>` (`{"file_key": int, "chars": int}` or `{"file_key": int, "doc_like": bool}`):
    - `>= 1` probed image with `doc_like=true` or `chars >= --probe-doc-chars` (default `80`) → escalate folder to `ESCALATED_INDIVIDUAL`.
    - `>= --probe-min-count` (default `5`) probed images with `0` doc-like hits → resolve folder to `CONFIRMED_MEDIA_DEFER`.
    - Otherwise stay `PROBE_SAMPLE` and queue `max(0, probe_min_count - probed_count)` unprobed `pending` images (`KEEP_PROBE`); already-probed images stay `ALREADY_PROBED`.
- **Zero-PII Plan Emission & Fail-Closed Mount Check**:
  ```sh
  python3 <SKILL_SCRIPTS>/subtree_triage.py \
    --db <DB_PATH> --require-mount <DATA_MOUNT> \
    --mode safe --probe-from-db --probe-results <PROBES_JSONL> \
    --emit-plan <WORK_DIR>/triage_plan.jsonl --out <WORK_DIR>/triage_report.json
  ```
  `--emit-plan` writes `0600` compact JSONL (`file_key`, `action`, `bundle_kind`, `policy`, `format_code`, `queue_state`) strictly for actionable `pending` items (`KEEP_ENTRY`, `KEEP_SAMPLE`, `KEEP_PROBE`, `INDIVIDUAL_REVIEW`, `ESCALATED_INDIVIDUAL`); neither the report nor plan ever emits folder names, filenames, paths, Drive IDs, or document text.

---

## 4. Low-LLM-Cost Architecture

### 4.1 0% LLM for Extraction & Deterministic Classification (`evidence-1.4` Pattern)
Keep bulk extraction and rule evaluation 100% deterministic:
- **Axis Separation**: Distinguish **schema-native axes** (`kind`, `role`, `topic`, `unit`, `location`, `format`, `review`), **automatable tag axes** (`basis`, `origin`, `capture`, `area`, `relation`, `surface`, `stage`, `date`, `contents`, limited `sensitive`/`party`/`self.07`), and **human-only judgment axes** (`purpose`, `paper`, `retention`, `access`, `action`, `progress`, `due`). Never auto-assign human-only axes (e.g., never infer payment completion, retention policy, or paper disposal).
- **Orthogonal Multi-Facet Co-Assignment**: Replace early single-`return` prose rules with independent facet evaluators (e.g., summary `clip*`, analytical prose `report*`, raw record `log*`) with section `position` tags so composite documents receive multiple co-assigned kinds without discarding valid prior labels.
- **Window & Bilingual Coverage**: Expand heading scan windows beyond `480` chars (e.g., `1800` chars or overlapping `2000`-char windows across the first `6000` chars for `\f`-less `drive-mcp-text` streams), add bilingual accounting anchors (`T\d{13}`, `Invoice`/`Receipt`/`Statement`/`Quotation` + currency), publication structure-density heuristics, and scholarly identifiers (`DOI`, `ISSN`, `arXiv`).
- **Strict Manual-Edit Protection**:
  - Enforce a double barrier: (1) rule merge skips projection whenever `revision > 0` or `data IS NOT NULL`, and (2) atomic SQL update guards `WHERE file_key=? AND revision=0 AND data IS NULL`.
  - Test against a synthetic manual-edit row (`revision=1, data=<json>`) on a staging DB copy before promotion, and validate all local payloads via `local_fields._validate(data, tokens)`.
- **Non-Destructive Rule Versioning**: Bump `rule_set` (e.g., `evidence-1.3` → `evidence-1.4`); `UNIQUE(file_key, record_id, rule_set)` preserves prior classification history.
- **Keyword Provenance Separation**: Persist NLP/LLM-inferred keywords strictly in `derived_keywords` with full provenance (`record_id`, `method`, `model`, `score`, `created_utc`), separate from raw Drive metadata (`inventory_hashes`, `inventory_descriptions`) and manual edits (`current.data` / `revisions`).

### 4.2 Targeted LLM Usage & Detached Execution
- **Where LLMs Are Used**: Strictly for stratified blind-sample audits (50–100 items per wave) to quantify precision/recall and distill new deterministic regex/structural rules, plus optional compressed-snippet review on tiny non-sensitive holdout sets. Never send full corpora or `restricted`/`sensitive` items to LLMs.
- **Detached Batch Execution (`systemd-run --user`)**:
  - Any extraction or OCR job lasting `> 5` minutes MUST run detached from the interactive LLM session (never hold an LLM turn in a polling/sleep loop):
    ```sh
    mountpoint -q <DATA_MOUNT>
    systemd-run --user --unit <UNIT_NAME> \
      --property=WorkingDirectory=<WORK_DIR> \
      --property=StandardOutput=append:<WORK_DIR>/<PREFIX>_run.log \
      --property=StandardError=append:<WORK_DIR>/<PREFIX>_run.log \
      python3 <WORK_DIR>/run_tier3_ocr.py --mode queue --workers 2
    ```
  - Monitor progress asynchronously via atomic `<PREFIX>_progress.json` or `systemctl --user status <UNIT_NAME>`.

### 4.3 Model / Effort Routing Table

| Task Category | Recommended Model Tier & Effort | Notes |
|---|---|---|
| Mechanical batch launch, progress checks, JSONL ingest (`content --apply`), FTS index (`body_index.py`), `status` verification | Lightweight / fast execution model (low–medium effort) | Deterministic scripts do the heavy lifting; keep token spend minimal. |
| Taxonomy design, `evidence-1.x` rule authoring, blind-sample error analysis, rule distillation, integrity audits, skill authoring | Higher-reasoning model (medium–high effort) | High leverage: one review wave improves tens of thousands of records at 0 runtime LLM cost. |

---

## 5. End-to-End Verification & Safe Rollback

### 5.1 Pre-Apply Backup, Ingest, Index, Verify & Audit Sequence

```sh
# 0. Fail-closed mount check & pre-apply backup copy (never mutate <BASELINE_DB>)
mountpoint -q <DATA_MOUNT>
umask 077
python3 <SKILL_SCRIPTS>/catalog.py --db <DB_PATH> copy --out <BACKUP_DIR>/pre_<RUN_ID>.sqlite3

# 1. Dry-run content ingest & classification (rolls back automatically without --apply)
# Note: When evidence-1.4 is the active rule set, invoke evidence_v14.assess(...) directly
# instead of catalog.py classify if the CLI defaults to an older rule version.
python3 <SKILL_SCRIPTS>/catalog.py --db <DB_PATH> content --run <RUN_ID> --input <STAGED_JSONL>
python3 <SKILL_SCRIPTS>/catalog.py --db <DB_PATH> classify --run <RUN_ID>

# 2. Apply sequentially (single writer)
python3 <SKILL_SCRIPTS>/catalog.py --db <DB_PATH> content --run <RUN_ID> --input <STAGED_JSONL> --apply
python3 <SKILL_SCRIPTS>/catalog.py --db <DB_PATH> classify --run <RUN_ID> --apply

# 3. Update incremental full-text search index
python3 <SKILL_SCRIPTS>/body_index.py --db <DB_PATH>

# 4. Deep integrity check & close run
python3 <SKILL_SCRIPTS>/catalog.py --db <DB_PATH> finish --run <RUN_ID> --deep

# 5. Confirm verified=="deep" and search_index.pending==0
python3 <SKILL_SCRIPTS>/catalog.py --db <DB_PATH> status

# 6. Fixed-seed stratified blind sample audit (50 items)
python3 <SKILL_SCRIPTS>/catalog.py --db <DB_PATH> sample --run <RUN_ID> --batch <BATCH_ID> --size 50 --seed <SEED>
```

Additionally, run a read-only `local_fields._validate()` sweep over all non-null `current.data` rows (using `sqlite3` `mode=ro`) to confirm zero schema violations. For full blind evaluation after `sample`, follow with `catalog.py blind` → independent text-only review → `catalog.py review --apply`.

### 5.2 Safe Rollback
1. **Never** overwrite or mutate `<BASELINE_DB>` or `<CACHE_DIR>`.
2. If dry-run deltas show unexpected spikes, `finish --deep` reports errors, `search_index.pending != 0`, or blind-sample precision regresses:
   - Stop any running writer and restore `<DB_PATH>` from `<BACKUP_DIR>/pre_<RUN_ID>.sqlite3` (`catalog.py copy` or atomic `cp --preserve=mode` + `mv`).
   - Quarantine failed JSONL batches and error logs in `<WORK_DIR>` for root-cause inspection.
   - Never reuse a closed `<RUN_ID>` on subsequent retries.

---

## 6. Periodic Catalog Update Runbook (`periodic_update_drive_catalog.py`)

Use `google-drive-catalog-ops/scripts/periodic_update_drive_catalog.py` to keep the single canonical catalog synchronized with Google Drive on a repeatable schedule. All Drive access is strictly GET-only (`files`, `files/<id>`, `files/<id>/export`, `changes`, `changes/startPageToken`, plus read-only Drive MCP `read_file_content` fallback if a Workspace export hits size limits).

### 6.1 Recommended Cadence
- **Daily / routine sync (`--inventory-mode incremental`)**: Reads `<CURSOR_FILE>` (`startPageToken`), queries `GET /drive/v3/changes?includeRemoved=true`, resolves parent ancestry up to `root_id`, recursively lists any newly added reachable folders, marks removed/trashed/out-of-scope items as `not_seen`, and extracts only new or modified (`refresh`/`changed`) items. Automatically falls back to `full` if `<CURSOR_FILE>` is missing or Drive returns HTTP `410 Gone`.
- **Weekly / monthly reconciliation (`--inventory-mode full`)**: Captures `changes/startPageToken` *before* scanning, enumerates all non-trashed My Drive items with `incompleteSearch` fail-closed verification, checks shared folders against `folders.indexed_children` to catch externally owned items, applies the mass-`not_seen` abort guard (`--max-not-seen-ratio 0.05`), and refreshes `<CURSOR_FILE>` after `finish --deep`.

### 6.2 Standard Workflow (`--dry-run` → `--apply`)

```sh
# 0. Fail-closed mount & pre-flight checks
mountpoint -q <DATA_MOUNT>
systemctl --user list-units 'drive-catalog-*'
python3 <SKILL_SCRIPTS>/catalog.py --db <DB_PATH> status

# 1. Dry-run preview (rolls back inventory preview; does not download bodies)
python3 <OPS_SCRIPTS>/periodic_update_drive_catalog.py \
  --require-mount <DATA_MOUNT> \
  --db <DB_PATH> \
  --work-dir <WORK_DIR>/periodic_<YYYYMMDD> \
  --backup-dir <BACKUP_DIR> \
  --cursor-file <CURSOR_FILE> \
  --inventory-mode incremental \
  --run PERIODIC_SYNC_<YYYYMMDD> \
  --dry-run

# 2. Apply update (creates pre-update backup, syncs inventory, extracts deltas,
#    runs sync_vocabulary -> unit_tagging -> evidence_v15 -> body_index -> finish --deep,
#    saves cursor JSON (0600), and rotates older backups to --keep-backups)
python3 <OPS_SCRIPTS>/periodic_update_drive_catalog.py \
  --require-mount <DATA_MOUNT> \
  --db <DB_PATH> \
  --work-dir <WORK_DIR>/periodic_<YYYYMMDD> \
  --backup-dir <BACKUP_DIR> \
  --cursor-file <CURSOR_FILE> \
  --onnx-python <ONNX_PYTHON> \
  --inventory-mode incremental \
  --keep-backups 2 \
  --run PERIODIC_SYNC_<YYYYMMDD> \
  --apply
```

For large `--inventory-mode full` sweeps or heavy OCR deltas (`> 5` min), launch the `--apply` command detached via `systemd-run --user --unit drive-catalog-periodic-<YYYYMMDD> ...` rather than holding an interactive LLM session in a polling loop.

### 6.3 Key Safety Invariants in Periodic Updates
- **Exported Workspace Checksum Separation**: Native Google Docs/Sheets/Slides exported as OOXML (`docx`/`xlsx`/`pptx`) store their export digest in `extra.export_sha256` and leave top-level `content_records.sha256` `NULL` so `local_sha256_crosscheck` compares strictly raw binary downloads.
- **Thread-Safe Office Parsing**: Concurrent workers serialize `office_extract.extract()` calls under a lock because `contextlib.redirect_stdout`/`redirect_stderr` inside `office_extract.py` is not thread-safe.
- **Mass-`not_seen` Abort Guard**: Full sweeps abort before committing if `not_seen > max(50, listed * max_not_seen_ratio)` (default `0.05`). Never pass `--allow-mass-not-seen` without diagnosing Drive API scope/visibility changes first.
- **Deterministic `unit` & Rule Alignment**: Runs `sync_vocabulary.py` (`vocabulary 1.1.0`), `unit_tagging.py` (keeping `active_tags(axis='unit') == 0`), `evidence_v15.py` (`evidence-1.5`), and incremental `body_index.py` (confirming `search_index.pending == 0`) instead of `catalog.py classify` (which defaults to legacy `evidence-1.3`).
- **Bounded Backup Rotation**: Retains the newest `--keep-backups` (default `2`) `WORK.pre-*.sqlite3` backups in `<BACKUP_DIR>` and prunes older ones **only after** `finish --deep` succeeds.
- **Cursor Persistence & Post-Run Handoff**: Writes `<CURSOR_FILE>` (`0600`) **only after** `finish --deep` succeeds, then updates the shared memory handoff key (e.g., `workflow:drive-catalog:canonical`) with `expected_version` optimistic locking using aggregate counts only.
- **Failure Recovery**: If a run aborts mid-way after writing staged content or leaving an open `ingestion_runs` row, inspect `status`/counts first — never blindly re-run with a different run ID or delete backups before verifying `finish --deep` or restoring from `<BACKUP_DIR>/WORK.pre-<RUN_ID>.sqlite3`.

---

## 7. Proven Behavior vs. Known Limitations / Unverified Extensions

### Proven Behavior
- Tier-1 Drive MCP `get_file_metadata(MAX_ALLOWED)` single-RPC extraction paired with Quality Gate v2 (`cmap_garbage_ratio >= 0.05` excluding Greek `U+0370..03FF`, `latin1_mojibake_ratio >= 0.04`, `fffd_ratio >= 0.01`, English ASCII pass on `jp_ratio < 0.05`, truncation flagging at `>= 70,000` chars).
- Tier-2 local `PyMuPDF` text recovery (streaming GET `alt=media`, temp PDF removal in `finally`, blank vs. image-bearing page detection, `missing_pages`/`full_ocr` queue generation).
- Tier-3 local non-destructive `tesserocr` (`cache` and `queue` modes, `1500 px` grayscale render, `oem=OEM.LSTM_ONLY`, `psm=3` → `psm=1` retry, recommended threshold `< 55–60`, dynamic Tesseract/tesserocr version + tessdata SHA-256 provenance, `OMP_THREAD_LIMIT=1`).
- Tier-3.2 ONNX CPU OCR cache-rescue pilot using `RapidOCR` (`PP-OCRv6` multilingual/Japanese) in an isolated wheel-only venv (unsetting `OMP_*`, scaling `0..1` scores to `0..100`, JIS X 0208-guarded Shinjitai normalization via `cjk_jp_norm.py` with raw output preserved in `source_text`, preserving prior `tesserocr` history in `content_records`, and reconciling empty placeholders into `blank_pages`).
- End-to-end Schema v4 `catalog.py` dry-run → `--apply` → `sync_vocabulary.py` (`vocabulary 1.1.0`) → `unit_tagging.py` → `evidence_v15.py` (`evidence-1.5`) → `body_index.py` → `finish --deep` → `status` → fixed-seed `sample` workflow and non-destructive `classification_log` rule versioning.
- Repeatable read-only periodic updates via `google-drive-catalog-ops/scripts/periodic_update_drive_catalog.py` (`full` root-reachable BFS with pre-scan `startPageToken`, cursor-based `incremental` `changes.list`, OOXML Workspace export with `extra.export_sha256` separation, mass-`not_seen` abort guard, thread-safe `office_extract` locking, and post-verify backup rotation).

### Known Limitations & Unverified Extensions
- **Tier-3.2 Scale & Evaluation**: Formal CER/WER evaluation against human-transcribed ground truth and full-corpus rescue across uncached images and PDFs remain unverified / in progress.
- **Local VLM OCR Fallback**: Selective CPU/ARM64 local VLM OCR runtime constraints and pitfalls are documented in Tier 3.5, but production batch accuracy, hallucination rates on degraded scans, and automated Tier 3 → Tier 3.5 escalation remain unverified (keep host-specific benchmark numbers in shared memory, not in the skill).
- **Uncapped Multi-Page OCR Waves**: Running OCR beyond initial `--max-pages-per-doc` preview caps on long scanned PDFs requires separate `--out-prefix` resumable state and explicit CPU/time budgeting.
- **Bulk Legacy Image-Cache OCR & Large-Scale Image Triage**: Full-scale OCR across tens of thousands of legacy cached images and Stage 0/1/1.5 image triage remains only partially piloted; Drive MCP image snippets frequently return English AI captions rather than verbatim OCR.
- **Unsupported Image Formats (`HEIF` / `GIF`)**: Drive MCP does not return snippets for `HEIF`/`GIF`; local decoding/OCR support is unverified.
- **Single-Block `drive-mcp-text` Streams**: Tier-1 snippets omit `\f` page breaks and layout coordinates; multi-page structural classification relies on sliding character windows until replaced by Tier-2/Tier-3 page-mapped records.
