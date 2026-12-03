"""CoChem-BASE `cochem.modules` entry point provider (`scribe_provider`).

Conforms to `cochem.module-provider/1` and exposes side-effect-free discovery,
versioned operation metadata, and execution dispatch for CoChem-SCRIBE v1.0:
- Preserves all four canonical v0.2.0 operations (`render_geom_comparison`,
  `render_kinetic_rxn_profile`, `verify_source_register`, `audit_farir_exclusion`)
- Exposes v1.0 4-layer pipeline, 6-format booktabs tables, 9-pathway plugins,
  and deterministic manuscript starters via `v1_operations` and `dispatch_v1_operation`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .manuscript.starters import build_manuscript_starters
from .plugins.pipeline import run_scribe_pipeline
from .plugins.registry import PATHWAY_IDS, list_plugins
from .register import audit_farir_exclusion, verify_source_register
from .renderers import render_geom_comparison, render_kinetic_rxn_profile, sha256_file
from .schema.package import BundleStatus
from .tables.exporter import export_l1_l7_tables, export_vdw_tables

INTEGRATION_CONTRACT = "cochem.module-handoff/1"
SCIENTIFIC_API_VERSION = "cochem.module-provider/1"
VERSION = "1.0.0"

OPERATIONS: tuple[str, ...] = (
    "render_geom_comparison",
    "render_kinetic_rxn_profile",
    "verify_source_register",
    "audit_farir_exclusion",
)

V1_OPERATIONS: tuple[str, ...] = (
    "run_pipeline",
    "build_tables",
    "build_manuscript_starters",
    "list_plugins",
)


def metadata() -> dict[str, Any]:
    """Return side-effect-free `cochem.module-provider/1` capability metadata."""
    return {
        "module_id": "scribe",
        "distribution": "CoChem-SCRIBE",
        "package_name": "cochem-scribe",
        "version": VERSION,
        "integration_contract": INTEGRATION_CONTRACT,
        "scientific_api_version": SCIENTIFIC_API_VERSION,
        "operations": list(OPERATIONS),
        "v1_operations": list(V1_OPERATIONS),
        "pathways": list(PATHWAY_IDS),
        "execute_handoff": "cochem_scribe.provider:execute_handoff",
        "scientific_apis": {
            "render_geom_comparison": {
                "available": True,
                "required_engines": [],
                "supported_engines": ["matplotlib"],
                "scope": (
                    "Render verified CoChem-GEOM structural comparisons "
                    "(r_e ORCA/PySCF, r_s Kraitchman, r_0 weighted fit, explicit r_e^SE PENDING) "
                    "with SHA-256 provenance."
                ),
            },
            "render_kinetic_rxn_profile": {
                "available": True,
                "required_engines": [],
                "supported_engines": ["matplotlib"],
                "scope": (
                    "Render verified 5-stationary-point reaction-coordinate free-energy profiles "
                    "(R, TS1, Int_tet, TS2, P) strictly rejecting or marking PENDING unverified rows."
                ),
            },
            "verify_source_register": {
                "available": True,
                "required_engines": [],
                "supported_engines": ["python"],
                "scope": (
                    "Verify the 19-entry in-scope Drive figure register (4 FTMW + 15 Keratin v1.1.0) "
                    "and enforce encyclopedia exclusion."
                ),
            },
            "audit_farir_exclusion": {
                "available": True,
                "required_engines": [],
                "supported_engines": ["python"],
                "scope": (
                    "Audit files, directories, or structured records for out-of-scope "
                    "encyclopedia material."
                ),
            },
            "run_pipeline": {
                "available": True,
                "required_engines": [],
                "supported_engines": ["python", "pdflatex", "openpyxl"],
                "scope": (
                    "Run 4-layer CoChem-SCRIBE v1.0 pipeline emitting Narrative-First figure_ledger.csv, "
                    "6-format booktabs tables, and cochem-publication-package/1 manifests."
                ),
            },
            "build_tables": {
                "available": True,
                "required_engines": [],
                "supported_engines": ["python", "pdflatex", "openpyxl"],
                "scope": (
                    "Build standalone 9.5-10 pt booktabs LaTeX tables with 0 pt overfull and synchronized "
                    "CSV, XLSX (table+caption tabs only), TEX, _tabular.tex, DOCX, and PDF exports."
                ),
            },
            "build_manuscript_starters": {
                "available": True,
                "required_engines": [],
                "supported_engines": ["python"],
                "scope": (
                    "Generate deterministic methods_starter, experimental_starter, results_starter, "
                    "and method-driven cochem_citations.bib delegating to CoChem-BASE."
                ),
            },
            "list_plugins": {
                "available": True,
                "required_engines": [],
                "supported_engines": ["python"],
                "scope": (
                    "Inspect all 9 CoChem research pathway contracts, built-in table plugins, "
                    "and dynamically discovered cochem_scribe.figures archetypes."
                ),
            },
        },
    }


def dispatch_operation(operation: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Execute one of the declared CoChem-SCRIBE canonical or v1.0 operations."""
    if operation in V1_OPERATIONS:
        return dispatch_v1_operation(operation, payload)

    if operation not in OPERATIONS:
        raise ValueError(
            f"Unsupported CoChem-SCRIBE operation {operation!r}; valid: {OPERATIONS + V1_OPERATIONS}"
        )

    if operation == "render_geom_comparison":
        return render_geom_comparison(
            comparison_json_path=payload["comparison_json_path"],
            out_png=payload["out_png"],
            out_pdf=payload["out_pdf"],
            manifest_path=payload.get("manifest_path"),
            strict=bool(payload.get("strict", False)),
        )

    if operation == "render_kinetic_rxn_profile":
        return render_kinetic_rxn_profile(
            stationary_csv_path=payload["stationary_csv_path"],
            out_png=payload["out_png"],
            out_pdf=payload["out_pdf"],
            energy_column=str(payload.get("energy_column", "delta_g_qrrho_kcal")),
            strict=bool(payload.get("strict", True)),
            title=payload.get("title"),
            manifest_path=payload.get("manifest_path"),
        )

    if operation == "verify_source_register":
        return verify_source_register(
            register_csv_path=payload.get("register_csv_path"),
            verify_on_disk=bool(payload.get("verify_on_disk", False)),
        )

    if operation == "audit_farir_exclusion":
        return audit_farir_exclusion(
            target=payload["target"],
            raise_on_violation=bool(payload.get("raise_on_violation", True)),
        )

    raise ValueError(f"Unhandled CoChem-SCRIBE operation {operation!r}")


