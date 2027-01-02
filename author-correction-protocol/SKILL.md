---
name: author-correction-protocol
description: Procedures and runbooks for executing Author corrections on stacked PR branches, including fast preflight and test isolation (umask, PATH, Git env), two-stage commit separation (frozen tested input vs final submission), sdist/wheel packaging verification without Git on PATH, JUnit subtest accounting, mechanical regression reconciliation against baseline manifests, and non-Author Draft PR handoff.
---

# Author Correction & Evidence Verification Protocol

Use this skill when tasked with an Author correction phase on a stacked PR or formal release candidate branch where code changes must be accompanied by frozen commit separation, packaging contracts, and empirical acceptance evidence.

---

## 1. Preflight & Worktree Preparation

1. **Verify Base State & Remote HEAD**:
   - Query remote PR state and verify observed HEAD:
     ```bash
     gh pr view <target-pr-number> --json number,title,state,headRefName,headRefOid
     git --git-dir=<bare-git-dir> rev-parse github/<base-branch>
     ```
   - Confirm no conflicting or dangling follow-up PRs exist on the target branch.
2. **Worktree Registration**:
   - If operating in a bare-repository multi-worktree environment (e.g. `AGENTS.md` guidelines), register the new branch name in the root `AGENTS.md` before creating the worktree.
   - Create the worktree from the verified base HEAD:
     ```bash
     git --git-dir=<bare-git-dir> worktree add -b <new-branch> <worktree-path> <base-head>
     ```
3. **Fast Preflight & Test Isolation Requirements**:
   - Verify runtime prerequisites before running heavy suites:
     - **Standardized Local Python & SQLite**: In repositories with manifest-pinned standalone runtime support (`git-repo-db` per ADR 0032):
       - **Bootstrap First**: Run `./scripts/setup-local-python.sh` (or `./scripts/setup-local-python.sh --offline`). Never rely on host system Python/SQLite (e.g. Ubuntu 24.04 SQLite 3.45.1 violates the $\ge 3.51.3$ floor).
       - **Incompatible `.venv` Handling**: If an existing virtual environment uses a different or unverified interpreter, the bootstrap fails closed. Use `./scripts/setup-local-python.sh --migrate-venv` to preserve the old environment under a timestamped name (`.venv.migrated-<timestamp>`) rather than destructively deleting it.
       - **Consistent Execution Launcher**: Execute all development and test commands via `./scripts/local-run.sh <command>` or `.venv/bin/python`. This places `.venv/bin` first on `PATH`, exports `UV_PYTHON`, `CI_PRODUCT_PYTHON`, `CI_RUNTIME_REFERENCE`, and prevents silent fallback to system Python.
       - **Dynamic Loader Rejection**: Ensure no `LD_PRELOAD`, `LD_LIBRARY_PATH`, or `PYTHONHOME` overrides are set. The launcher and bootstrap fail closed if dynamic loader substitutions are detected.
     - **SQLite Capability Floor**: Require native SQLite >= 3.51.3 with `STRICT`, JSON, FTS5 trigram, mutexes (`threadsafety != 0`), and WAL capabilities.
       - *Note on WAL verification*: Set `PRAGMA journal_mode=WAL` before executing DML operations (`INSERT`) or use autocommit mode. Python `sqlite3` implicitly begins a transaction on DML, which causes SQLite to return the current journal mode (e.g. `delete`) without switching or raising an error.
     - **Locked Dependencies**: Verify exact locked versions in `uv.lock` (e.g. via `tomllib`), rather than merely checking package presence or unpinned `importlib.metadata`.
     - **Fast Preflight Script**: Run `./scripts/local-run.sh python scripts/preflight_access.py` (or component preflight) to verify console scripts, shebangs, locked dependencies, umask, and SQLite capabilities in < 1s before running suites.
     - **Console-Script Identity**: Verify console-script shebang matches `sys.executable`, module origin resolves to local repository source (`src/`), and execute `--version`. Prepend `Path(sys.executable).parent` to `PATH` and export to `GITHUB_PATH` in CI.
     - **Console-script on PATH**: Ensure virtualenv bin (`Path(sys.executable).parent`) is prepended to `PATH` in test fixtures / preflight so subprocesses can find project executables (`repo-catalog`).
     - **Umask 0o022 Enforcement**: Ensure default umask is strictly `0o022` (not host `0002`), preventing `0o775` directories from failing permission/security checks (`st_mode & 0o022`).
     - **Git Author & Editor**: Export standard test identity (`GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL`, `GIT_COMMITTER_NAME`, `GIT_COMMITTER_EMAIL`, `GIT_EDITOR="true"`).
     - **Non-Container Tool Caches**: When running packaging and virtual environment tests outside Docker containers, ensure tool caches (e.g. `UV_CACHE_DIR`) point to a writable temporary directory (`UV_CACHE_DIR=/tmp/uv-cache`) rather than container-default paths (e.g. `/workspace/.cache/uv`), avoiding `os error 13 (Permission denied)`.
     - **GitHub CLI Field Enumeration**: When inspecting pull request state via `gh pr view`, explicitly pass field lists (e.g. `--json number,title,state,headRefName,headRefOid`) to avoid failures from deprecated GitHub GraphQL fields such as `projectCards`.
   - Implement a fast sub-second preflight check (`scripts/preflight_*.py`) to fail early before executing long suites.
