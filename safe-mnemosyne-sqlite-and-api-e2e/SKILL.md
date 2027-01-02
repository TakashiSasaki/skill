---
name: safe-mnemosyne-sqlite-and-api-e2e
description: >-
  Safely develop and run E2E tests for Mnemosyne Core SQLite stores, TripleStore
  transactions, and Go OpenAI-compatible proxies using isolated stage DBs,
  scoped API caches, synthetic fixtures, and failure injection. Use when
  testing DB writes, MCP tool error handling, or proxy/SDK compatibility.
---

# Safe Mnemosyne SQLite & API E2E Playbook

Use this skill when modifying or testing Mnemosyne Core, SQLite persistence
layers, or OpenAI-compatible / MCP proxy integrations.

## 1. Preflight & Environment Isolation

1. **Never test against production**: Use a dedicated stage environment and a
   disposable temp directory (e.g., `/tmp/mnemosyne-stage-<id>/`).
2. **Verify resolved DB path**: Before running any write test, confirm which
   database file the process actually opens (e.g., via `resolved_db` in health
   diagnostics or explicit `DB_PATH` env var) so tests never write to the live
   production DB.
   - To resolve the default DB path before launching the server **without**
     triggering module-level DB file creation in `mnemosyne.core.memory`,
     query `mnemosyne.core.banks._default_data_dir() / "mnemosyne.db"`.
3. **Use synthetic fixtures only**: Never copy private user memories or real
   credentials into test fixtures.
4. **Isolate optional backend & Hermes plugin loader tests**:
   - When testing `fastembed` (`[embeddings]`), set `FASTEMBED_CACHE_PATH` and `HF_HOME` inside `$STAGE_DIR` so small ONNX model downloads stay disposable.
   - For Hermes `plugins.memory` loader tests (`test_loader_registers_provider.py`), do **not** install the unrelated `plugins` package from PyPI. Instead, add `ruamel.yaml` to the isolated test venv, point `PYTHONPATH=<hermes-agent-checkout>` at the local Hermes repo, and keep `HERMES_HOME` inside `$STAGE_DIR`.
