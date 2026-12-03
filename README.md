# CoChem-SCRIBE v1.0: Modular Verified-Output Scientific Publication Suite & FAIR Provenance

**Author/PI:** Dr. Joshua John Klaassen  
**Institution:** Tennessee Tech University  
**ORCiD:** [https://orcid.org/0009-0007-1506-4401](https://orcid.org/0009-0007-1506-4401)  
**GitHub Organization:** [https://github.com/ProfJJK-CoChem](https://github.com/ProfJJK-CoChem)  
**License:** Apache License, Version 2.0 ([LICENSE](LICENSE))

---

## 1. Module Overview

`CoChem-SCRIBE` v1.0.0 is the deterministic, zero-fabrication scientific publication suite, standalone booktabs table compiler, Narrative-First figure/table ledger, manuscript starter engine, and cryptographic FAIR provenance module of the CoChem Pipeline 5.0.0 ecosystem.

Every deliverable emitted by `CoChem-SCRIBE` traces deterministically to SHA-256-verified upstream computational outputs:

- **4-Layer Modular Pipeline (`R1`):** Separates Layer-1 raw-log verification (`cochem_scribe.ledger.cochem_scribe_verifier`), Layer-2/3 figure panels & `pubstyle` v1.0 assembly (dynamically discovered from `cochem_scribe.figures` plugins), standalone booktabs tables (`cochem_scribe.tables`), and Layer-4 master CLI orchestration (`cochem_scribe.plugins.pipeline`).
- **`pubstyle` v1.0 (`R2`):** `cochem_scribe.style.pubstyle` enforces `3.35"` single-column / `7.0"` double-column ACS/AIP defaults plus `ACS_JPC`, `AIP_JCP`, `RSC_PCCP`, `JACS`, `JMS`, `Poster_48x36`, and `Colloquium_16x9` profiles, STIX serif typography, Okabe-Ito colorblind-safe palettes, open top/right spines, deterministic TrueType-embedded vector PDF (`fonttype=42`) + 300 DPI PNG + SVG export, and zero embedded Matplotlib `ax.table`.
- **Narrative-First Ledger & `cochem-publication-package/1` (`R3`):** Enforces canonical 19-column long-format `energy_results.csv`, UTF-8 byte-span provenance records, explicit bundle lifecycle states (`AWAITING_HUMAN_VERIFICATION`, `VERIFIED_FOR_PI_SIGNOFF`, `PUBLICATION_READY`), and atomic `figure_ledger.csv` requiring `study_role`, `scientific_claim`, and `companion_table_id` while preserving `PENDING` / `NaN` slots honestly.
- **Standalone 9.5–10 pt Booktabs Tables & 6-Format Exporter (`R4`):** Compiles `T1A`, `T2A`, `T3`, `Table1_master` (L1–L7), and `Table3_challenge2` (L1–L7) with live `pdflatex` `0 pt` horizontal overfull verification alongside synchronized `.csv`, `.xlsx` (strictly `table` + `caption` tabs, zero ORACLE provenance clutter), standalone `.tex`, manuscript-ready `_tabular.tex`, `.docx`, and `.pdf` exports.
- **9-Pathway Plugin Registry (`R10`):** Canonical contracts for `vdw_topos`, `rotational_torq`, `torsional_scan`, `kinetics`, `benchmark`, `nmr_shift`, `excited_lumos`, `dynamics_pulse`, and `keratin_cure` with dynamic discovery of figure plugins from `cochem_scribe.figures`.
- **Deterministic Manuscript Starters & `CoChem-BASE` Citations (`R11`):** Generates `methods_starter.{tex,md}`, `experimental_starter.{tex,md}` (explicit `[EXPERIMENTAL INPUT REQUIRED]`), `results_starter.{tex,md}` (explicit `[SCIENTIFIC INTERPRETATION — AUTHOR/STUDENT TO COMPLETE]`), and `cochem_citations.bib` delegating to `cochem_base.provenance.citations` with clean DOI-verified fallback.
- **Strict Zero-Mock & Asset Hygiene (`R16`):** Enforced via AST firewall (`tests/test_zero_mock_and_no_sim_gate.py`, `tests/test_anti_spoofing.py`, `.anti_spoof_amnesty.json == []`). Legacy pre-v1.0 root scripts are archived in `legacy_archive/`.

---

## 2. Installation

CPU-only core installation (Windows and WSL2 Linux):

```bash
pip install --no-build-isolation -e .
```

Optional extras for Zstandard archiving, legacy HDF5/Plotly/Jinja2 tooling, and developer tools:

```bash
pip install --no-build-isolation -e ".[legacy,dev]"
```

---

## 3. CLI Reference (`cochem-scribe`)

All v0.2.0 commands are preserved alongside the new v1.0.0 commands:

| Command | Version | Description |
|---|---|---|
| `cochem-scribe render-geom` | v0.2.0+ | Render verified `CoChem-GEOM` structural comparison JSON to PNG + PDF with explicit `PENDING` handling. |
| `cochem-scribe render-kinetic` | v0.2.0+ | Render verified 5-point `CoChem-KINETIC` `stationary_table.csv` reaction profiles. |
| `cochem-scribe verify-register` | v0.2.0+ | Verify the 19-entry in-scope figure source register and exclusion gate. |
| `cochem-scribe audit-farir` | v0.2.0+ | Audit files or directories for out-of-scope encyclopedia strings. |
| `cochem-scribe provider-info` | v0.2.0+ | Emit `cochem.module-provider/1` capability metadata as JSON. |
| `cochem-scribe run-pipeline` | v1.0.0 | Execute the 4-layer publication pipeline emitting Narrative-First `figure_ledger.csv` and `cochem-publication-package/1`. |
| `cochem-scribe build-tables` | v1.0.0 | Export `T1A`/`T2A`/`T3` or `L1-L7` tables across `.csv`, `.xlsx`, `.tex`, `_tabular.tex`, `.docx`, and `0 pt` overfull `.pdf`. |
| `cochem-scribe build-manuscript-starters` | v1.0.0 | Generate `methods_starter`, `experimental_starter`, `results_starter` (`.tex`/`.md`), and `cochem_citations.bib`. |
| `cochem-scribe list-plugins` | v1.0.0 | Inspect all 9 pathway plugin contracts, built-in table plugins, and discovered figure plugins. |

---

## 4. `CoChem-BASE` Module Provider (`cochem.modules`)

```toml
[project.entry-points."cochem.modules"]
scribe = "cochem_scribe.provider:scribe_provider"
```

Preserves the 4 canonical `operations` (`render_geom_comparison`, `render_kinetic_rxn_profile`, `verify_source_register`, `audit_farir_exclusion`) and advertises `v1_operations` (`run_pipeline`, `build_tables`, `build_manuscript_starters`, `list_plugins`) across all 9 pathways.

---

## 5. Citation Policy

If this module is utilized in the generation of published figures or tables, please cite:
- *Klaassen, J. J. et al. "CoChem: Reproducible Ab Initio and Spectroscopic Workflows." Tennessee Tech University (2026).*

---

## 6. License

Licensed under the **Apache License, Version 2.0** (the "License"). You may not use this repository except in compliance with the License. See [LICENSE](LICENSE) for the full text.