4. **QEMU Cross-Architecture Verification & Static Musl Binaries**:
   - When verifying cross-architecture environments (e.g. testing x86_64 bootstrap on an aarch64 host via `tonistiigi/binfmt` and Docker):
     - **Glibc vs Musl in User Emulation**: Glibc-linked binaries for multithreaded Go/Rust CLI tools (such as `uv`) can crash with `signal 11 (Segmentation fault)` under QEMU user emulation due to thread-local storage (TLS) or clone syscall translation faults. Always install and invoke statically-linked musl binaries (e.g. `uv-*-unknown-linux-musl`) inside QEMU container environments.
     - **Persistent Volume Mounts for Idempotency**: Avoid ephemeral root or home directories that are destroyed between container runs. Symlinks in `.venv/bin/python` point to the standalone distribution path in the user's home directory (`~/.local/share/...`). Mount a persistent volume (e.g. `-v /tmp/work/home:/workspace/home`) so sequential runs test real caching and idempotency without broken symlinks.
5. **ARM64 Page Size Alignment & Memory Model Audits**:
   - **64KB ELF Segment Alignment**: On aarch64, Linux kernels can run with 4KB, 16KB, or 64KB page sizes. Ensure all prebuilt executables and native C/Rust wheels (e.g. `python3`, `ruff`) are compiled with max-page-size 64KB alignment:
     ```bash
     readelf -l <binary> | grep -E "LOAD|Align"
     ```
     Confirm the `Align` value is `0x10000` (64KB = 65,536 bytes) across all loadable segments.
   - **SQLite Atomic Intrinsics on Weakly Ordered Memory**: On weakly ordered ARM cores, verify SQLite was built with hardware memory barriers:
     ```bash
     python3 -c "import sqlite3; con = sqlite3.connect(':memory:'); print('\n'.join(r[0] for r in con.execute('PRAGMA compile_options;')))" | grep ATOMIC
     ```
     Confirm `ATOMIC_INTRINSICS=1` and `MUTEX_PTHREADS` are present.
6. **Idempotent Pytest Plugin and Option Registration**:
   - When plugins are loaded via both command-line (`-p module.path`) and project `conftest.py` hooks:
     - **Plugin Registration Guard**: In `pytest_configure(config)`, verify `if not config.pluginmanager.has_plugin("<plugin_name>"):` before calling `config.pluginmanager.register(plugin, name="<plugin_name>")` to prevent `ValueError: Plugin name already registered`.
     - **Option Registration Guard**: In `pytest_addoption(parser)`, inspect existing options across `parser._groups` (or check option names) before calling `group.addoption()` to avoid `ValueError: option names {'--flag'} already added`.
