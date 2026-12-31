---
name: policy-pep517-build-closure
description: Design, implement, or qualify deterministic PEP 517 build closures for trusted Policy runtimes when a backend or build dependency could be selected from an index. Keep canonical build trust in Policy; this skill does not authorize Site workarounds, merges, or deployment.
metadata:
  short-description: Secure Policy runtime builds
---

# Policy PEP 517 build closure

Use this skill for the `TakashiSasaki/templates` Policy authority when a trusted runtime builds a Git-sourced Python project and PEP 517 may execute a backend or build dependency whose bytes are not bound by the reviewed Policy inputs. It covers diagnosis, architecture, implementation, and requested qualification. Policy owns the build semantics; Site consumes reviewed Policy material.

## Trace and reproduce the real build path

- Identify the target Policy worktree and read the workspace and project instructions. Follow their sync, branch, and validation rules.
- Resolve the selected toolchain from the exact trusted input snapshot consumed by the workflow. It may be a frozen base snapshot rather than the current candidate or worktree. Inspect that exact revision's `pyproject.toml`, runtime lock, installer command, workflow permissions, cache identity, runtime manifest, and attestation path.
- Trace the actual command from environment creation through runtime freeze. Determine whether pip's isolated PEP 517 environment can resolve build requirements independently of the runtime lock. `--no-deps` on a Git install does not disable build isolation or pin its backend.
- Reproduce the old path through the real CLI/process boundary where safe. Use a controlled fixture or tripwire index to demonstrate backend execution; do not execute unreviewed package-index code while privileged workflow credentials are available.
- Record the exact source revision and pyproject blob, old command, credential boundary, and what the existing installed-set checks do and do not establish.

## Hold the build closure before execution

The invariant is: **every executable byte used to build the selected trusted Policy toolchain is review-bound before execution.** A version constraint or exact Git source SHA alone does not establish this.

Prefer an explicit Policy-owned artifact closure and disposable builder:

1. Bind package name, exact version, artifact identity, and SHA-256 for the build frontend, backend, and every executable transitive build dependency. Include wheel filename/tags or equivalent identity and the source needed to retrieve each artifact. Trace where the frontend comes from, including `venv`-seeded pip or the runner image; do not assume the runtime lock covers it. Pin and digest the frontend too when it executes the build.
2. Fetch or stage artifacts before privileged construction where practical. Treat the network as an untrusted byte source: verify the complete artifact digest before installation, import, or execution. A digest check after execution is too late.
3. Install only the reviewed closure into a disposable builder. Build the exact Git revision with no isolated environment and no index resolution (for pip, use the equivalent of `--no-build-isolation` and `--no-index`). Missing local inputs must fail closed; they must not trigger resolver fallback.
4. Parse the target revision's build-system declaration and compare it with the reviewed contract: backend name, exact supported requirement set, and any dynamic build requirements. Reject malformed, expanded, mismatched, or unsupported declarations.
5. Produce and verify an exact wheel, then install that wheel into the trusted runtime without build tools. Keep runtime dependency installation on the reviewed runtime lock and enforce the existing final installed-set, `pip check`, and distribution contracts.

Keep artifact staging and backend execution away from OIDC, attestation, package-write, and other privileged credentials when the workflow can do so. Document the actual job/step permissions and ordering; do not assume that clearing one environment variable removes credentials available to the process. If the design cannot separate the build from privilege, prove that the builder has no unconstrained resolver or credential path.

## Bind construction identity and release trust

Include the build-closure content digest and builder contract in runtime/cache/attestation identity alongside the exact toolchain revision, runtime-lock digest, and applicable Python/platform identity. Bump cache/attestation schema or namespace when necessary so an old runtime built without closure provenance cannot satisfy the new identity.

Audit the release toolchain descriptor, installer publication descriptor, runtime manifest and lock binding, installer/runtime attestations, distribution checks, and release-state validators. Distinguish implementation candidate, reviewed candidate, promotion, self-host adoption, and downstream adoption. Do not change stable publication pins solely because implementation source changed, and avoid self-referential release identities.

A trust-model change needs an architecture decision. Compare isolated index resolution, version-only pinning, a digest-bound artifact closure with a deterministic builder, and a prebuilt reviewed Policy distribution. Explain which executable bytes each option binds and where they execute in the release lifecycle.

## Qualify the security properties

When implementation validation is requested, add direct regressions at the relevant parser, subprocess, and workflow boundaries. Cover at least:

- exact backend/frontend/transitive identities; wrong version; correct metadata with wrong digest; altered or missing artifact;
- unexpected backend, transitive requirement, or target build-system change;
- no index fallback and no fresh isolated build environment during the project build, including missing-input failure;
- exact selected Git revision and runtime lock still enforced;
- build-only packages absent from the final runtime set;
- runtime/cache identity changes with closure changes and rejection of old unbound cache entries;
- the produced wheel, final `pip check`, installed-set verification, and distribution path.

Prefer actual command/process tests where pip, workflow permissions, cache reuse, or fallback behavior is the property under test. Report when the environment cannot exercise physical network isolation separately from a test that proves pip made no index request.

Run the applicable Policy preflight and exact-head CI when the task asks for that qualification. Report candidate SHA, commands/profiles, worker budget, counts, skips, warnings, failures/repairs, and exact CI bindings. Do not treat a mismatched virtual environment, skipped workflow, zero-job run, or stale head as qualification evidence.

## Keep authority and authorization boundaries

- Repair canonical runtime/build semantics in Policy. Do not add a Site-only install path, PEP 517 bypass, or competing backend implementation. Keep Site provenance on reviewed, landed Policy material until its separate re-adoption is authorized.
- Keep Policy and Site histories separate. Do not rebase, merge, or cherry-pick across the authorities.
- Create only useful same-authority PRs, with each member's base, head, responsibility, and exact CI recorded. Resolve current immutable repository-maintenance, review-planner, and shared-gate sources before using them; do not run a mutable planner fallback when the canonical source is pinned.
- If an independent review is requested, plan scope against live exact heads, prior findings, validation, CI, and current review state. Bind the request to the ordered stack and require a durable GitHub result. A request or acknowledgement is not a completed review.
- PR creation, comments, review requests, merge, production dispatch, package writes, and deployment are separate actions. Perform external mutations only when the live task authorizes them. A green CI or clean review does not imply merge authorization.

For source-manifest closure work, use `$immutable-source-closure`. For repository stack review/landing, use `$maintainer-stack-landing` when that workflow is in scope. For downstream trusted-review adoption, use `$trusted-review-site-adoption` rather than duplicating its Site procedure here.