5. **Isolate all XDG/Mnemosyne/Hermes paths & keep source/venv clean**:
   - Export `HOME`, `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `HERMES_HOME`,
     `MNEMOSYNE_HOME`, `MNEMOSYNE_DATA_DIR`, `MNEMOSYNE_DB_PATH`,
     `MNEMOSYNE_SHARED_DB_PATH`, and `MNEMOSYNE_BANK_DIR` inside `$STAGE_DIR`
     (and clean up `$STAGE_DIR` via `trap ... EXIT`) so `config.yaml` and user
     DBs are never touched.
   - When running isolated MCP + LLM extraction checks with a strict call cap,
     build subprocess env from a clean allowlist (not `os.environ.copy()`) and
     explicitly set `MNEMOSYNE_LLM_CONFLICT_DETECTION=false`,
     `MNEMOSYNE_HOST_LLM_ENABLED=false`, and
     `MNEMOSYNE_SLEEP_MODEL_REFRESH_ENABLED=false`.
   - When running `pytest` against an unmodified source tree or read-only staged
     venv, pass `-o cache_dir="$STAGE_DIR/pytest_cache"` and set
     `PYTHONDONTWRITEBYTECODE=1`.
   - Invoke an explicit `<venv>/bin/python -m pytest` (not a `PATH` `uvx` shim);
     redirecting `HOME` into `$STAGE_DIR` causes an unguarded `uvx pytest`
     wrapper to silently fetch packages from PyPI and switch Python versions
     unless `UV_OFFLINE=1` and an existing `UV_CACHE_DIR` are pinned.
   - When installing a `git archive` snapshot into a fresh venv with `uv pip install`,
     omit `--no-build-isolation` (or pre-install `setuptools` and `wheel`).
   - To stage a pinned fork commit non-editably without polluting the source worktree,
     extract the commit via `git archive` into `$STAGE_DIR/scratch`, build a wheel with
     `uv build --wheel --out-dir "$STAGE_DIR/wheelhouse"`, install `"<wheel>[mcp]"`,
     and assert `mnemosyne.__file__` resolves inside `<stage-venv>/lib/.../site-packages/`.
6. **Verify Go proxy SemVer metadata in linked worktrees**:
   - In linked Git worktrees (`.git` is a pointer file), `go build` (e.g. Go 1.22) may omit `vcs.revision` from `debug.ReadBuildInfo()`.
   - Always check `<proxy-bin> --version` immediately after building; if `+local.<sha>` is missing, pass `-trimpath -ldflags "-X main.sourceRevision=<full-sha> -X main.sourceModified=false"`.
7. **MCP default bank path & `Mnemosyne()` init**:
   - `mnemosyne.cli mcp` (`bank="default"`) writes to `$MNEMOSYNE_DATA_DIR/mnemosyne.db`
     even if `$MNEMOSYNE_DB_PATH` is set to another file.
   - `Mnemosyne.__init__()` does not accept `embeddings=False`; disable embeddings
     via env vars (`MNEMOSYNE_NO_EMBEDDINGS=1`, `MNEMOSYNE_EMBEDDINGS_VIA_API=false`,
     `MNEMOSYNE_EMBEDDINGS_ENABLED=false`).

## 2. SQLite Writer Connection & Atomic Transactions

1. **Share a single writer connection**: Pass the same SQLite writer connection
   to both the core memory store and `TripleStore` / graph index components
   within a write operation. Opening separate concurrent writer connections
   causes `SQLITE_BUSY` errors or split commits.
2. **Wrap multi-table writes in `_deferred_commits` / `SAVEPOINT`**: Substores
   such as `TripleStore.add()` call `self.conn.commit()` internally;
   `_guarded_transaction` alone does not suppress nested commits. Use
   `_deferred_commits(conn, immediate=True)` on `_BeamConnection` so inner
   commits are deferred, caller-owned transactions are isolated via `SAVEPOINT`,
   and `BEGIN IMMEDIATE` retries transient `SQLITE_BUSY` cleanly.
3. **Verify integrity after tests**: Run `PRAGMA quick_check;` on the stage DB
   after failure-injection runs.
   - **Online backup & `vec0` verification**: When backing up live Mnemosyne DBs
     (`primary`, `shared`, `banks/*`) via `sqlite3.Connection.backup` from a `mode=ro`
     URI and comparing per-table row counts, plain `sqlite3` fails with
     `no such module: vec0`. Run the verification with the Mnemosyne venv Python,
     call `conn.enable_load_extension(True); sqlite_vec.load(conn); conn.enable_load_extension(False)`,
     and skip `vec0` shadow tables (`_chunks`, `_rowids`, `_vector_chunks00`, `_info`, `_auxiliary`).
4. **Pass `conn` by keyword to `EpisodicGraph`**: `EpisodicGraph.__init__(db_path=None, conn=None)`
   treats the first positional argument as `db_path`. Calling `EpisodicGraph(conn)`
   silently opens a literal `<sqlite3.Connection object at ...>` file in the
   working directory instead of reusing the connection; always call
   `EpisodicGraph(conn=conn)` (or `EpisodicGraph(db_path=..., conn=conn)`).

## 3. Paid API Guardrails & SDK/Protocol Caveats

1. **Avoid duplicate paid API calls**: Enable a scoped response/embedding cache
   or deterministic mock/stub for repeated E2E runs against OpenAI-compatible
   proxies.
2. **Check `is_error` on MCP tool calls**: A successful JSON-RPC
   transport response does not guarantee tool-level success; in `mcp>=2.0`,
   `CallToolResult` uses snake_case `result.is_error` and
   `result.structured_content` (not `isError`).
3. **Respect Python `mcp` SDK signatures & dry-run before paid calls**:
   - Import `streamable_http_client` (with underscore, not
     `streamablehttp_client`) from `mcp.client.streamable_http`; it yields a
     2-tuple `(read, write)` (do not unpack as a 3-tuple).
   - `InitializeResult` uses snake_case `server_info` (not `serverInfo`).
   - Disable embeddings via env vars (`MNEMOSYNE_DISABLE_EMBEDDINGS=1`,
     `MNEMOSYNE_EMBEDDING_BACKEND=none`, `MNEMOSYNE_NO_EMBEDDINGS=true`), not a
     `no_embeddings=` kwarg on `Mnemosyne(...)`.
   - Before spending any capped paid API call, dry-run client/MCP wiring offline
     (e.g. `session.list_tools()` / local mock) and emit/persist each step's
     verification JSON immediately after that step so a later client bug never
     discards earlier evidence or exhausts the API call budget.
4. **Triage mockable vs. live-API embedding tests**:
   - Run mock/stub-based suites (`test_embedding_api_retry.py`,
     `test_e5a_vector_voice_dense_rewire.py`, `test_wm_vec_*`, and mocked
     `test_reindex_vectors.py` cases) offline first with
     `MNEMOSYNE_NO_EMBEDDINGS=1`.
   - Reserve live `MNEMOSYNE_EMBEDDINGS_VIA_API=true` runs for un-mocked E2E
     tests gated on `E.available()` (e.g.,
     `test_reindex_vectors.py::test_reindex_rebuilds_all_vector_stores_at_active_dim`).
5. **Synthetic-only live Embeddings API verification**:
   - Read the target test source first to confirm it uses only built-in
     synthetic text and never reads user/private DB fixtures.
   - Load `OPENAI_API_KEY` from the host env file inside an isolated subshell
     without echoing keys, tokens, or request headers, and never issue paid
     chat completions.
   - Cap direct API verification probes (e.g., `<= 4` HTTP calls) using
     explicitly synthetic strings, count/report actual API calls, and assert
     expected dimension, `np.isfinite`, and relative cosine similarity
     (`sim_relevant > sim_unrelated`).
6. **Isolated `openai-compat-proxy` + Core MCP extraction checks**:
   - Pass `MNEMOSYNE_LLM_API_KEY` only to the isolated `mnemosyne mcp` process
     (the proxy forwards the incoming `Authorization` header and needs no key
     in its own env).
   - Verify `proxy.log` contains `compatproxy request` with `status=200` and
     expected call count (note: `Mnemosyne.remember(..., extract=True)` can issue
     up to `2` Chat Completions calls per invocation; budget call caps accordingly). If `triples`
     is empty, distinguish model nondeterminism (`status=200`, `finish_reason`,
     no lock errors) from DB contention (`database is locked` /
     `_store_kg_triples: non-fatal failure` in sanitized MCP logs).
   - Before spending live LLM quota, reproduce `Mnemosyne.remember(extract=True)`
     vs. `BeamMemory.remember(extract=True)` offline by monkeypatching
     `extract_facts_safe`, `extract_triples_for_beam`, and
     `embeddings.available = lambda: False`, attaching a `DEBUG` handler on
     `mnemosyne.core.beam` filtered to `_store_kg_triples` / `database is locked`,
     and inspecting `beam.conn.in_transaction` / `_defer_commit` at storage entry.
7. **Preflight schema & MCP `extract=True` before paid LLM calls**:
   - Before issuing any paid Chat Completions request, initialize a disposable
     offline `Mnemosyne(db_path=...)` DB and verify `PRAGMA table_info(...)`
     for all assertion queries so schema mismatches never waste paid API quota.
   - In MCP `mnemosyne_remember`, `extract` defaults to `False`; explicitly pass
     `"extract": true` in tool arguments when testing LLM KG/fact extraction.
8. **Direct Python checks of Mnemosyne 4.0.0 LLM paths through the proxy** (no MCP):
   - There is no `mnemosyne.core.memory.MemoryStore` and no `mnemosyne.core.sleep`. Use module functions
     `mnemosyne.core.memory.remember(...)` / `.sleep(force=True)` (sleep reports `llm_used`, `method`).
   - `ExtractionClient(model=, api_key=, base_url=)` takes a single `model` (not `models=`); `extract_facts()` returns
     subject/predicate/object dicts. It has no `extract_annotations`, so do not budget calls for it.
   - Legacy `local_llm._call_remote_llm_with_model` sends `max_tokens`, `temperature` and `stop`, so it is a good
     plain-text probe that no global JSON forcing is injected.
   - Check the proxy log `transforms=` label to confirm the rewrite happened. `extract_facts` sends only
     `max_tokens` and `temperature`, so `drop_stop` is absent there (expected).

## 4. Failure Injection & Verification

```bash
# Example isolated stage E2E pattern (generic placeholders)
STAGE_DIR="$(mktemp -d /tmp/stage-e2e.XXXXXX)"
export STAGE_DB="$STAGE_DIR/stage.db"

# 1. Run targeted unit/E2E tests against STAGE_DB
pytest -q -rs tests/test_sqlite_savepoint.py

# 2. Verify stage DB integrity after failure-injection rollback tests
sqlite3 "$STAGE_DB" "PRAGMA quick_check;"

# 3. Clean up stage artifacts
rm -rf "$STAGE_DIR"
```

- **Failure-injection check**:
  - *Scoped error & exception caching*: Inside `with ext_mod.scoped_extract_cache():`, invoke
    `extract_facts_safe(...)` followed by `extract_triples_for_beam(...)` with
    identical text against both (a) a local mock HTTP 500 server and (b) an
    uncaught exception from the underlying implementation. Assert `mock.call_count == 1`
    (only `1` HTTP request/invocation) and that wrapper diagnostics record `1`
    failure (guarding `scope.get(...)` against `TypeError` for unhashable keys),
    while direct `extract_facts(...)` re-raises the cached `_ScopedExtractError`
    and a subsequent independent `remember()` retries.
  - *KG partial-failure rollback*: Seed an active triple (e.g. via
    `TripleStore(db_path=...).add(...)`), then inject a failing triple batch
    (e.g. `[("User", "works_on", "X"), ("User", "lives_in", None)]`) and assert
    both the prior `valid_until` update and partial `INSERT` roll back cleanly.
- **E2E DB assertion schema & cleanup guard**: When inspecting `MNEMOSYNE_DATA_DIR/mnemosyne.db`,
  use the actual column names (`working_memory(id, session_id, content, scope)`,
  `facts(fact_id, session_id, subject, predicate, object, source_msg_id)`,
  `annotations(id, memory_id, kind, value, source)`, `triples(subject, predicate, object)`).
  When auditing `facts.session_id`, distinguish regex-extracted rows
  (`fact_<memory_id>_*`) from LLM-extracted rows (24-char hex `fact_id`).
  Wrap DB/log inspection inside `finally:` in its own `try/except` so an
  inspection error never skips `shutil.rmtree(tmp_dir)` or loses saved JSON results.

### Go OpenAI-Compatible Proxy Failure Injection & Lifecycle Checks

- **Go cancellation tests**: the mock upstream must drain `r.Body` and signal "started" before blocking on
  `<-r.Context().Done()`. Drive the proxy handler via `httptest.NewRequest(...).WithContext(ctx)` plus
  `httptest.NewRecorder()` and cancel only after the signal. Cancelling a real client on a timer is racy (the
  upstream context was never cancelled).

- **HTTP/2 `RST_STREAM` / `REFUSED_STREAM` no-retry test teardown**:
  - Set `upReq.GetBody = nil` on outbound `POST` requests so Go's `net/http`
    HTTP/2 transport cannot replay chargeable requests on `REFUSED_STREAM` or
    mid-stream resets.
  - In raw TLS ALPN `h2` failure-injection tests, `http.Transport` keeps the
    underlying TCP/TLS connection open in its idle pool even after
    `RST_STREAM`. Closing only the listener (`ln.Close()`) leaves accepted
    server goroutines blocked in `Read` until `SetDeadline` expires. Always
    call `transport.CloseIdleConnections()` and track/close all accepted
    `net.Conn` instances under a mutex before `wg.Wait()`.
- **Channel-gated `httptest.Server` teardown**:
  - When an `httptest.Server` handler blocks on a test-controlled channel (e.g.,
    `<-releaseUpstream`), register `defer release()` *after* `defer upstream.Close()`
    (using `sync.Once`) so LIFO `defer` unblocks in-flight handlers before
    `upstream.Close()` waits, preventing 10-minute `go test` hangs on `t.Fatalf`.
- **Explicit non-zero loopback port validation**:
  - `net.SplitHostPort("127.0.0.1:")` and `net.SplitHostPort("127.0.0.1:0")`
    both return `err == nil`, which silently binds an ephemeral port. Always
    validate `net.ParseIP(host).IsLoopback()` **and**
    `strconv.ParseUint(port, 10, 16)` with `portNum > 0`.
- **Shutdown deadline vs. `RequestTimeout` and `TimeoutStopSec`**:
  - Align `http.Server.Shutdown` deadline with `WriteTimeout`
    (`RequestTimeout + 20s` grace margin) instead of a short fixed timeout
    (e.g., `5s`) so in-flight paid `POST` requests drain cleanly, and set
    systemd `TimeoutStopSec` higher than that deadline (e.g., `95s` for `60s + 20s`).
- **Strict JSON decoder depth limit**:
  - `encoding/json` `Decoder.Token()` does not enforce `maxNestingDepth` (10000);
    only `Unmarshal`/`Valid` do. A hand-written recursive "duplicate-key-rejecting"
    decoder on `Token()` therefore needs its own depth cap (e.g. 64), checked
    before recursing; otherwise a ~2 MiB body of `[` can force hundreds of MB of
    stack on an unauthenticated loopback request. Add a test with depth 65 -> 400.
- **Queue wait inside the timeout**:
  - Create `context.WithTimeout` *before* acquiring the concurrency semaphore, and
    bound the waiting queue (fail-fast `503`), so wait time + upstream time stays
    below `http.Server.WriteTimeout`. Otherwise a paid upstream response can be
    produced after the write deadline and never reach the client.
- **Forbidden redirects**: with `CheckRedirect -> http.ErrUseLastResponse`, a 3xx is
  still returned as a normal response. Convert 3xx to `502` and log a non-`ok`
  outcome; also treat client cancel during `io.ReadAll(resp.Body)` as `499`.
- **Mnemosyne 4.0.0 key semantics (verified in source)**: the chat path
  (`core/local_llm.py`) reads only `MNEMOSYNE_LLM_API_KEY`; there is no
  `OPENAI_API_KEY` fallback (that exists only for embeddings, `core/embeddings.py`).
  The conflict detector additionally refuses an `http://` base URL when a key is
  set. Re-verify with `rg -n "OPENAI_API_KEY|LLM_API_KEY" <venv>/mnemosyne/core/`
  before documenting key precedence.
- **Avoid false-green server-timeout tests (`go test -coverprofile`)**:
  - When testing server-side timeout/queue-wait branches (e.g., `503 queue_timeout`
    or `504`), set the test client's timeout strictly *longer* than the proxy's
    `RequestTimeout` and assert the exact HTTP status and structured log `outcome`
    (never accept client-side transport aborts as passing, which actually exercise
    `499 canceled`). Confirm non-zero hits on the target branch with
    `go test -coverprofile=...` + `grep <file>:<line>`.

## 5. Rollback

- If a stage test fails or leaves corrupt state, discard `$STAGE_DIR` and
  re-initialize from synthetic fixtures. Live DBs remain untouched.

## 6. Unresolved Risks & Limitations

- Cached or mocked LLM/embedding responses verify local serialization and
  transaction logic, not live upstream provider rate limits, billing quotas, or
  remote schema changes.