7. **Cross-Worker `build_once` Path Resolution & Cache Fingerprint Binding**:
   - When using pytest-xdist, `tmp_path_factory.getbasetemp()` in a worker process resolves to a worker-specific subdirectory (`.../popen-gw0/`).
   - To enable atomic build sharing via `fcntl.flock`, walk up to the session parent directory.
   - **MANDATORY Tree/Root Binding**: Never use a fixed directory path (like `base / "package-distributions"`). The cache path MUST be bound to the input tree SHA or source root fingerprint (e.g. `hashlib.sha256(str(root.resolve()).encode()).hexdigest()[:12]` or `git rev-parse HEAD^{tree}`):
     ```python
     base = tmp_path_factory.getbasetemp()
     while base.name.startswith("popen-gw"):
         base = base.parent
     # Bind cache directory to source root identity / tree fingerprint
     cache_key = hashlib.sha256(str(root.resolve()).encode()).hexdigest()[:12]
     products = build_once(base / f"pkg-dist-{cache_key}", builder)
     ```
   - **Isolation Fallback for Adversarial Specimens**: If a test monkeypatches or redirects `ROOT` to an adversarial, invalid, or synthetic specimen directory, verify whether `root == REPOSITORY_ROOT`. If `root` has been overridden, fall back to an isolated test-specific temporary directory (`tmp_path / "pkg-specimen"`) so pre-built legitimate artifacts are never returned to adversarial validation suites.

---

## 2. Independent Reproduction & Implementation

1. **Genuine Context Reproduction**:
   - Do not rely on monkey-patched or isolated unit tests for reproduction.
   - Issue genuine service-level contexts and run production entry points (e.g., store transactions, adapter mutations).
   - Measure queue length, intermediate allocations, and attribute accesses (`__getattribute__`).
2. **Implementation & Focused Tests**:
   - Implement the fix ensuring capacity pre-reservation and boundary bounds are checked **before** attribute accesses, intermediate list allocations, and queue extensions.
   - Trap callback exceptions fail-closed with `except AdmissionRefused: raise` followed by `except Exception: charge(work=1); raise AdmissionRefused(...)` to avoid double-charging.
   - Write comprehensive regression tests covering:
     - Selection limit lower than budget limit
     - Budget limit lower than selection limit
     - Prior cumulative work exhaustion
     - Existing pending sibling items counting against capacity
     - Exact boundaries (exact cost succeeds; 1 unit below fails)
     - Zero and exhausted initial capacity
     - Single refusal accounting without double-charging
   - Verify code formatting and linting:
     ```bash
     ./scripts/local-run.sh ruff check src tests scripts
     ./scripts/local-run.sh ruff format --check src tests scripts
     ```
   - **Pre-Push Static Verification & Call-Site Dependency Indexing**:
     - Before committing or pushing stacked branches, always run static linting and formatting checks. A single unused import (e.g. `from pathlib import Path`) or unformatted file will fail CI static analysis gates regardless of green test suites.
     - Fix formatting with `./scripts/local-run.sh ruff format src tests scripts packages` and verify zero lint errors with `./scripts/local-run.sh ruff check src tests scripts packages`.
     - **Call-Site Dependency Index Audit**: If any product source under `packages/*/src/repo_catalog/` or `src/repo_catalog/` is modified, the file SHA-256 hashes indexed in `docs/implementation/callsite-dependencies.json` will drift, failing the `Access registry focused verification` CI check. Regenerate and verify the index locally before committing:
       ```bash
       ./scripts/local-run.sh python3 scripts/audit_callsite_dependencies.py
       ./scripts/local-run.sh python3 scripts/audit_callsite_dependencies.py --check
       ./scripts/local-run.sh python3 scripts/build_p1_schema.py --check
       ./scripts/local-run.sh python3 scripts/audit_p1_schema.py --check
       ./scripts/local-run.sh python3 scripts/audit_implementation_boundary.py --check
       ./scripts/local-run.sh python3 scripts/audit_context_registration.py
       ```
   - **ResourceWarning & Descriptor Leak Prevention in Unit Tests**:
     - Never mock output streams using `patch("sys.stdout", new=open(os.devnull, "w"))`. Unclosed file descriptors trigger `ResourceWarning: unclosed file` in Python 3.12+ stdlib test discoverers and leak file descriptors across long test suites.
     - Always use `patch("sys.stdout", new_callable=io.StringIO)` or context-managed `contextlib.redirect_stdout(io.StringIO())`.
