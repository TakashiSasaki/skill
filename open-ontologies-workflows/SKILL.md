---
name: open-ontologies-workflows
description: High-leverage workflows and safety guardrails for the Open Ontologies MCP plugin. Use whenever the user mentions Open Ontologies, RDF, OWL, SKOS, Turtle, SHACL, SPARQL, ontology engineering, controlled vocabularies, glossaries, term-definition registries, taxonomy/schema consistency checking, formal logic verification, knowledge-graph RAG grounding, ontology alignment, or validating structured data/LLM extractions against a domain model.
---
# Open Ontologies Workflows

Practical workflows for using Open Ontologies as an AI-native formal verification, schema governance, controlled-vocabulary registry, and knowledge-graph grounding engine while protecting the shared triple store.

## When to Use

- Storing, versioning, and querying lightweight controlled vocabularies, glossaries, or term-definition lists (SKOS or minimal RDFS) as a machine-readable Single Source of Truth
- Validating or debugging RDF/OWL/Turtle ontologies, taxonomies, or domain models (catching structural defects, unsatisfiable classes, or hidden rule-engine blind spots)
- Checking LLM-generated RDF/structured outputs for hallucinated vocabulary and SHACL conformance
- Planning, diffing, and safely evolving a shared or production ontology with blast-radius and conservativity checks
- Extracting lossless sub-ontologies (locality modules) or auditing GraphRAG retrieval slices
- Inducing an initial OWL ontology and SHACL shapes from tabular/structured data (CSV, JSON, YAML, XLSX, Parquet)
- Aligning two vocabularies/ontologies or querying bitemporal knowledge graphs

## Core Guardrails

1. **Protect the shared store by default**: The Open Ontologies server may hold a large persistent shared graph. For ad-hoc analysis, drafts, or experiments, never call `onto_clear`, `onto_load`, `onto_apply`, or `onto_ingest(dry_run=false)` without explicit user approval. Instead, pass inline data via isolated request-local parameters (`ontology_turtle`, `inline_content`, `inline_data` with `dry_run: true`, or `old_content`/`new_content`).
2. **Check host capabilities before invoking optional binaries**: Run `onto_status` once when unsure what optional backends are installed. Built-in Rust reasoning (`rdfs`, `owl-rl`, `owl-rl-ext`, `owl-dl`), EL classification, SHACL core validation, alignment, induction, and SPARQL work natively. Avoid calling external-binary tools (`onto_fol_prove`, `onto_fol_model`, `onto_plan_classical`, `onto_crosswalk`, `onto_validate_clinical`, or `onto_shacl` with `verified: true`) if `onto_status` reports those optional modes as `missing`.
3. **Never confuse shape checks or coverage with logical truth**: Check `onto_defects` and `onto_dlp_boundary` before trusting a clean reasoning result, and prefer entailment preservation (`onto_module_extract` or `graph_projection_entailment_check`) over raw coverage ratios.

## Recommended Workflows

### 1. Lightweight Controlled Vocabulary & Glossary Registry (SKOS / RDFS)

Use when maintaining a shared list of terms, definitions, synonyms, or tag taxonomies without needing heavy OWL axioms (prefer plain Markdown/Docs for informal human-only notes; use Open Ontologies when agents or systems need a verifiable Single Source of Truth):

1. **Model simply**: Author the vocabulary in Turtle using SKOS (`skos:ConceptScheme`, `skos:Concept`, `skos:prefLabel`, `skos:altLabel`, `skos:definition`, `skos:broader`/`skos:narrower`) or minimal RDFS (`rdfs:Class`, `rdfs:label`, `rdfs:comment`).
2. **Version and isolate as a contract**: Store and iterate on the vocabulary using `onto_contract_save_draft`, compare revisions with `onto_contract_compare`, freeze releases with `onto_contract_publish`, and look up terms by name, definition, or IRI via `onto_contract_search` and `onto_contract_get`. This keeps small glossaries cleanly separated from the main triple store.
3. **Enforce terminology hygiene**:
   - Run `onto_validate` and `onto_lint` to catch syntax errors, missing labels, or missing definitions.
   - Run `onto_vocab_check` against downstream data or LLM outputs to reject non-standard or hallucinated terms.
   - Use `onto_align` to map `skos:Concept` terms (`skos:exactMatch`) across separate glossaries, and `onto_convert` (`inline_content` + `from`) to export JSON-LD, RDF/XML, or N-Triples for other tools.

### 2. Ontology Quality & Logic Audit ("Verify Before Trusting")

Use when authoring, reviewing, or debugging an ontology (pass `ontology_turtle` for isolated checks):

1. Run `onto_validate` (syntax check for Turtle, RDF/XML, JSON-LD, OFN) and `onto_lint` (missing labels, comments, domains, ranges).
2. Run `onto_defects` to catch 8 self-defeating TBox patterns (e.g., `transitive_and_functional`, `subclass_cycle`, `disjoint_with_ancestor`, `inherited_disjoint`) before reasoning.
3. Run `onto_dlp_boundary` on loaded ontologies to see which axioms the Horn rule table actually evaluates versus ignores.
4. Run `onto_classify_el` (fast OWL 2 EL classification) or `onto_reason` (`profile: "owl-rl"`, `"owl-rl-ext"`, or `"owl-dl"`). When running on the shared store, use `materialize: false` or `inference_graph: true` so inferred triples are not mixed into asserted data.
5. Diagnose contradictions or unexpected inferences with:
   - `onto_dl_explain` / `onto_dl_check` for DL tableaux subsumption and unsatisfiability traces.
   - `onto_justify` (`triple` or `inconsistency: true`) for minimal axiom pinpointing (MinAs).
   - `onto_provenance` (`why`, `lineage`, `trust`, `tropical` semirings) for algebraic derivation analysis.
   - `onto_repair` for minimum-cost or max-probability axiom removal suggestions.

