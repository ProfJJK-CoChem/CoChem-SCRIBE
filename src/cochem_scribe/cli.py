"""Command-line interface for CoChem-SCRIBE v1.0 (`cochem-scribe`)."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from .manuscript.starters import build_manuscript_starters
from .plugins.pipeline import run_scribe_pipeline
from .plugins.registry import list_plugins, resolve_pathway
from .provider import scribe_provider
from .register import audit_farir_exclusion, verify_source_register
from .renderers import render_geom_comparison, render_kinetic_rxn_profile
from .schema.package import BundleStatus
from .tables.exporter import export_l1_l7_tables, export_vdw_tables


def _parse_csv_list(raw: str | None) -> list[str] | None:
    if raw is None or not raw.strip():
        return None
    return [item.strip() for item in raw.split(",") if item.strip()]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cochem-scribe",
        description="CoChem-SCRIBE v1.0 verified-output scientific publication pipeline, tables, manuscript starters, and provenance auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # --- Preserved v0.2.0 subcommands ---
    p_geom = sub.add_parser(
        "render-geom",
        help="Render CoChem-GEOM verified structural comparison JSON to PNG + PDF.",
    )
    p_geom.add_argument("--input", required=True, help="Path to CoChem-GEOM comparison JSON.")
    p_geom.add_argument("--out-png", required=True, help="Output PNG figure path.")
    p_geom.add_argument("--out-pdf", required=True, help="Output PDF figure path.")
    p_geom.add_argument("--manifest", default=None, help="Optional SHA-256 provenance JSON path.")
    p_geom.add_argument(
        "--strict",
        action="store_true",
        help="Raise on any PENDING computed/fitted column instead of rendering an explicit PENDING slot.",
    )

    p_kin = sub.add_parser(
        "render-kinetic",
        help="Render CoChem-KINETIC verified 5-point stationary_table.csv to PNG + PDF.",
    )
    p_kin.add_argument("--input", required=True, help="Path to stationary_table.csv.")
    p_kin.add_argument("--out-png", required=True, help="Output PNG figure path.")
    p_kin.add_argument("--out-pdf", required=True, help="Output PDF figure path.")
    p_kin.add_argument(
        "--energy-column",
        default="delta_g_qrrho_kcal",
        help="Relative free-energy column name (default: delta_g_qrrho_kcal).",
    )
    p_kin.add_argument(
        "--allow-pending",
        action="store_true",
        help="Allow rendering explicit PENDING slots instead of raising in strict mode.",
    )
    p_kin.add_argument("--title", default=None, help="Optional custom figure title.")
    p_kin.add_argument("--manifest", default=None, help="Optional SHA-256 provenance JSON path.")

    p_reg = sub.add_parser(
        "verify-register",
        help="Verify the 19-entry Drive figure source register and encyclopedia exclusion gate.",
    )
    p_reg.add_argument(
        "--register",
        default=None,
        help="Path to CSV or JSON figure register (defaults to packaged manifest).",
    )
    p_reg.add_argument(
        "--verify-on-disk",
        action="store_true",
        help="Re-hash all 19 Drive source scripts and archived reference PDFs on disk.",
    )

    p_audit = sub.add_parser(
        "audit-farir",
        help="Audit a file or directory for out-of-scope encyclopedia strings.",
    )
    p_audit.add_argument("--path", required=True, help="File or directory to audit.")

    sub.add_parser(
        "provider-info",
        help="Print CoChem-BASE `cochem.module-provider/1` metadata as JSON.",
    )

    # --- New v1.0.0 subcommands ---
    p_pipe = sub.add_parser(
        "run-pipeline",
        help="Run the 4-layer CoChem-SCRIBE v1.0 pipeline emitting ledger & cochem-publication-package/1 manifest.",
    )
    p_pipe.add_argument("--data-dir", required=True, help="Directory containing verified CSV/JSON inputs.")
    p_pipe.add_argument("--out-dir", required=True, help="Output directory for deliverables, ledger, and manifest.")
    p_pipe.add_argument("--campaign-slug", default=None, help="Campaign slug (e.g. hcooh-hsh).")
    p_pipe.add_argument("--pathway", default="vdw_topos", help="Pathway ID or alias (default: vdw_topos).")
    p_pipe.add_argument("--tables", default=None, help="Optional comma-separated table IDs (e.g. T1A,T2A,T3).")
    p_pipe.add_argument("--scripts-dir", default=None, help="Optional modular stage scripts directory.")
    p_pipe.add_argument("--skip-pdf", action="store_true", help="Skip pdflatex compilation (write .tex only).")
    p_pipe.add_argument("--with-manuscript", action="store_true", help="Also generate manuscript starters + .bib.")
    p_pipe.add_argument(
        "--bundle-status",
        default=BundleStatus.AWAITING_HUMAN_VERIFICATION.value,
        choices=[s.value for s in BundleStatus],
        help="Bundle lifecycle status stamped into publication-manifest.json.",
    )
    p_pipe.add_argument("--pdflatex", default=None, help="Optional explicit path to pdflatex executable.")

    p_tbl = sub.add_parser(
        "build-tables",
        help="Build standalone 9.5-10 pt booktabs tables across all 6 publication formats.",
    )
    p_tbl.add_argument("--data-dir", required=True, help="Directory with canonical CSVs or L1-L7 JSON.")
    p_tbl.add_argument("--out-dir", required=True, help="Output directory for 6-format table deliverables.")
    p_tbl.add_argument("--campaign-slug", default=None, help="Campaign slug override.")
    p_tbl.add_argument("--pathway", default="vdw_topos", help="Pathway ID or alias (vdw_topos | rotational_torq).")
    p_tbl.add_argument("--tables", default=None, help="Optional comma-separated table IDs.")
    p_tbl.add_argument("--skip-pdf", action="store_true", help="Skip pdflatex compilation.")
    p_tbl.add_argument("--pdflatex", default=None, help="Optional explicit path to pdflatex executable.")

    p_ms = sub.add_parser(
        "build-manuscript-starters",
        help="Generate deterministic methods/experimental/results starters (.tex + .md) and cochem_citations.bib.",
    )
    p_ms.add_argument("--out-dir", required=True, help="Output directory for manuscript starters and .bib.")
    p_ms.add_argument("--campaign-slug", required=True, help="Campaign slug (e.g. hcooh-hsh).")
    p_ms.add_argument("--pathway", default="vdw_topos", help="Pathway ID or alias (default: vdw_topos).")
    p_ms.add_argument("--methods", default=None, help="Comma-separated method/engine tokens to cite.")
    p_ms.add_argument("--tables-datasource", default=None, help="Optional path to tables_datasource.json.")
    p_ms.add_argument("--l1-l7-datasource", default=None, help="Optional path to l1_l7_datasource.json.")
    p_ms.add_argument("--ledger", default=None, help="Optional path to figure_ledger.csv.")
    p_ms.add_argument("--tables", default=None, help="Optional comma-separated Table IDs to reference.")
    p_ms.add_argument("--figures", default=None, help="Optional comma-separated Figure IDs to reference.")

    p_plug = sub.add_parser(
        "list-plugins",
        help="List all 9 CoChem pathway plugins, built-in table builders, and discovered figure renderers.",
    )
    p_plug.add_argument("--pathway", default=None, help="Optional pathway ID or alias filter.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "render-geom":
        receipt = render_geom_comparison(
            comparison_json_path=args.input,
            out_png=args.out_png,
            out_pdf=args.out_pdf,
            manifest_path=args.manifest,
            strict=args.strict,
        )
        print(json.dumps(receipt, indent=2))
        return 0

    if args.command == "render-kinetic":
        receipt = render_kinetic_rxn_profile(
            stationary_csv_path=args.input,
            out_png=args.out_png,
            out_pdf=args.out_pdf,
            energy_column=args.energy_column,
            strict=not args.allow_pending,
            title=args.title,
            manifest_path=args.manifest,
        )
        print(json.dumps(receipt, indent=2))
        return 0

    if args.command == "verify-register":
        report = verify_source_register(
            register_csv_path=args.register,
            verify_on_disk=args.verify_on_disk,
        )
        print(json.dumps(report, indent=2))
        return 0

    if args.command == "audit-farir":
        report = audit_farir_exclusion(args.path, raise_on_violation=False)
        print(json.dumps(report, indent=2))
        return 0 if report["passed"] else 1

    if args.command == "provider-info":
        print(json.dumps(scribe_provider(), indent=2))
        return 0

    if args.command == "run-pipeline":
        manifest = run_scribe_pipeline(
            data_dir=args.data_dir,
            out_dir=args.out_dir,
            campaign_slug=args.campaign_slug,
            pathway=args.pathway,
            tables=_parse_csv_list(args.tables),
            compile_pdf=not args.skip_pdf,
            with_manuscript_starters=args.with_manuscript,
            scripts_dir=args.scripts_dir,
            bundle_status=BundleStatus(args.bundle_status),
            pdflatex_bin=args.pdflatex,
        )
        print(json.dumps(manifest, indent=2))
        return 0 if manifest["overall_passed"] else 1

    if args.command == "build-tables":
        plugin = resolve_pathway(args.pathway)
        slug = args.campaign_slug or plugin.default_campaign_slug
        tids = _parse_csv_list(args.tables)
        try:
            if plugin.pathway_id == "rotational_torq":
                results = export_l1_l7_tables(
                    data_dir=args.data_dir,
                    out_dir=args.out_dir,
                    campaign_slug=slug,
                    table_ids=tuple(tids) if tids else ("Table1_master", "Table3_challenge2"),
                    compile_pdf=not args.skip_pdf,
                    pdflatex_bin=args.pdflatex,
                )
            else:
                results = export_vdw_tables(
                    data_dir=args.data_dir,
                    out_dir=args.out_dir,
                    campaign_slug=slug,
                    table_ids=tuple(tids) if tids else ("T1A", "T2A", "T3"),
                    compile_pdf=not args.skip_pdf,
                    pdflatex_bin=args.pdflatex,
                )
        except (RuntimeError, FileNotFoundError) as exc:
            err_payload = {
                "pathway": plugin.pathway_id,
                "campaign_slug": slug,
                "overall_passed": False,
                "error": str(exc),
                "tables": [],
            }
            print(json.dumps(err_payload, indent=2))
            return 1
        all_ok = True
        if not args.skip_pdf:
            for r in results:
                cr = r.compile_result
                if cr is None or not cr.passed or cr.max_overfull_pt > 0.0:
                    all_ok = False
        payload = {
            "pathway": plugin.pathway_id,
            "campaign_slug": slug,
            "overall_passed": all_ok,
            "tables": [
                {
                    "table_id": r.table_id,
                    "outputs": {k: str(v) for k, v in r.output_paths().items()},
                    "pdf_passed": r.compile_result.passed if r.compile_result else None,
                    "max_overfull_pt": r.compile_result.max_overfull_pt if r.compile_result else None,
                    "page_count": r.compile_result.page_count if r.compile_result else None,
                }
                for r in results
            ],
        }
        print(json.dumps(payload, indent=2))
        return 0 if all_ok else 1

    if args.command == "build-manuscript-starters":
        plugin = resolve_pathway(args.pathway)
        receipt = build_manuscript_starters(
            out_dir=Path(args.out_dir),
            campaign_slug=args.campaign_slug,
            pathway=plugin.pathway_id,
            methods=_parse_csv_list(args.methods),
            tables_datasource_path=args.tables_datasource,
            l1_l7_datasource_path=args.l1_l7_datasource,
            ledger_path=args.ledger,
            extra_tables=tuple(_parse_csv_list(args.tables) or ()),
            extra_figures=tuple(_parse_csv_list(args.figures) or ()),
        )
        print(json.dumps(receipt, indent=2))
        return 0

    if args.command == "list-plugins":
        print(json.dumps(list_plugins(pathway=args.pathway), indent=2))
        return 0

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