def dispatch_v1_operation(operation: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Execute one of the CoChem-SCRIBE v1.0 modular publication operations."""
    if operation == "list_plugins":
        return list_plugins(pathway=payload.get("pathway"))

    if operation == "run_pipeline":
        status_raw = payload.get("bundle_status", BundleStatus.AWAITING_HUMAN_VERIFICATION.value)
        return run_scribe_pipeline(
            data_dir=payload["data_dir"],
            out_dir=payload["out_dir"],
            campaign_slug=payload.get("campaign_slug"),
            pathway=str(payload.get("pathway", "vdw_topos")),
            tables=payload.get("tables"),
            compile_pdf=bool(payload.get("compile_pdf", True)),
            with_manuscript_starters=bool(payload.get("with_manuscript_starters", False)),
            scripts_dir=payload.get("scripts_dir"),
            bundle_status=BundleStatus(status_raw),
            pdflatex_bin=payload.get("pdflatex_bin"),
        )

    if operation == "build_tables":
        pathway = str(payload.get("pathway", "vdw_topos"))
        compile_pdf = bool(payload.get("compile_pdf", True))
        if pathway in {"rotational_torq", "l1_l7"}:
            res = export_l1_l7_tables(
                data_dir=payload["data_dir"],
                out_dir=payload["out_dir"],
                campaign_slug=str(payload.get("campaign_slug", "l1_l7_pure_abinitio")),
                table_ids=tuple(payload.get("tables", ("Table1_master", "Table3_challenge2"))),
                compile_pdf=compile_pdf,
                pdflatex_bin=payload.get("pdflatex_bin"),
            )
        else:
            res = export_vdw_tables(
                data_dir=payload["data_dir"],
                out_dir=payload["out_dir"],
                campaign_slug=str(payload.get("campaign_slug", "hcooh-hsh")),
                table_ids=tuple(payload.get("tables", ("T1A", "T2A", "T3"))),
                compile_pdf=compile_pdf,
                pdflatex_bin=payload.get("pdflatex_bin"),
            )
        return {
            "pathway": pathway,
            "tables_built": [
                {
                    "table_id": item.table_id,
                    "outputs": {k: str(v) for k, v in item.output_paths().items()},
                    "pdf_passed": item.compile_result.passed if item.compile_result else None,
                    "max_overfull_pt": item.compile_result.max_overfull_pt if item.compile_result else None,
                }
                for item in res
            ],
        }

    if operation == "build_manuscript_starters":
        return build_manuscript_starters(
            out_dir=payload["out_dir"],
            campaign_slug=str(payload.get("campaign_slug", "hcooh-hsh")),
            pathway=str(payload.get("pathway", "vdw_topos")),
            methods=payload.get("methods"),
            tables_datasource_path=payload.get("tables_datasource_path"),
            l1_l7_datasource_path=payload.get("l1_l7_datasource_path"),
            ledger_path=payload.get("ledger_path"),
            extra_tables=tuple(payload.get("extra_tables", ())),
            extra_figures=tuple(payload.get("extra_figures", ())),
            force_citation_fallback=bool(payload.get("force_citation_fallback", False)),
        )

    raise ValueError(f"Unsupported CoChem-SCRIBE v1 operation {operation!r}; valid: {V1_OPERATIONS}")


def execute_handoff(
    *,
    handoff_path: str | Path,
    output_directory: str | Path,
    registry: str | Path | None = None,
) -> dict[str, Any]:
    """Execute a `cochem.module-handoff/1` manifest and return a `cochem.module-operation/1` receipt."""
    hpath = Path(handoff_path)
    out_dir = Path(output_directory)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(hpath.read_text(encoding="utf-8"))
    operation = str(manifest.get("operation", "")).strip()
    options = dict(manifest.get("options", {}))

    if operation == "render_geom_comparison":
        options.setdefault("out_png", str(out_dir / "geom_comparison.png"))
        options.setdefault("out_pdf", str(out_dir / "geom_comparison.pdf"))
        options.setdefault("manifest_path", str(out_dir / "manifest_sha256.json"))
    elif operation == "render_kinetic_rxn_profile":
        options.setdefault("out_png", str(out_dir / "kinetic_rxn_profile.png"))
        options.setdefault("out_pdf", str(out_dir / "kinetic_rxn_profile.pdf"))
        options.setdefault("manifest_path", str(out_dir / "manifest_sha256.json"))
    elif operation in {"run_pipeline", "build_tables", "build_manuscript_starters"}:
        options.setdefault("out_dir", str(out_dir))

    result = dispatch_operation(operation, options)
    provider_file = Path(__file__).resolve()
    return {
        "schema_version": "cochem.module-operation/1",
        "module_id": "scribe",
        "operation": operation,
        "status": "completed",
        "input_sha256": sha256_file(hpath),
        "provider_file": str(provider_file),
        "provider_sha256": sha256_file(provider_file),
        "registry": str(registry) if registry is not None else None,
        "result": result,
    }


class ScribeProvider:
    """CoChem-BASE `cochem.modules` callable provider object for CoChem-SCRIBE."""

    module_id = "scribe"
    distribution = "CoChem-SCRIBE"
    scientific_api_version = SCIENTIFIC_API_VERSION
    integration_contract = INTEGRATION_CONTRACT
    operations = OPERATIONS
    v1_operations = V1_OPERATIONS
    metadata = staticmethod(metadata)
    dispatch_operation = staticmethod(dispatch_operation)
    dispatch_v1_operation = staticmethod(dispatch_v1_operation)
    execute_handoff = staticmethod(execute_handoff)

    def __call__(self) -> dict[str, Any]:
        return metadata()


scribe_provider = ScribeProvider()