3. **Behavioral Contract Resolution vs. Premature Envelope Fencing**:
   - Verify whether test failures occur prematurely during fixture setup or envelope instantiation (e.g. `replace(package, ...)` before `receive()` and core assertions execute).
   - Premature envelope validation failures mask downstream assertions (such as verifying no-side-effects on related stores, empty unadmitted tables, or independent selection subsets).
   - Consult authoritative domain ADRs to align architectural boundaries (e.g. deferring staged identification in paired packages to selective exchange preflight so Core-only selection succeeds).
   - Prefer an executable passing behavioral test over categorizing premature failures as accepted barriers. Converting a failure into a passing test transitions it cleanly to `RESOLVED` in regression reconciliation.
4. **Stage Fence vs. Admission Context Precedence Invariant**:
   - When implementing or modifying intake pipelines that enforce both architectural stage fences (e.g. `UnsupportedResourceStage` for staged/prohibited stages) and admission authority checks:
     - **Precedence Rule**: Architectural stage fences on incoming units/resources MUST be evaluated **before** initializing admission contexts, touching context storage, or verifying caller credentials.
     - **Signature Preservation**: Evaluating admission authorization before stage fences causes prohibited inputs to fail with `AdmissionRefused` (`PERMISSION_DENIED`) instead of `UnsupportedResourceStage`. This mutates the failure signature, causing broad regression comparators to flag blocking `CHANGED_FAILURE` violations.
     - **Fail-Closed Default**: Ensure the stage fence check runs unconditionally on disk-backed catalogs before entering transaction or authorization boundaries.
5. **Selective Exchange Prevalidation Decoupling Invariant**:
   - When exchanging multi-section wire packages (e.g., Core + Context) where the receiver selects a subset of sections (`want_context=False`):
     - **Structural Prevalidation Decoupling**: Structural schema validation and role/member consistency checks (`_prevalidate_context_section`, `validate_context`) MUST run whenever the package contains that section, regardless of receiver selection. This guarantees malformed provider packages fail closed during preflight.
     - **Stage Fence Scoping**: Architectural stage fences (`preflight_i2_context`, which rejects unsupported resource stages) MUST only be evaluated when `want_context=True` (i.e. the receiver actually intends to admit that section).
     - **Supplied Wire Identification vs. Genuinely Staged Resources**:
       - A resource is genuinely staged only when all four identification columns (`identifier_namespace_kind`, `identifier_namespace_id`, `document_kind`, `provider_document_id`) are `None`.
       - Legitimate staged resources in unselected Context defer wire identification to stage-specific preflight handlers (`preflight_i2_resources`), permitting Core-only selection to succeed without Context schemas.
       - **Mandatory Pure Semantic Validation for Supplied Declarations**: If any identification column is non-None, the declaration is NOT genuinely staged; it MUST undergo DB-independent pure semantic validation (`ResourceIdentification.from_wire(row)`) in `validate_rows` and `validate_context` regardless of receiver selection (`want_context=False`), failing closed with `INVALID_IDENTIFICATION` before Core authority mutation.
       - In `validate_context_bindings`, skip only genuinely staged rows (`all(row.get(k) is None ...)`); never catch and swallow `(ValueError, TypeError)` indiscriminately.
6. **Transparent Connection Proxy Unwrapping for Capability Fixtures**:
   - When evaluating environment capabilities or disposable test fixtures (e.g., `is_isolated_transfer_fixture`):
     - **Unwrap Connection Wrappers**: Do not rely on direct type comparisons (`isinstance(db, sqlite3.Connection)`) or superficial attributes. Traverse transaction wrappers, proxy objects, and connection adapters (`getattr(db, "_connection", None) or getattr(db, "_db", None)`) down to the underlying raw database connection.
     - **Eliminate Test Imports in Production Code**: Capability probe helpers and sentinel fixtures must reside within production domain packages (`resource_stage.py`) rather than importing helper symbols from `tests.*`, avoiding circular dependencies and linting violations (`E402`).
7. **Recovery Coordinator Authority & Idempotent Replay Ordering**:
   - When performing database salvage or recovery into a fresh destination:
     - **Genuine Scoped Authority**: Construct and supply an explicit, genuine admission context with finite transaction leases (`ctx_store.transaction(admission=ctx_admission)`). Never bypass authorization via raw unguarded SQL or relax ordinary mutation checks.
     - **Replay vs. Qualification Ordering**: In transactional admission (`admit_transfer_event`), verify existing text and replay receipts **prior** to re-evaluating qualifications. Re-evaluating qualifications before checking replay breaks idempotent re-execution when mapping withdrawals occur.
     - **Candidate Fault Containment**: Validate candidates against stored text and schemas without aborting the salvage pipeline for independently valid subsequent candidates (ADR 0031 R17).

