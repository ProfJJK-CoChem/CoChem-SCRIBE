---
schema: cochem-srs/5.0
repo: CoChem-SCRIBE
version: 1.0.0
status: ACTIVE_CORE (v1.0.0 modular core, pubstyle v1.0, 6-format booktabs tables, 9-pathway registry & manuscript starters)
pipeline_baseline: 5.0.0
decision_ref: swarm-1126-8efd
---

# Software Requirements Specification: CoChem-SCRIBE v1.0 (Pipeline 5.0.0)

## 1. Purpose, Scope & System Classification

`CoChem-SCRIBE` (`ProfJJK-CoChem/CoChem-SCRIBE`, Python distribution `cochem-scribe` v1.0.0) is an **`ACTIVE_CORE`** (`wave1_core_9`) repository in the CoChem Pipeline 5.0.0 ecosystem. It delivers deterministic, zero-fabrication scientific publication rendering, `pubstyle` v1.0 journal styling, Narrative-First figure/table ledgers, standalone 6-format booktabs LaTeX tables, 9-pathway plugin orchestration, deterministic manuscript starters, and cryptographic SHA-256 + UTF-8 byte-span provenance manifests (`cochem-publication-package/1`).

The installable package lives exclusively under `src/cochem_scribe/` (`pyproject.toml` `where = ["src"]`, `include = ["cochem_scribe*"]`) with console entrypoint `cochem-scribe = "cochem_scribe.cli:main"` exposing 9 subcommands (`render-geom`, `render-kinetic`, `verify-register`, `audit-farir`, `provider-info`, `run-pipeline`, `build-tables`, `build-manuscript-starters`, `list-plugins`).

## 2. 4-Layer Modular Architecture (`R1`–`R4`, `R10`–`R11`, `R16`)

1. **Layer 1 — Verification & Schema Contracts (`src/cochem_scribe/schema/`, `src/cochem_scribe/ledger/`):**
   - Canonical 19-column long-format `energy_results.csv` contract (`cochem_scribe.schema.results`).
   - `cochem-publication-package/1` manifest contract with UTF-8 byte-span provenance (`ByteSpanProvenance`) and explicit lifecycle enum (`BundleStatus`: `AWAITING_HUMAN_VERIFICATION`, `VERIFIED_FOR_PI_SIGNOFF`, `PUBLICATION_READY`).
   - Atomic lock-safe Narrative-First `figure_ledger.csv` enforcing `study_role`, `scientific_claim`, and `companion_table_id`, preserving `PENDING`/`NaN` slots honestly, and prohibiting embedded Matplotlib `ax.table` (`R3`).
   - Deterministic Layer-1 raw-log verifier (`cochem_scribe.ledger.cochem_scribe_verifier`) covering ORCA 6.1.1, GPU4PySCF/PySCF, Multiwfn, NBO 7, canonical `T1A`/`T2A`/`T3` CSVs, L1–L7 benchmark JSON (`GATE-TIER-REGRESSION`, `GATE-HFS-CENTROID-MASKING`), and zero-provenance-clutter linting.
2. **Layer 2 & 3 — `pubstyle` v1.0 & Dynamic Figure Plugins (`src/cochem_scribe/style/`, `src/cochem_scribe/plugins/`):**
   - `cochem_scribe.style.pubstyle` provides `3.35"` single-column / `7.0"` double-column ACS/AIP defaults plus `ACS_JPC`, `AIP_JCP`, `RSC_PCCP`, `JACS`, `JMS`, `Poster_48x36`, and `Colloquium_16x9` profiles, STIX serif typography, Okabe-Ito colorblind-safe palettes, open top/right spines, deterministic TrueType-embedded PDF (`pdf.fonttype=42`), 300 DPI PNG, and SVG export (`R2`).
   - 9-pathway plugin registry (`vdw_topos`, `rotational_torq`, `torsional_scan`, `kinetics`, `benchmark`, `nmr_shift`, `excited_lumos`, `dynamics_pulse`, `keratin_cure`) dynamically discovering figure archetypes from `cochem_scribe.figures.registry` when installed (`R10`).
3. **Standalone Booktabs Tables & 6-Format Exporter (`src/cochem_scribe/tables/`, `R4`):**
   - Promoted builders for `T1A`, `T2A`, `T3`, `Table1_master` (L1–L7), and `Table3_challenge2` (L1–L7).
   - Unified 6-format exporter emitting `.csv`, `.xlsx` (strictly `table` + `caption` tabs, zero ORACLE provenance clutter), standalone `9.5–10 pt` booktabs `.tex`, manuscript-ready `_tabular.tex`, OOXML `.docx`, and live `pdflatex`-compiled 1-page `.pdf` strictly asserting `0` LaTeX errors and `0 pt` horizontal overfull.
4. **Deterministic Manuscript Starters & Citation Delegation (`src/cochem_scribe/manuscript/`, `R11`):**
   - Emits `methods_starter.{tex,md}`, `experimental_starter.{tex,md}` (explicit `[EXPERIMENTAL INPUT REQUIRED]`), `results_starter.{tex,md}` (citing generated `Table T*` / `Figure F*` with explicit `[SCIENTIFIC INTERPRETATION — AUTHOR/STUDENT TO COMPLETE]`), and `cochem_citations.bib` delegating to `cochem_base.provenance.citations` with clean DOI-verified fallback (zero legacy `MPQC 4.0.0`).
5. **Layer 4 — Master CLI & `CoChem-BASE` Provider (`src/cochem_scribe/cli.py`, `src/cochem_scribe/provider.py`):**
   - Preserves all v0.2.0 renderers (`render_geom_comparison`, `render_kinetic_rxn_profile`), 19-entry source register (`verify_source_register`), and exclusion gate (`audit_farir_exclusion`), while exposing v1.0 pipeline, table, manuscript, and plugin entrypoints.

## 3. Verification, Zero-Mock CI Gates & Acceptance Criteria (`R16`)

- **Zero-Mock CI Gate:** `tests/test_zero_mock_and_no_sim_gate.py` and `tests/test_anti_spoofing.py` enforce AST zero-mock compliance across `.py` and `.ipynb` files with `.anti_spoof_amnesty.json == []`.
- **Real-Data Test Suites:** `tests/test_scribe_v1_core.py`, `tests/test_scribe_v1_tables.py`, `tests/test_scribe_v1_manuscript.py`, `tests/test_scribe_verified_renderers.py`, `tests/test_scribe.py`, and `tests/test_audit_075.py` verify real-data execution, live `pdflatex` `0 pt` overfull compilation, and `CR=0` LF hygiene.

## 4. Archived Legacy Root Scripts (`§6.2` Resolved)

The 11 pre-v1.0 unshipped root legacy scripts (`cochem_scribe_archive.py`, `cochem_scribe_compiler.py`, `cochem_scribe_master.py`, `cochem_scribe_web.py`, `scribe_doc_manager.py`, `scribe_figure_generator.py`, `scribe_inference.py`, `scribe_legacy_bundler.py`, `scribe_orchestration.py`, `scribe_payload_builder.py`, `update_bp.py`) have been cleanly archived under `legacy_archive/` and excluded from wheel distribution.
