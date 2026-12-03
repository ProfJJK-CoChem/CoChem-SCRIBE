# Legacy Root Scripts Archive (`legacy_archive/`)

These 11 pre-v1.0 unshipped root scripts were archived during the `CoChem-SCRIBE` v1.0.0 modularization (`docs/SRS.md` §6.2):

- `cochem_scribe_archive.py`
- `cochem_scribe_compiler.py`
- `cochem_scribe_master.py`
- `cochem_scribe_web.py`
- `scribe_doc_manager.py`
- `scribe_figure_generator.py`
- `scribe_inference.py`
- `scribe_legacy_bundler.py`
- `scribe_orchestration.py`
- `scribe_payload_builder.py`
- `update_bp.py`

They are excluded from the installable wheel (`pyproject.toml`: `where = ["src"]`, `include = ["cochem_scribe*"]`) and superseded by the modular `src/cochem_scribe/` v1.0.0 architecture (`style`, `schema`, `ledger`, `tables`, `plugins`, `manuscript`). They remain preserved here strictly for historical reference and legacy regression test compatibility (`tests/test_scribe.py`).