---

## 3. Two-Stage Commit Separation Protocol

### Stage 1: Freeze Tested Input
Commit **all** executable product code, tests, helper scripts, and CI workflow definitions to establish the exact tested input identity:
```bash
git add src/ tests/ scripts/ .github/workflows/ pyproject.toml
git commit -m "fix(<scope>): <description of correction>"
git rev-parse HEAD          # Recorded as Tested Input Commit
git rev-parse HEAD^{tree}   # Recorded as Tested Input Tree
```
Do not modify `src/`, `tests/`, `scripts/`, or `.github/` after this commit. Stage 2 must contain solely evidence files.

#### Forward-Commit Two-Stage Separation (No Force-Push / Rebase)
If hosted CI reveals an environment, workflow, or packaging defect after Stage 1 and Stage 2 commits have been pushed, and repository rules prohibit `force-push/rebase`:
1. Commit the executable fix cleanly as a new commit (Commit 3) touching only `src/`, `tests/`, `scripts/`, or `.github/`.
2. Re-run verification and update evidence receipts.
3. Commit the updated evidence receipts as Commit 4 touching strictly `docs/implementation/evidence/`.
4. Record Commit 3 as the superseding Tested Input Commit and Commit 4 as the Final Submission Commit.
5. Verify equivalence: `git diff Commit3..Commit4 -- src tests scripts pyproject.toml .github` must be strictly empty.

### Stage 2: Packaging Contract & Sdist Equivalence
Execute the packaging and distribution verification:
1. Build direct sdist and wheel:
   ```bash
   python -m hatchling build -t wheel -t sdist -d /tmp/dist/direct
   ```
2. Validate sdist contract budgets:
   ```bash
   python scripts/check_sdist_contract.py --sdist /tmp/dist/direct/*.tar.gz ...
   ```
3. Extract sdist and build derived wheel without Git on `PATH`:
   ```bash
   env -i PATH="<venv-bin>:/usr/bin" GIT_CONFIG_NOSYSTEM=1 \
     python -c "import hatchling.build, sys; print(hatchling.build.build_wheel(sys.argv[1]))" /tmp/dist/derived
   ```
4. Verify bit-for-bit wheel equivalence:
   - Check member count, CRC, file sizes, and full zip SHA-256 between direct and derived wheels.
   - Require `equal_full_zip_bytes: true`.
5. **Quarantine Build Workspaces and Virtualenvs from CI Retention Paths**:
   - Distribution verification scripts that extract `git archive` source trees or construct test virtual environments must place temporary working directories in a disposable scratch directory (`tempfile.TemporaryDirectory`) outside the designated CI publication/artifact directory.
   - Retaining temporary source archives (400+ MB) and virtualenvs (20+ MB) inside artifact publication paths creates severe CI upload bloat (800+ MB), saturates network bandwidth, and increases job run times by minutes.
   - The retained artifact directory MUST only contain immutable distribution deliverables (`.whl`, `.tar.gz`), JSON execution receipts, journals, and JUnit XML.
6. **Cryptographic Artifact Mapping with Bit-for-Bit Identity Support**:
   - When discovering or reusing pre-built artifacts (such as direct wheel and sdist-derived wheel) by cryptographic hash:
   - Direct and sdist-derived wheels can achieve bit-for-bit equivalence (`direct_sha == swheel_sha`).
   - Avoid using `if ...: ... elif ...:` ladders where matching the first hash skips evaluating the second role. Use independent `if` statements or explicit identity handling:
     ```python
     for f in dist_dir.iterdir():
         h = hashlib.sha256(f.read_bytes()).hexdigest()
         if h == direct_sha:
             direct = f
         if h == swheel_sha:
             swheel = f
         if h == archive_sha:
             archive = f
     ```