### 3. Hallucination-Free Data & LLM Extraction Gatekeeping

Use when validating AI-generated RDF, structured JSON extractions, or incoming data feeds:

1. **Closed-world vocabulary gate**: Run `onto_vocab_check` on candidate Turtle data first. Open-world SHACL ignores undeclared predicates, whereas `onto_vocab_check` catches hallucinated predicates and classes immediately.
2. **SHACL shape verification**: Dry-run newly drafted SHACL shapes against the ontology with `onto_shacl_check` to catch mistyped IRIs or malformed cardinalities.
3. **Post-inference validation**: Run `onto_owl_shacl_coevolve_check` to validate SHACL against the OWL-RL closure in a sandbox copy without mutating the store. This catches violations on classes inherited via reasoning.
4. **Structured extraction (SPIRES pattern)**: Call `onto_extract_scaffold` for a target class to derive a strict extraction schema, perform extraction, then validate the JSON array with `onto_extract_validate`.

### 4. Data-to-Ontology Bootstrap

Use when starting from spreadsheets, JSON/YAML datasets, or relational schemas:

1. Run `onto_induce` (`load: false` to preview safely) on CSV, JSON, NDJSON, XML, YAML, XLSX, or Parquet to generate an evidence-backed OWL class, SHACL shapes, and ingestion mapping.
2. For existing instances in the store, run `onto_shape_induce` to mine candidate SHACL shapes ranked by `support x confidence`.
3. For PostgreSQL or DuckDB sources, use `onto_import_schema` to turn tables and foreign keys into OWL classes and object properties, and `onto_sql_ingest` (with `sync_key` and `watermark_column` for incremental CDC) to load instances.

### 5. Terraform-Style Ontology Change Management

Use when modifying the shared ontology or managing versioned vocabularies:

1. Save a rollback point with `onto_version` and protect critical IRIs with `onto_lock`.
2. Run `onto_plan` with the proposed Turtle. Keep `check_conservativity: true` and `check_logic: true` (defaults) so semantic regressions (such as a new `rdfs:domain` silently reclassifying existing individuals) and new inconsistencies are flagged before applying.
3. Inspect term drift or renames with `onto_drift` (`format: "kgcl"` for readable change logs).
4. For gated production changes, evaluate policies (`onto_policy_check`) or causal risk (`onto_certify_action`) before running `onto_apply` (`mode: "safe"` or `"migrate"`). Revert with `onto_rollback` if needed.
5. For shared public vocabulary editions, manage drafts and immutable releases via `onto_contract_search`, `onto_contract_get`, `onto_contract_save_draft`, `onto_contract_compare`, and `onto_contract_publish`.

### 6. Lossless GraphRAG Grounding & Alignment

Use when scoping a large knowledge graph for LLM reasoning or merging two schemas:

1. **Explore**: Use `onto_stats`, `onto_query` (SPARQL), and `onto_communities` (deterministic community skeletons and inter-community bridges) to map a corpus before traversing individual nodes.
2. **Extract without entailment loss**: Prefer `onto_module_extract` (`locality: "star"`, `include_annotations: true`) over fixed-hop BFS (`onto_segment_retrieve`) when preserving logical consequences over seed IRIs matters. If auditing an external or heuristic slice, use `onto_closure_diff` or `graph_projection_entailment_check` rather than relying on `graph_projection_lossy_check` coverage alone.
3. **Align vocabularies**: Use `onto_align` (`dry_run: true`, `fusion: "rrf"` for cold start) or `onto_align_flora` (embedding-free fuzzy alignment), route uncertain pairs through `borderline_partition`, and record verdicts with `onto_align_feedback`.

### 7. Bitemporal Queries & Claim Provenance

Use when named graphs carry `temporal:validFrom`/`validTo`/`recordedAt`/`recordedUntil` or `prov:wasDerivedFrom` metadata:

1. Inspect active graphs at a point in time with `onto_temporal_snapshot`, query with `onto_temporal_query`, and separate true overlapping contradictions from historical updates with `onto_temporal_conflicts`.
2. Always pass `valid_at` / `as_of` (or `all_versions: true`) and `materialize: false` when running `onto_reason` or `onto_shacl` on a temporally versioned store.
3. Audit whether graph claims are backed by cited sources using `onto_support_check`, `onto_support_verdict`, and `onto_support_report`.

## Gotchas

- **Repository loading**: `onto_repo_list` and `onto_repo_load` fail if `ontology_dirs` is not configured on the host. Fall back to inline Turtle (`ontology_turtle` / `onto_load(turtle=...)`), `onto_marketplace`, or `onto_pull`.
- **Reasoning profile limits**: `owl-dl` does not support `inference_graph`, `certificate_dir`, `onto_justify`, `onto_provenance`, or temporal scoping. Use `owl-rl` or `owl-rl-ext` for derivation-based tools and `owl-dl` when complete SHIQ tableaux consistency/subsumption is required.
- **Format conversion**: Use `onto_convert` with `inline_content` + `from` to convert cleanly between Turtle, N-Triples, RDF/XML, JSON-LD, and OWL 2 Functional Syntax (OFN) without touching the shared store.
