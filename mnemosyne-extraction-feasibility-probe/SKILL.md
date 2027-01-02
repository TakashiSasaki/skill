---
name: mnemosyne-extraction-feasibility-probe
description: >-
  Probe LLM extraction compatibility (request body, response_format, parsing) and
  derived-fact/triple write behavior of upstream Mnemosyne in a throwaway SQLite DB
  with synthetic text and at most 2 live sync API calls. Use before designing
  backfill/batch extraction or when switching MNEMOSYNE_LLM_MODEL.
---

# Mnemosyne extraction feasibility probe

Complements `safe-mnemosyne-sqlite-and-api-e2e` (isolation/guardrails).

## Steps
1. Inspect only: `<venv>/bin/python -c "import importlib.metadata as m; print(m.version('mnemosyne-memory'))"`,
   bridge `git status -sb`/HEAD, non-secret env (grep out KEY|TOKEN|SECRET|PASS|AUTH).
2. Read upstream source (do not edit): core/extraction.py (prompt, _parse_facts,
   _parse_kg_triples, validate_kg_triples, cache), core/local_llm.py
   (_call_remote_llm_with_model payload), core/beam.py (_extract_and_store_facts,
   _store_kg_triples), core/triples.py, core/annotations.py.
3. Write a scratch script OUTSIDE the repo (artifact scratch/). Load the env file into
   a Python dict only; never print keys/env. Print only HTTP status + sanitized
   error.type/code/param (+ message truncated).
4. Live calls (<=2, synthetic EN/JA text): (1) exact upstream payload, (2) candidate payload
   (max_completion_tokens, response_format json_schema strict). Plus read-only
   GET /models/<id>; this does NOT prove Batch support.
5. Offline write test: set MNEMOSYNE_LLM_ENABLED / HOST_LLM_ENABLED / EMBEDDINGS_VIA_API=false
   BEFORE importing, BeamMemory(db_path=tmp, ...), remember(..., extract=False), apply a mock
   response twice via the real parsers + _store_* helpers; compare the original row
   before/after and per-table counts.
6. Never submit a live Batch job unless explicitly authorized; plan it.

## Known caveats
- BeamMemory has no close(); do not call it (rely on TemporaryDirectory cleanup).
- Do not claim Batch availability from /models alone.
- Report actual tests separately from proposed tests.