### Stage 3: Multi-Cohort Scanner Execution
Run empirical probes across four standardized cohorts:
1. `source-unfixed`: Base PR HEAD extracted via `git archive <base-head> src`.
2. `source-fixed`: Working tree source (`src/`).
3. `direct`: Isolated venv with installed direct wheel (`--no-deps`).
4. `derived`: Isolated venv with installed derived wheel (`--no-deps`).

Record before/after measurements in `summary.json`, `executions.json`, and mutation outputs.

### Stage 4: CI Workflow Stream Separation
In CI definitions (e.g. `.github/workflows/`):
1. **Separate Scoped Acceptance from Broad Regressions**:
   - **Stream 1 (Scoped Acceptance)**: Executes strictly the scoped component acceptance tests. Must achieve 100% PASS with 0 failures/errors, verified by acceptance ledger audits.
   - **Stream 2 (Broad Regression)**: Executes the broader regression suite with `set +e` to capture full JUnit XML and logs without early abort.
2. **Mechanical Manifest Reconciliation**:
   - Reconcile broad regression XML against the authoritative baseline manifest (`scripts/compare_*_regressions.py`).
   - **Regression Comparator Invariants**:
     - **Explicit Statuses**: Explicitly represent `PASS`, `FAIL`, `ERROR`, `SKIP`, and `UNEXECUTED`. Never treat `<skipped>` elements as `PASS`.
     - **Multi-Phase History**: Preserve all execution records per node ID `(classname, name)` across `setup`, `call`, `teardown`, and subtests without overwriting.
     - **Scoped Expected Manifest**: Require an `--expected` manifest parameter to partition baseline nodes into in-scope vs out-of-scope; never label unexecuted baseline nodes as deleted.
     - **Multi-Dimensional Failure Comparison**: Compare failure phase (`setup`/`call`/`teardown`), refusal code, exception type, and assertion message to distinguish unchanged inherited failures from changed failures or progress.
       - **Anti-Pattern: Test-Name Shortcuts**: Never classify failures based on test function name or class name substrings. Matching must inspect verified failure content, exception types, and refusal codes.
       - **Anti-Pattern: Unknown Metadata False Equivalence**: Never treat `None == None` (missing refusal code or assertion) as evidence of failure identity. Unresolvable failure signatures must be classified as `CHANGED_FAILURE` requiring investigation.
       - **Anti-Pattern: Refusal Category Conflation**: Never lump differing refusal codes (e.g. `PERMISSION_DENIED` vs `INVALID_IDENTIFICATION`) or mismatched exception types into a composite status without verifying exact code and exception equality.
       - **Progress to Known Barrier**: Distinguish tests progressing from earlier barriers to documented later barriers from unexplained failure mutations.
         - **Constrained Progression Scope**: Progression dispositions must be strictly constrained to explicitly reviewed node IDs and concrete baseline/current signatures (`b_exc`, `b_code`, `c_exc`, `c_code`). Unreviewed nodes or differing baseline codes (e.g. baseline `INVALID_IDENTIFICATION` instead of `PERMISSION_DENIED`) must remain blocking `CHANGED_FAILURE`.
         - **Anti-Pattern: Assertion Substring Inference**: Never infer exception types or refusal codes from substrings in `reached_assertion`, error messages, or traceback texts (e.g. checking if `"ExchangeError"` is in `str(assertion)` when the actual exception is `AssertionError`).
         - **Counterexample Rejection**: Formally test and reject both counterexamples: (1) baseline `AdmissionRefused/INVALID_IDENTIFICATION` -> current `ExchangeError/INVALID_IDENTIFICATION`; (2) baseline `AdmissionRefused/PERMISSION_DENIED` -> current `AssertionError` with assertion text containing substring.
     - **Strict Acceptance Policy**: Strict policy must reject empty/truncated XML (`total_executed == 0`), unexpected skips, added failing nodes, environment failures, and changed failures. Separate failure classification from acceptance policy.
     - **Pytest Exit Code Preservation**: Capture broad regression pytest exit code; permit exit code 1 only when complete results are reconciled under a documented scoped policy; strictly reject codes 2 (interrupted), 3 (internal error), 4 (usage error), and 5 (no tests collected).
   - **Workflow Collection Signature Collisions**:
     - When offline inventory tools (such as `verify_i5_offline.py`) parse workflow YAML matching `uv run --no-sync pytest ... --collect-only` to discover `ci_targets()`, ensure broad regression collection uses an alternative signature (e.g. `uv run --no-sync python -m pytest ... --collect-only`) to prevent `ValueError: expected one focused CI collection command`.
   - **Decoupled Verification and Fail-Closed Runner Status**:
     - A test runner process (e.g. `pytest`) may exit zero when all executed tests pass, yet derived verification checks (exact node reconciliation, duplicate node detection, missing JUnit XML, or unindexed journal entries) fail.
     - The runner MUST decouple the raw child process exit code from derived verification status:
       - Preserve original subprocess exit code in metadata: `record["child_exit_code"] = child_exit`.
       - Compute derived verification exit code: `record["verification_exit_code"] = 1` for reconciliation inconsistencies, `2` for missing/corrupted evidence.
       - Return `child_exit if child_exit != 0 else verification_exit_code` to ensure CI fails closed on verification failure.
   - **Host-Wide Advisory Locks for Multi-Worktree Concurrency**:
     - When test runners allocate worker concurrency via advisory file locks (`fcntl.flock`), deriving lock paths from invocation output directories (e.g. `args.output / ".resource.lock"`) partitions the lock and fails to coordinate independent checkouts/worktrees on the same host.
     - The lock path MUST default to a shared user-scoped location: `os.environ.get("CI_RESOURCE_LOCK")` or `Path(tempfile.gettempdir()) / f"<project>-{os.getuid()}-resource.lock"`.
     - In PID liveness checks (`os.kill(pid, 0)`), catch `errno.EPERM` as an active process rather than assuming the process has terminated.

