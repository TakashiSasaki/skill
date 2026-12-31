#!/usr/bin/env python3
"""Offline, deterministic, zero-LLM subtree structural triage & adaptive probe.

Opens a catalog SQLite database strictly read-only (?mode=ro), builds the
folder/file hierarchy in memory, rolls up structural signals bottom-up,
classifies coherent bundle roots, applies optional adaptive probe feedback
(from already-extracted DB records and/or external probe JSONL), assigns
per-file fetch/OCR triage actions, optionally emits a compact zero-PII JSONL
plan for actionable pending items, and outputs strictly aggregate, zero-PII
JSON statistics.

NEVER prints or persists folder names, filenames, paths, Drive IDs, or text.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

os.umask(0o077)

VERSION = "subtree-triage-0.2.0"

# --- File-type sets (generic, non-personal) ---
DOC_FORMATS = {"pdf", "doc", "sheet", "slide", "word", "excel", "ppt"}
IMAGE_FORMATS = {"image"}

ENTRY_FILENAMES_EXACT = {
    "readme", "readme.md", "readme.txt", "readme.rst", "readme.adoc",
    "license", "license.md", "license.txt", "copying",
    "index.html", "index.htm", "index.md",
    "package.json", "pyproject.toml", "setup.py", "setup.cfg",
    "cargo.toml", "cmakelists.txt", "makefile", "pom.xml",
    "build.gradle", "build.gradle.kts", "go.mod", "gemfile",
    "composer.json", "environment.yml", "requirements.txt",
}
IDE_PROJECT_EXACT = {".project", ".classpath"}
IDE_PROJECT_EXTS = {"sln", "csproj", "vcxproj", "fsproj", "vbproj", "project", "classpath"}
IDE_CONFIG_EXTS = {"prefs", "properties", "dtd", "xsd", "settings", "cfg", "ini", "conf"}
LATEX_SOURCE_EXTS = {"tex", "ltx"}
LATEX_COMPANION_EXTS = {
    "bib", "sty", "cls", "bst", "aux", "bbl", "blg", "toc", "out",
    "fls", "fdb_latexmk", "dvi", "nav", "snm", "lof", "lot", "idx",
    "ilg", "ind", "synctex", "gz", "log",
}
CODE_MARKER_EXTS = IDE_PROJECT_EXTS | {
    "py", "java", "c", "cpp", "h", "hpp", "cs", "js", "ts", "go", "rs", "rb", "php",
}
WEB_ARCHIVE_EXTS = {
    "html", "htm", "xhtml", "css", "js", "mjs", "svg", "woff", "woff2", "ttf", "eot", "ico", "map",
}
EBOOK_EXTS = {"azw3", "azw3f", "azw", "mobi", "epub", "kfx", "prc", "opf", "ncx"}
APP_INDEX_CACHE_EXTS = {
    "v1_indexcache", "rawproto", "cix", "iix", "rix", "six", "tix",
    "pyc", "pyo", "o", "obj", "class", "tmp", "cache", "pack", "idx",
    "rev", "bitmap", "sample",
}
BUILD_CACHE_DIR_NAMES = {
    "__pycache__", "node_modules", ".venv", "venv", "site-packages",
    ".gradle", ".m2", ".cache", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", ".tox", "target",
}
CODE_SUBBUILD_DIR_NAMES = {"bin", "obj", "debug", "release", "build", "dist", "out"}

HEX_OBJECT_RE = re.compile(r"^[0-9a-f]{38,40}$")
CAMERA_NAME_RE = re.compile(
    r"^(?:img[_-]?\d|dsc[a-z]?[_-]?\d|pxl_\d|mvimg_\d|screenshot|screen[_ ]shot|20\d{2}[-_]?\d{2}[-_]?\d{2})",
    re.I,
)

# Policy constants
POLICY_SKIP = "SKIP_INTERNAL_APP_STORE"
POLICY_MANIFEST = "MANIFEST_ONLY"
POLICY_SAMPLE = "SAMPLE_ONLY"
POLICY_PROBE_SAMPLE = "PROBE_SAMPLE"
POLICY_ESCALATED_INDIVIDUAL = "ESCALATED_INDIVIDUAL"
POLICY_CONFIRMED_MEDIA_DEFER = "CONFIRMED_MEDIA_DEFER"
POLICY_INDIVIDUAL = "INDIVIDUAL_REVIEW"

# Per-file action constants
ACT_SKIP = "SKIP"
ACT_DEFER_COMPONENT = "DEFER_COMPONENT"
ACT_DEFER_BULK_SAMPLE = "DEFER_BULK_SAMPLE"
ACT_DEFER_UNTIL_PROBE = "DEFER_UNTIL_PROBE"
ACT_CONFIRMED_MEDIA_DEFER = "CONFIRMED_MEDIA_DEFER"
ACT_ALREADY_PROBED = "ALREADY_PROBED"
ACT_KEEP_ENTRY = "KEEP_ENTRY"
ACT_KEEP_SAMPLE = "KEEP_SAMPLE"
ACT_KEEP_PROBE = "KEEP_PROBE"
ACT_INDIVIDUAL = "INDIVIDUAL_REVIEW"
ACT_ESCALATED_INDIVIDUAL = "ESCALATED_INDIVIDUAL"

SKIP_OR_DEFER_ACTIONS = {
    ACT_SKIP,
    ACT_DEFER_COMPONENT,
    ACT_DEFER_BULK_SAMPLE,
    ACT_DEFER_UNTIL_PROBE,
    ACT_CONFIRMED_MEDIA_DEFER,
}
KEEP_ACTIONS = {
    ACT_KEEP_ENTRY,
    ACT_KEEP_SAMPLE,
    ACT_KEEP_PROBE,
    ACT_INDIVIDUAL,
    ACT_ESCALATED_INDIVIDUAL,
}
PLAN_ACTIONS = KEEP_ACTIONS
AUDIT_PRESERVED_ACTIONS = KEEP_ACTIONS | {ACT_ALREADY_PROBED}

VALID_DB_PROBE_STATES = ("ok", "partial", "empty", "structure")


@dataclass(slots=True)
class FileRec:
    file_key: int
    parent_id: str
    title_l: str
    fmt: str
    ext: str
    size: int
    find_unit: str
    queue_state: str
    kinds: tuple[str, ...] = ()
    status: str = ""


@dataclass
class FolderNode:
    folder_id: str
    parent_id: str | None
    title_l: str
    depth: int
    shared: int
    child_folders: list[str] = field(default_factory=list)
    direct_files: list[FileRec] = field(default_factory=list)
    # Direct stats
    d_ext: collections.Counter = field(default_factory=collections.Counter)
    d_fmt: collections.Counter = field(default_factory=collections.Counter)
    d_hex_objs: int = 0
    d_camera_imgs: int = 0
    d_tiny_imgs: int = 0
    d_entry_exact: int = 0
    d_ide_marker: int = 0
    d_ide_cfg: int = 0
    d_latex_src: int = 0
    d_latex_comp: int = 0
    d_ebook: int = 0
    d_app_cache: int = 0
    d_sample_hook: int = 0
    d_pack: int = 0
    d_doc: int = 0
    # Subtree rollup stats
    s_files: int = 0
    s_folders: int = 0
    s_ext: collections.Counter = field(default_factory=collections.Counter)
    s_fmt: collections.Counter = field(default_factory=collections.Counter)
    s_hex_objs: int = 0
    s_ide_marker: int = 0
    s_latex_src: int = 0
    s_app_cache: int = 0
    s_sample_hook: int = 0
    s_pack: int = 0
    s_ebook: int = 0
    # Classification
    bundle_kind: str = ""
    policy: str = POLICY_INDIVIDUAL


def _is_entry_file(fr: FileRec) -> bool:
    if fr.title_l in ENTRY_FILENAMES_EXACT:
        return True
    if fr.title_l.startswith(("readme.", "license.")):
        return True
    if fr.title_l in IDE_PROJECT_EXACT or fr.ext in IDE_PROJECT_EXTS:
        return True
    if fr.ext in LATEX_SOURCE_EXTS:
        return True
    return False


def _connect_readonly(db_path: Path) -> sqlite3.Connection:
    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.execute("PRAGMA trusted_schema=OFF")
    return conn


def _existing_tables(conn: sqlite3.Connection) -> set[str]:
    return {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }


def load_catalog_readonly(
    db_path: Path,
    include_audit: bool = True,
) -> tuple[dict[str, FolderNode], list[FileRec]]:
    conn = _connect_readonly(db_path)
    try:
        tables = _existing_tables(conn)
        folders: dict[str, FolderNode] = {}
        for fid, pid, title, depth, shared in conn.execute(
            "SELECT folder_id, parent_id, title, depth, shared FROM folders"
        ):
            folders[fid] = FolderNode(
                folder_id=fid,
                parent_id=pid,
                title_l=(title or "").strip().lower(),
                depth=int(depth or 0),
                shared=int(shared or 0),
            )
        for fid, node in folders.items():
            if node.parent_id and node.parent_id in folders:
                folders[node.parent_id].child_folders.append(fid)

        kinds_by_key: dict[int, list[str]] = collections.defaultdict(list)
        status_by_key: dict[int, str] = {}
        if include_audit:
            if "active_kinds" in tables:
                for fk, kind in conn.execute("SELECT file_key, kind FROM active_kinds"):
                    kinds_by_key[int(fk)].append(kind)
            if "current" in tables:
                for fk, status in conn.execute("SELECT file_key, status FROM current"):
                    status_by_key[int(fk)] = status or ""

        files: list[FileRec] = []
        if "content_queue" in tables:
            file_rows = conn.execute(
                """SELECT f.file_key, f.parent_id, f.title, f.format_code, f.extension,
                          f.size_bytes, f.find_unit, q.state
                   FROM files f
                   LEFT JOIN content_queue q USING(file_key)"""
            )
        else:
            file_rows = conn.execute(
                """SELECT f.file_key, f.parent_id, f.title, f.format_code, f.extension,
                          f.size_bytes, f.find_unit, NULL
                   FROM files f"""
            )

        for fk, pid, title, fmt, ext, size, find_unit, qstate in file_rows:
            fk_i = int(fk)
            title_l = (title or "").strip().lower()
            fmt_l = (fmt or "").strip().lower()
            ext_l = (ext or "").strip().lower().lstrip(".")
            fr = FileRec(
                file_key=fk_i,
                parent_id=pid or "",
                title_l=title_l,
                fmt=fmt_l,
                ext=ext_l,
                size=int(size or 0),
                find_unit=find_unit or "",
                queue_state=qstate or "",
                kinds=tuple(kinds_by_key.get(fk_i, ())),
                status=status_by_key.get(fk_i, ""),
            )
            files.append(fr)
            node = folders.get(fr.parent_id)
            if node is None:
                continue
            node.direct_files.append(fr)
            node.d_ext[ext_l] += 1
            node.d_fmt[fmt_l] += 1
            if fmt_l in DOC_FORMATS:
                node.d_doc += 1
            if ext_l == "" and HEX_OBJECT_RE.match(title_l):
                node.d_hex_objs += 1
            if fmt_l in IMAGE_FORMATS:
                if CAMERA_NAME_RE.match(title_l):
                    node.d_camera_imgs += 1
                if 0 < fr.size < 20480:
                    node.d_tiny_imgs += 1
            if _is_entry_file(fr):
                node.d_entry_exact += 1
            if (
                title_l in IDE_PROJECT_EXACT
                or ext_l in IDE_PROJECT_EXTS
                or title_l in {
                    "package.json", "pyproject.toml", "cargo.toml", "cmakelists.txt",
                    "pom.xml", "build.gradle", "makefile", "setup.py",
                }
            ):
                node.d_ide_marker += 1
            if ext_l in IDE_CONFIG_EXTS:
                node.d_ide_cfg += 1
            if ext_l in LATEX_SOURCE_EXTS:
                node.d_latex_src += 1
            if ext_l in LATEX_COMPANION_EXTS:
                node.d_latex_comp += 1
            if ext_l in EBOOK_EXTS:
                node.d_ebook += 1
            if ext_l in APP_INDEX_CACHE_EXTS:
                node.d_app_cache += 1
            if ext_l == "sample":
                node.d_sample_hook += 1
            if ext_l == "pack":
                node.d_pack += 1
    finally:
        conn.close()
    return folders, files


def load_probes_from_db(db_path: Path, *, probe_doc_chars: int = 80) -> dict[int, bool]:
    """Load zero-cost probe outcomes from existing content_sources/content_records.

    Gracefully returns an empty dict if content_sources or content_records tables
    do not exist in minimal databases.
    """
    conn = _connect_readonly(db_path)
    try:
        tables = _existing_tables(conn)
        if "content_sources" not in tables or "content_records" not in tables:
            return {}
        cols = {
            row[1]
            for row in conn.execute("PRAGMA table_info(content_records)")
        }
        if "chars" not in cols:
            return {}
        probes: dict[int, bool] = {}
        if "extraction_state" in cols:
            placeholders = ",".join("?" for _ in VALID_DB_PROBE_STATES)
            rows = conn.execute(
                f"""SELECT cs.file_key, cr.chars
                    FROM content_sources cs
                    JOIN content_records cr USING(file_key, record_id)
                    WHERE cr.extraction_state IN ({placeholders})""",
                VALID_DB_PROBE_STATES,
            )
        else:
            rows = conn.execute(
                """SELECT cs.file_key, cr.chars
                   FROM content_sources cs
                   JOIN content_records cr USING(file_key, record_id)"""
            )
        for fk, chars in rows:
            if chars is None:
                continue
            probes[int(fk)] = int(chars) >= probe_doc_chars
        return probes
    finally:
        conn.close()


def load_probe_results_jsonl(path: Path, *, probe_doc_chars: int = 80) -> dict[int, bool]:
    """Load external probe outcomes from a JSONL file.

    Each non-empty line must be a JSON object with `file_key` (int) and either
    `doc_like` (bool) or `chars` (int).
    """
    probes: dict[int, bool] = {}
    with path.open("r", encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, 1):
            line = raw.strip()
            if not line:
                continue
            obj = json.loads(line)
            if not isinstance(obj, dict) or "file_key" not in obj:
                raise ValueError(f"Invalid probe result at line {line_no}: missing file_key")
            fk = int(obj["file_key"])
            if "doc_like" in obj and obj["doc_like"] is not None:
                probes[fk] = bool(obj["doc_like"])
            elif "chars" in obj and obj["chars"] is not None:
                probes[fk] = int(obj["chars"]) >= probe_doc_chars
            else:
                raise ValueError(
                    f"Invalid probe result at line {line_no}: requires doc_like or chars"
                )
    return probes


def compute_rollups(folders: dict[str, FolderNode]) -> list[str]:
    """Iterative post-order traversal (safe for arbitrary tree depth)."""
    roots = [fid for fid, n in folders.items() if not n.parent_id or n.parent_id not in folders]
    postorder: list[str] = []
    stack: list[tuple[str, bool]] = [(r, False) for r in roots]
    visited: set[str] = set()
    while stack:
        fid, expanded = stack.pop()
        if expanded:
            postorder.append(fid)
            continue
        if fid in visited:
            continue
        visited.add(fid)
        stack.append((fid, True))
        for cid in folders[fid].child_folders:
            if cid not in visited:
                stack.append((cid, False))

    for fid in postorder:
        n = folders[fid]
        n.s_files = len(n.direct_files)
        n.s_folders = 1
        n.s_ext = collections.Counter(n.d_ext)
        n.s_fmt = collections.Counter(n.d_fmt)
        n.s_hex_objs = n.d_hex_objs
        n.s_ide_marker = n.d_ide_marker
        n.s_latex_src = n.d_latex_src
        n.s_app_cache = n.d_app_cache
        n.s_sample_hook = n.d_sample_hook
        n.s_pack = n.d_pack
        n.s_ebook = n.d_ebook
        for cid in n.child_folders:
            c = folders[cid]
            n.s_files += c.s_files
            n.s_folders += c.s_folders
            n.s_ext.update(c.s_ext)
            n.s_fmt.update(c.s_fmt)
            n.s_hex_objs += c.s_hex_objs
            n.s_ide_marker += c.s_ide_marker
            n.s_latex_src += c.s_latex_src
            n.s_app_cache += c.s_app_cache
            n.s_sample_hook += c.s_sample_hook
            n.s_pack += c.s_pack
            n.s_ebook += c.s_ebook
    return roots


def _child_names(n: FolderNode, folders: dict[str, FolderNode]) -> set[str]:
    return {folders[cid].title_l for cid in n.child_folders}


def classify_folders(
    folders: dict[str, FolderNode],
    roots: list[str],
    *,
    mode: str = "safe",
    bulk_html_min: int = 50,
    bulk_html_ratio: float = 0.80,
    bulk_media_min: int = 20,
    bulk_media_ratio: float = 0.75,
) -> dict[str, tuple[str, str]]:
    """Assign (bundle_kind, policy) top-down, collapsing subtrees under bundle roots."""
    if mode not in ("safe", "aggressive"):
        raise ValueError(f"Unsupported mode: {mode}")

    assigned: dict[str, tuple[str, str, str]] = {}
    bundle_roots: dict[str, tuple[str, str]] = {}

    def walk(fid: str, inherited: tuple[str, str, str] | None, in_code_proj: bool) -> None:
        n = folders[fid]
        d_n = len(n.direct_files)
        cnames = _child_names(n, folders)

        # 1. SKIP_INTERNAL_APP_STORE (can override inherited MANIFEST_ONLY/SAMPLE_ONLY too)
        own_skip: tuple[str, str] | None = None
        if n.title_l == ".git" or (
            {"objects", "refs"}.issubset(cnames)
            and (n.s_pack > 0 or n.s_sample_hook >= 3 or n.s_hex_objs >= 5)
        ):
            own_skip = ("git_internals", POLICY_SKIP)
        elif n.title_l in BUILD_CACHE_DIR_NAMES and n.s_files >= 1:
            own_skip = ("app_index_or_cache", POLICY_SKIP)
        elif in_code_proj and n.title_l in CODE_SUBBUILD_DIR_NAMES and n.s_files >= 1:
            own_skip = ("app_index_or_cache", POLICY_SKIP)
        elif d_n >= 10 and (n.d_app_cache / d_n) >= 0.60:
            own_skip = ("app_index_or_cache", POLICY_SKIP)
        elif d_n >= 20 and (n.d_hex_objs / d_n) >= 0.50:
            own_skip = ("git_internals", POLICY_SKIP)
        elif n.title_l in {"hooks"} and n.d_sample_hook >= 3:
            own_skip = ("git_internals", POLICY_SKIP)
        elif n.title_l == "pack" and n.d_pack >= 1:
            own_skip = ("git_internals", POLICY_SKIP)
        elif (
            n.s_files >= 15
            and (n.s_app_cache / n.s_files) >= 0.65
            and n.s_ext.get("v1_indexcache", 0)
            + n.s_ext.get("rawproto", 0)
            + sum(n.s_ext.get(x, 0) for x in ("cix", "iix", "rix", "six", "tix"))
            >= 10
        ):
            own_skip = ("app_index_or_cache", POLICY_SKIP)

        if own_skip is not None:
            bkind, pol = own_skip
            if inherited is None or inherited[2] != POLICY_SKIP:
                bundle_roots[fid] = (bkind, pol)
                cur = (fid, bkind, pol)
            else:
                cur = inherited
            assigned[fid] = cur
            for cid in n.child_folders:
                walk(cid, cur, in_code_proj)
            return

        # If already inside a SKIP subtree, stay SKIP
        if inherited is not None and inherited[2] == POLICY_SKIP:
            assigned[fid] = inherited
            for cid in n.child_folders:
                walk(cid, inherited, in_code_proj)
            return

        # 2. Subtree-level MANIFEST_ONLY detectors (only if not already inside a manifest bundle)
        own_manifest: tuple[str, str] | None = None
        if n.d_ide_marker >= 1 and n.s_files >= 3:
            own_manifest = ("ide_or_code_project", POLICY_MANIFEST)
        elif d_n >= 5 and (n.d_ide_cfg / d_n) >= 0.60 and n.d_doc == 0:
            own_manifest = ("ide_or_code_project", POLICY_MANIFEST)
        elif n.d_latex_src >= 1 and (n.d_latex_comp >= 1 or n.d_fmt.get("pdf", 0) >= 1 or d_n >= 3):
            own_manifest = ("latex_project", POLICY_MANIFEST)
        elif d_n >= 5 and (n.d_ebook / d_n) >= 0.60:
            own_manifest = ("ebook_or_app_bundle", POLICY_MANIFEST)

        if own_manifest is not None and (inherited is None or inherited[2] != POLICY_MANIFEST):
            bkind, pol = own_manifest
            bundle_roots[fid] = (bkind, pol)
            cur = (fid, bkind, pol)
            assigned[fid] = cur
            next_code = in_code_proj or (bkind == "ide_or_code_project")
            for cid in n.child_folders:
                walk(cid, cur, next_code)
            return

        # 3. Direct-folder SAMPLE_ONLY / PROBE_SAMPLE detectors (bulk homogeneous archives/media)
        own_bulk: tuple[str, str] | None = None
        web_cnt = sum(n.d_ext.get(x, 0) for x in WEB_ARCHIVE_EXTS)
        img_cnt = n.d_fmt.get("image", 0)
        if n.title_l.endswith("_files") and d_n >= 5:
            own_bulk = ("bulk_web_or_html_archive", POLICY_SAMPLE)
        elif d_n >= bulk_html_min and (web_cnt / d_n) >= bulk_html_ratio:
            own_bulk = ("bulk_web_or_html_archive", POLICY_SAMPLE)
        elif img_cnt >= bulk_media_min and (img_cnt / d_n) >= bulk_media_ratio:
            media_pol = POLICY_PROBE_SAMPLE if mode == "safe" else POLICY_SAMPLE
            own_bulk = ("bulk_media_or_photo_dump", media_pol)

        if own_bulk is not None:
            bkind, pol = own_bulk
            bundle_roots[fid] = (bkind, pol)
            cur = (fid, bkind, pol)
            assigned[fid] = cur
            for cid in n.child_folders:
                walk(cid, inherited, in_code_proj)
            return

        cur = inherited if inherited is not None else (fid, "", POLICY_INDIVIDUAL)
        assigned[fid] = cur
        next_code = in_code_proj or (cur[1] == "ide_or_code_project")
        for cid in n.child_folders:
            walk(cid, inherited, next_code)

    for r in roots:
        walk(r, None, False)

    for fid, (_, bkind, pol) in assigned.items():
        folders[fid].bundle_kind = bkind
        folders[fid].policy = pol
    return bundle_roots


def _det_sample_keys(items: list[FileRec], k: int) -> set[int]:
    """Pick K deterministic stratified samples using SHA-256 of integer file_key."""
    if k <= 0 or not items:
        return set()
    if len(items) <= k:
        return {x.file_key for x in items}
    ranked = sorted(
        items,
        key=lambda x: hashlib.sha256(f"{VERSION}:{x.file_key}".encode("ascii")).hexdigest(),
    )
    return {x.file_key for x in ranked[:k]}


def assign_file_actions(
    folders: dict[str, FolderNode],
    *,
    protect_docs: bool = True,
    html_sample_k: int = 5,
    media_sample_k: int = 3,
    probe_min_count: int = 5,
    probes: dict[int, bool] | None = None,
) -> dict[int, tuple[str, str, str]]:
    """Return file_key -> (action, bundle_kind, resolved_policy).

    For `POLICY_PROBE_SAMPLE` folders (`bulk_media_or_photo_dump` in `safe` mode),
    evaluates `probes` (`file_key -> doc_like: bool`) and resolves each folder's
    policy to `ESCALATED_INDIVIDUAL`, `CONFIRMED_MEDIA_DEFER`, or `PROBE_SAMPLE`.
    """
    probe_map = probes or {}
    out: dict[int, tuple[str, str, str]] = {}

    for n in folders.values():
        bkind = n.bundle_kind
        pol = n.policy

        if pol == POLICY_INDIVIDUAL:
            for fr in n.direct_files:
                out[fr.file_key] = (ACT_INDIVIDUAL, bkind, pol)
            continue

        if pol == POLICY_SKIP:
            for fr in n.direct_files:
                out[fr.file_key] = (ACT_SKIP, bkind, pol)
            continue

        if pol == POLICY_MANIFEST:
            for fr in n.direct_files:
                if _is_entry_file(fr) or (protect_docs and fr.fmt in DOC_FORMATS):
                    out[fr.file_key] = (ACT_KEEP_ENTRY, bkind, pol)
                else:
                    out[fr.file_key] = (ACT_DEFER_COMPONENT, bkind, pol)
            continue

        if pol == POLICY_SAMPLE:
            k = html_sample_k if bkind == "bulk_web_or_html_archive" else media_sample_k
            sample_pool: list[FileRec] = []
            for fr in n.direct_files:
                if _is_entry_file(fr) or (protect_docs and fr.fmt in DOC_FORMATS):
                    out[fr.file_key] = (ACT_KEEP_ENTRY, bkind, pol)
                else:
                    sample_pool.append(fr)
            kept = _det_sample_keys(sample_pool, k)
            for fr in sample_pool:
                act = ACT_KEEP_SAMPLE if fr.file_key in kept else ACT_DEFER_BULK_SAMPLE
                out[fr.file_key] = (act, bkind, pol)
            continue

        if pol == POLICY_PROBE_SAMPLE:
            entries: list[FileRec] = []
            pool: list[FileRec] = []
            for fr in n.direct_files:
                if _is_entry_file(fr) or (protect_docs and fr.fmt in DOC_FORMATS):
                    entries.append(fr)
                else:
                    pool.append(fr)

            probed_imgs = [
                fr for fr in pool
                if fr.fmt in IMAGE_FORMATS and fr.file_key in probe_map
            ]
            probed_keys = {fr.file_key for fr in probed_imgs}
            doc_like_hits = sum(1 for fr in probed_imgs if probe_map[fr.file_key])
            probed_count = len(probed_imgs)

            if doc_like_hits >= 1:
                resolved_pol = POLICY_ESCALATED_INDIVIDUAL
                n.policy = resolved_pol
                for fr in entries:
                    out[fr.file_key] = (ACT_KEEP_ENTRY, bkind, resolved_pol)
                for fr in pool:
                    out[fr.file_key] = (ACT_ESCALATED_INDIVIDUAL, bkind, resolved_pol)
            elif probed_count >= probe_min_count:
                resolved_pol = POLICY_CONFIRMED_MEDIA_DEFER
                n.policy = resolved_pol
                for fr in entries:
                    out[fr.file_key] = (ACT_KEEP_ENTRY, bkind, resolved_pol)
                for fr in pool:
                    act = ACT_ALREADY_PROBED if fr.file_key in probed_keys else ACT_CONFIRMED_MEDIA_DEFER
                    out[fr.file_key] = (act, bkind, resolved_pol)
            else:
                resolved_pol = POLICY_PROBE_SAMPLE
                n.policy = resolved_pol
                for fr in entries:
                    out[fr.file_key] = (ACT_KEEP_ENTRY, bkind, resolved_pol)
                need_k = max(0, probe_min_count - probed_count)
                unprobed_imgs = [
                    fr for fr in pool
                    if fr.fmt in IMAGE_FORMATS and fr.file_key not in probed_keys
                ]
                # Prefer pending unprobed images so --emit-plan queues full probe quota
                unprobed_pending = [fr for fr in unprobed_imgs if fr.queue_state == "pending"]
                unprobed_other = [fr for fr in unprobed_imgs if fr.queue_state != "pending"]
                kept_probe = _det_sample_keys(unprobed_pending, need_k)
                if len(kept_probe) < need_k and unprobed_other:
                    kept_probe |= _det_sample_keys(unprobed_other, need_k - len(kept_probe))
                for fr in pool:
                    if fr.file_key in probed_keys:
                        act = ACT_ALREADY_PROBED
                    elif fr.file_key in kept_probe:
                        act = ACT_KEEP_PROBE
                    else:
                        act = ACT_DEFER_UNTIL_PROBE
                    out[fr.file_key] = (act, bkind, resolved_pol)
            continue

        for fr in n.direct_files:
            out[fr.file_key] = (ACT_INDIVIDUAL, bkind, pol)
    return out


def write_plan_jsonl(
    plan_path: Path,
    files: list[FileRec],
    actions: dict[int, tuple[str, str, str]],
) -> int:
    """Emit compact zero-PII JSONL plan for actionable pending items (mode 0600)."""
    plan_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    count = 0
    ordered = sorted(files, key=lambda fr: fr.file_key)
    with plan_path.open("w", encoding="utf-8") as fh:
        for fr in ordered:
            if fr.queue_state != "pending":
                continue
            act, bkind, pol = actions.get(fr.file_key, (ACT_INDIVIDUAL, "", POLICY_INDIVIDUAL))
            if act not in PLAN_ACTIONS:
                continue
            rec = {
                "file_key": fr.file_key,
                "action": act,
                "bundle_kind": bkind,
                "policy": pol,
                "format_code": fr.fmt,
                "queue_state": fr.queue_state,
            }
            fh.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
            count += 1
    os.chmod(plan_path, 0o600)
    return count


def _high_value_group(kinds: tuple[str, ...]) -> list[str]:
    groups = set()
    for k in kinds:
        if k.startswith("transaction"):
            groups.add("transaction*")
        elif k.startswith("pub"):
            groups.add("pub*")
        elif k.startswith("report"):
            groups.add("report*")
        elif k.startswith("procedure"):
            groups.add("procedure*")
        elif k.startswith(("contract", "legal", "tax", "cert")):
            groups.add("contract_legal_tax_cert*")
    return sorted(groups)


def evaluate(
    db_path: Path,
    *,
    mode: str = "safe",
    protect_docs: bool = True,
    bulk_html_min: int = 50,
    bulk_media_min: int = 20,
    html_sample_k: int = 5,
    media_sample_k: int = 3,
    probe_from_db: bool = False,
    probe_results_path: Path | None = None,
    probe_doc_chars: int = 80,
    probe_min_count: int = 5,
    emit_plan_path: Path | None = None,
) -> dict:
    t0 = time.monotonic()
    folders, files = load_catalog_readonly(db_path, include_audit=True)
    roots = compute_rollups(folders)
    bundle_roots = classify_folders(
        folders,
        roots,
        mode=mode,
        bulk_html_min=bulk_html_min,
        bulk_media_min=bulk_media_min,
    )

    probes: dict[int, bool] = {}
    db_probes_loaded = 0
    external_probes_loaded = 0
    if probe_from_db:
        db_probes = load_probes_from_db(db_path, probe_doc_chars=probe_doc_chars)
        db_probes_loaded = len(db_probes)
        probes.update(db_probes)
    if probe_results_path is not None:
        ext_probes = load_probe_results_jsonl(probe_results_path, probe_doc_chars=probe_doc_chars)
        external_probes_loaded = len(ext_probes)
        probes.update(ext_probes)

    actions = assign_file_actions(
        folders,
        protect_docs=protect_docs,
        html_sample_k=html_sample_k,
        media_sample_k=media_sample_k,
        probe_min_count=probe_min_count,
        probes=probes,
    )

    plan_items_emitted: int | None = None
    if emit_plan_path is not None:
        plan_items_emitted = write_plan_jsonl(emit_plan_path, files, actions)

    elapsed_sec = round(time.monotonic() - t0, 3)

    # Bundle root summary
    br_counts = collections.Counter(bkind for bkind, _ in bundle_roots.values())
    folder_policy_counts = collections.Counter(n.policy for n in folders.values())
    file_bundle_counts = collections.Counter()
    file_policy_counts = collections.Counter()
    file_action_counts = collections.Counter()

    # Queue state breakdowns
    by_qstate_action: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    pending_by_fmt: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    pending_by_bundle: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    deferred_by_fmt: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    deferred_by_bundle: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)

    # High-value audit on already-classified files
    hv_total = collections.Counter()
    hv_kept = collections.Counter()
    hv_deferred = collections.Counter()
    hv_deferred_detail: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)

    for fr in files:
        act, bkind, pol = actions.get(fr.file_key, (ACT_INDIVIDUAL, "", POLICY_INDIVIDUAL))
        b_label = bkind or "none"
        file_bundle_counts[b_label] += 1
        file_policy_counts[pol] += 1
        file_action_counts[act] += 1
        q = fr.queue_state or "none"
        by_qstate_action[q][act] += 1
        if q == "pending":
            pending_by_fmt[fr.fmt][act] += 1
            pending_by_bundle[b_label][act] += 1
        elif q == "deferred":
            deferred_by_fmt[fr.fmt][act] += 1
            deferred_by_bundle[b_label][act] += 1

        if fr.kinds:
            for grp in _high_value_group(fr.kinds):
                hv_total[grp] += 1
                if act in AUDIT_PRESERVED_ACTIONS:
                    hv_kept[grp] += 1
                else:
                    hv_deferred[grp] += 1
                    hv_deferred_detail[grp][f"{b_label}|{fr.fmt}|{act}"] += 1

    # Pending summary
    p_tot = sum(by_qstate_action["pending"].values())
    p_keep = sum(by_qstate_action["pending"][a] for a in KEEP_ACTIONS)
    p_skip_def = sum(by_qstate_action["pending"][a] for a in SKIP_OR_DEFER_ACTIONS)
    p_img_skip_def = sum(pending_by_fmt["image"][a] for a in SKIP_OR_DEFER_ACTIONS)
    ocr_hours_saved = round((p_img_skip_def * 2.6) / 3600.0, 2)

    # Deferred summary
    d_tot = sum(by_qstate_action["deferred"].values())
    d_skip_def = sum(by_qstate_action["deferred"][a] for a in SKIP_OR_DEFER_ACTIONS)

    hv_audit = {}
    for grp in sorted(hv_total):
        tot = hv_total[grp]
        kept = hv_kept[grp]
        dfd = hv_deferred[grp]
        hv_audit[grp] = {
            "total": tot,
            "kept": kept,
            "deferred_or_skipped": dfd,
            "recall_pct": round(100.0 * kept / max(1, tot), 2),
            "top_deferred_buckets": dict(hv_deferred_detail[grp].most_common(8)),
        }

    report: dict = {
        "version": VERSION,
        "params": {
            "mode": mode,
            "protect_docs": protect_docs,
            "bulk_html_min": bulk_html_min,
            "bulk_media_min": bulk_media_min,
            "html_sample_k": html_sample_k,
            "media_sample_k": media_sample_k,
            "probe_from_db": probe_from_db,
            "probe_results_supplied": probe_results_path is not None,
            "probe_doc_chars": probe_doc_chars,
            "probe_min_count": probe_min_count,
        },
        "elapsed_sec": elapsed_sec,
        "totals": {
            "folders": len(folders),
            "files": len(files),
            "bundle_roots": len(bundle_roots),
        },
        "bundle_roots_by_kind": dict(br_counts.most_common()),
        "folders_by_policy": dict(folder_policy_counts),
        "files_by_bundle": dict(file_bundle_counts.most_common()),
        "files_by_policy": dict(file_policy_counts),
        "files_by_action": dict(file_action_counts),
        "pending_impact": {
            "total": p_tot,
            "keep_total": p_keep,
            "skip_or_defer_total": p_skip_def,
            "reduction_pct": round(100.0 * p_skip_def / max(1, p_tot), 2),
            "by_action": dict(by_qstate_action["pending"]),
            "by_format": {k: dict(v) for k, v in sorted(pending_by_fmt.items())},
            "by_bundle": {k: dict(v) for k, v in sorted(pending_by_bundle.items())},
            "pending_images_deferred": p_img_skip_def,
            "est_ocr_hours_saved_at_2_6s": ocr_hours_saved,
        },
        "deferred_impact": {
            "total": d_tot,
            "skip_or_defer_total": d_skip_def,
            "reduction_pct": round(100.0 * d_skip_def / max(1, d_tot), 2),
            "by_action": dict(by_qstate_action["deferred"]),
            "by_format_top": {
                k: dict(v)
                for k, v in sorted(deferred_by_fmt.items(), key=lambda kv: -sum(kv[1].values()))[:10]
            },
            "by_bundle": {k: dict(v) for k, v in sorted(deferred_by_bundle.items())},
        },
        "high_value_audit": hv_audit,
    }

    if mode == "safe" or probe_from_db or probe_results_path is not None:
        report["probe_summary"] = {
            "probe_doc_chars": probe_doc_chars,
            "probe_min_count": probe_min_count,
            "db_probes_loaded": db_probes_loaded,
            "external_probes_loaded": external_probes_loaded,
            "merged_probes_total": len(probes),
            "folders_by_policy": {
                POLICY_ESCALATED_INDIVIDUAL: folder_policy_counts.get(POLICY_ESCALATED_INDIVIDUAL, 0),
                POLICY_CONFIRMED_MEDIA_DEFER: folder_policy_counts.get(POLICY_CONFIRMED_MEDIA_DEFER, 0),
                POLICY_PROBE_SAMPLE: folder_policy_counts.get(POLICY_PROBE_SAMPLE, 0),
            },
            "pending_by_action": {
                ACT_KEEP_PROBE: by_qstate_action["pending"].get(ACT_KEEP_PROBE, 0),
                ACT_DEFER_UNTIL_PROBE: by_qstate_action["pending"].get(ACT_DEFER_UNTIL_PROBE, 0),
                ACT_ESCALATED_INDIVIDUAL: by_qstate_action["pending"].get(ACT_ESCALATED_INDIVIDUAL, 0),
                ACT_CONFIRMED_MEDIA_DEFER: by_qstate_action["pending"].get(ACT_CONFIRMED_MEDIA_DEFER, 0),
                ACT_ALREADY_PROBED: by_qstate_action["pending"].get(ACT_ALREADY_PROBED, 0),
            },
        }

    if plan_items_emitted is not None:
        report["plan_items_emitted"] = plan_items_emitted

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Offline deterministic subtree structural triage & adaptive media probe"
    )
    parser.add_argument("--db", required=True, type=Path, help="Read-only catalog SQLite path")
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON summary output path (0600)")
    parser.add_argument(
        "--require-mount",
        type=Path,
        default=None,
        help="Optional mountpoint path verified via `mountpoint -q` (fail closed if unmounted)",
    )
    parser.add_argument(
        "--mode",
        choices=("safe", "aggressive"),
        default="safe",
        help="Triage mode: safe uses adaptive PROBE_SAMPLE on bulk media; aggressive uses direct SAMPLE_ONLY",
    )
    parser.add_argument("--no-protect-docs", action="store_true")
    parser.add_argument("--bulk-html-min", type=int, default=50)
    parser.add_argument("--bulk-media-min", type=int, default=20)
    parser.add_argument("--html-sample-k", type=int, default=5)
    parser.add_argument("--media-sample-k", type=int, default=3)
    parser.add_argument(
        "--probe-from-db",
        action="store_true",
        help="Use existing content_sources/content_records as zero-cost media probes",
    )
    parser.add_argument(
        "--probe-results",
        type=Path,
        default=None,
        help="Optional JSONL of external probe outcomes ({file_key, chars} or {file_key, doc_like})",
    )
    parser.add_argument(
        "--probe-doc-chars",
        type=int,
        default=80,
        help="Character threshold classifying a probed image as doc-like (default: 80)",
    )
    parser.add_argument(
        "--probe-min-count",
        type=int,
        default=5,
        help="Minimum probed images per bulk media folder before confirming media defer (default: 5)",
    )
    parser.add_argument(
        "--emit-plan",
        type=Path,
        default=None,
        help="Optional compact zero-PII JSONL plan output path (0600) for actionable pending items",
    )
    args = parser.parse_args(argv)

    if args.require_mount is not None:
        res = subprocess.run(["mountpoint", "-q", str(args.require_mount)], check=False)
        if res.returncode != 0:
            raise RuntimeError("Required mount point is not mounted; failing closed")

    report = evaluate(
        args.db,
        mode=args.mode,
        protect_docs=not args.no_protect_docs,
        bulk_html_min=args.bulk_html_min,
        bulk_media_min=args.bulk_media_min,
        html_sample_k=args.html_sample_k,
        media_sample_k=args.media_sample_k,
        probe_from_db=args.probe_from_db,
        probe_results_path=args.probe_results,
        probe_doc_chars=args.probe_doc_chars,
        probe_min_count=args.probe_min_count,
        emit_plan_path=args.emit_plan,
    )
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        args.out.write_text(rendered, encoding="utf-8")
        os.chmod(args.out, 0o600)
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