---

## 4. Evidence Generation, Reconciliation & Final Submission

1. **Superseding Evidence Directory**:
   - Create a new directory `docs/implementation/evidence/<phase-identifier>/`.
   - Never overwrite or delete prior historical evidence directories.
2. **Accounting Invariants & Subtest Reconciliation**:
   - Distinguish top-level testcase XML elements from subtest passes:
     $$\text{Top-level testcases} + \text{Subtest passes} = \text{Root suite tests attribute}$$
   - Trace collection discrepancies between unfiltered (`pytest --collect-only -o addopts=`) and filtered (`-m "not live and not benchmark"`) collections.
3. **Mechanical Non-Success Reclassification & Authoritative Failure Mapping**:
   - **No Substring / Test-Name Heuristics**:
     - Never classify inherited, known, or waived failures based on test names or path patterns (e.g. `"test_transfer_"` in node ID). Doing so masks newly introduced regressions that match the pattern.
     - Unreconciled failures must default to `UNCLASSIFIED_FAILURE`. Only mechanical comparison against the authoritative baseline comparator maps failures to `STAGE_TRANSFER` (inherited), `CHANGED_FAILURE` (different exception or message than baseline; treated as an active regression), or `NEW_REGRESSION`.
     - Filter commands (`--new-only`) must exclude ONLY verified inherited non-successes, keeping unclassified, changed, and new failures visible and blocking.
   - **Exact-Once Test-Node Reconciliation (Dual Condition)**:
     - Exact reconciliation (`EXACT_ONCE_MATCH`) requires TWO conditions:
       1. **Multiset Equality**: `Counter(selected_nodes) == Counter(executed_nodes)`.
       2. **No Duplication**: `max(Counter(executed_nodes).values(), default=0) <= 1` (or `duplicate_nodes == []`).
     - Matching count numbers alone (`len(selected_nodes) == executed_count`) or multiset equality with duplicate executions must fail closed as `NODE_MISMATCH`.
   - **Streaming CI Log Filtering & Secure Receipt Extraction**:
     - **Streaming Filter**: Stream log files line-by-line using a generator; never load multi-megabyte job logs into memory with `readlines()`.
     - **Timestamp and BOM Tolerant Matching**: GitHub Actions downloaded logs prepend ISO 8601 timestamps and optional BOMs (`^\ufeff?(?:\d{4}-\d\d-\d\dT\S+ )?CI_RECEIPTS_DATA_V1`). Anchoring regexes to optional timestamps prevents matching script echoes while properly stripping Base64 payload lines.
     - **Secure Extraction Protocol**:
       - Require matching `CI_RECEIPTS_BEGIN_V1 <digest> <len>` and `CI_RECEIPTS_END_V1 <digest>`.
       - Enforce compressed size budget (<2 MiB) and uncompressed safety budget (<50 MiB).
       - Reject zip-slip directory traversal (`..` or leading `/`) and duplicate zip member names.
       - Strictly verify every member's byte count and SHA-256 against `receipt-index.json`.
       - Extract into a temporary staging directory and publish atomically via rename only after all validation passes.
       - Reject multiple candidate bundles unless `--digest` is explicitly passed.
   - Never group all failures under blanket labels (e.g. "Transfer failures").
   - Inspect failure text and exception types to classify:
     - `STAGE_TRANSFER`: `UnsupportedResourceStage` or SQL trigger fences (`i2_transfer_stage_fence`).
     - `ADMISSION_PERMISSION_DENIED`: Context admission authorization refusals (`PERMISSION_DENIED`, `INVALID_IDENTIFICATION`).
     - `RECOVERY_ADMISSION`: Context document write refusals during recovery.
     - `ENVIRONMENT_*`: Missing executable on PATH, missing wheelhouse, git config.
   - Never label environment errors as product regressions, and never claim staged fence failures as resolved without empirical pass receipts.
4. **Reconcile Historical Discrepancies**:
   - If prior PR bodies and reports contain differing commit hashes, inspect actual Git objects using `git cat-file -t <hash>`.
   - Identify the genuine Git commit object and document any transcription typos in `REPORT.md`.
   - **Strict Git Object Resolution**: Never invent or complete full 40-character SHAs from short 7-8 character prefixes; always resolve exact commit and tree SHAs using `git rev-parse <ref>` or `git rev-parse <ref>^{tree}`.
5. **HCI-L01 Complete Byte Provenance**:
   - Generate `provenance.json` with exact unstripped byte counts, SHA-256 hashes, and Git blob OIDs (`git hash-object`).
   - Do not include `provenance.json` inside its own file listing.
6. **Final Submission Commit**:
   - Commit strictly the evidence directory:
     ```bash
     git add docs/implementation/evidence/<phase-identifier>/
     git commit -m "docs(evidence): record <phase> correction and acceptance evidence"
     ```
   - Assert executable code equivalence:
     ```bash
     git diff <tested-input-commit>..<final-submission-commit> -- src tests scripts pyproject.toml .github
     ```
     Must return an empty diff.

---

## 5. Draft PR Submission & Review Handoff

1. **Push Branch & Open Draft PR**:
   ```bash
   git push -u github <new-branch>
   gh pr create --repo <repo> --base <base-branch> --head <new-branch> --draft \
     --title "fix(<scope>): <summary>" --body "..."
   ```
   - **CI Watch Propagation Latency Guardrail**: After creating a PR or pushing a force-update (`git push --force-with-lease`), GitHub Actions requires several seconds to register the check suite. Running `gh pr checks <PR> --watch` immediately will fail with `no checks reported on the '<branch>' branch` (exit code 1). Always wait 5–10 seconds (or poll until `gh pr checks <PR>` reports pending checks) before initiating `gh pr checks <PR> --watch -i 10`.
2. **Non-Author Handoff & Self-Approval Prohibition**:
   - In accordance with repository review policies, Authors **must not** declare an independent `PASS`.
   - The report and findings verdict must remain **`INCOMPLETE / FAIL`** pending non-Author independent acceptance review.
3. **Supplementary Review & Explicit Supersession Protocol**:
   - When an Author rectifies an underlying contract or hardens comparator semantics after an earlier review cycle, a supplementary non-Author independent review must be performed on the new frozen SHA.
   - The supplementary review report must contain an **Explicit Supersession Statement** documenting why the prior review's conclusions (e.g. regarding accepted progression barriers) are superseded, while preserving historical evidence directories and audit trails without rewriting history.
4. **GitHub CLI GraphQL Deprecation Fallback**:
   - If `gh pr edit <PR> --body-file <FILE>` fails due to GraphQL deprecation warnings (such as `Projects (classic) is being deprecated in favor of the new Projects experience`), update the PR body via GitHub REST API:
     ```bash
     gh api -X PATCH /repos/:owner/:repo/pulls/<PR> --field body=@<body-file>
     ```
