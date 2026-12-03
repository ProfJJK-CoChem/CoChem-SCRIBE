"""CoChem-SCRIBE v1.0 4-Layer Pipeline Orchestrator (`run_scribe_pipeline`, R1/R3/R4/R10/R11).

Supports:
1. Native in-process 4-layer execution for registered pathways (`vdw_topos`, `rotational_torq`, etc.),
   dynamically discovering `cochem_scribe.figures` renderers when installed, exporting 6-format
   booktabs tables (`pdflatex` 0 pt overfull), and optionally generating manuscript starters.
2. External modular script-directory discovery (`verify_and_extract*.py` -> `panel_*.py` ->
   `assemble_*.py` -> `build_table_*.py` -> `compile_*tables_pdf.py`).

Always writes an atomic Narrative-First `figure_ledger.csv` (with mandatory `study_role`,
`scientific_claim`, `companion_table_id`) and `cochem-publication-package/1` `publication-manifest.json`.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from cochem_scribe.ledger.cochem_scribe_verifier import sha256_file
from cochem_scribe.ledger.figure_ledger import write_atomic_ledger
from cochem_scribe.manuscript.starters import build_manuscript_starters
from cochem_scribe.plugins.registry import (
    TABLE_PLUGINS,
    discover_figure_archetypes,
    resolve_pathway,
)
from cochem_scribe.schema.package import (
    PUBLICATION_PACKAGE_SCHEMA,
    BundleStatus,
    PublicationArtifactEntry,
    PublicationPackageManifest,
    write_publication_manifest,
)
from cochem_scribe.tables.exporter import export_l1_l7_tables, export_vdw_tables


def discover_stage_scripts(scripts_dir: str | Path) -> list[tuple[str, Path]]:
    """Return ordered `(stage_name, script_path)` tuples across all 4 pipeline layers."""
    root = Path(scripts_dir)
    ordered: list[tuple[str, Path]] = []
    stage_patterns = [
        ("verify_and_extract", "verify_and_extract*.py"),
        ("panel", "panel_*.py"),
        ("assemble", "assemble_*.py"),
        ("tables_build", "build_table_*.py"),
        ("tables_compile", "compile_*tables_pdf.py"),
    ]
    seen: set[Path] = set()
    for stage_name, pattern in stage_patterns:
        for script in sorted(root.glob(pattern)):
            resolved = script.resolve()
            if resolved not in seen and script.is_file():
                seen.add(resolved)
                ordered.append((stage_name, resolved))
    return ordered


def _classify_artifact(path: Path) -> tuple[str, str]:
    """Return `(artifact_type, ledger_kind)` for a generated file."""
    name = path.name
    if name.endswith("_tabular.tex"):
        return "latex_tabular_fragment", "table"
    if name.endswith("_SCRIBE_pub.pdf"):
        return "publication_table_pdf", "table"
    if name.endswith("_SCRIBE_pub.tex"):
        return "publication_table_tex", "table"
    if name.endswith("_SCRIBE_pub.xlsx"):
        return "publication_table_xlsx", "table"
    if name.endswith("_SCRIBE_pub.docx"):
        return "publication_table_docx", "table"
    if name.endswith("_SCRIBE_pub.csv"):
        return "publication_table_csv", "table"
    if name.endswith(".pdf"):
        return "publication_figure_pdf", "figure"
    if name.endswith(".png"):
        return "publication_figure_png", "figure"
    if name.endswith(".svg"):
        return "publication_figure_svg", "figure"
    if "verification_report" in name and name.endswith(".json"):
        return "verification_report", "report"
    if "datasource" in name and name.endswith(".json"):
        return "canonical_datasource", "datasource"
    if name.endswith("_starter.tex") or name.endswith("_starter.md") or name.endswith(".bib"):
        return "manuscript_starter", "manuscript"
    return "auxiliary", "auxiliary"


def _infer_narrative_metadata(
    path: Path,
    *,
    kind: str,
    campaign_slug: str,
) -> tuple[str, str, str, str]:
    """Return `(caption_id, study_role, scientific_claim, companion_table_id)` for Narrative-First ledger."""
    stem = path.stem
    for tid, tplug in TABLE_PLUGINS.items():
        if f"_{tid}_" in path.name or path.name.startswith(f"l1_l7_{tid}"):
            return tid, tplug.study_role, tplug.scientific_claim, tid

    if kind == "report":
        return (
            stem,
            "verification_report",
            f"Layer-1 deterministic verification receipt for {campaign_slug}.",
            "NONE",
        )
    if kind == "datasource":
        return (
            stem,
            "verification_report",
            f"SHA-256 verified extracted datasource for {campaign_slug}.",
            "NONE",
        )
    if kind == "manuscript":
        return (
            stem,
            "manuscript_starter",
            f"Deterministic data-grounded manuscript starter for {campaign_slug}.",
            "NONE",
        )
    if kind == "figure":
        return (
            stem,
            "main_text",
            f"Verified scientific figure artifact ({stem}) for {campaign_slug}.",
            "T1A",
        )
    return (
        stem,
        "supporting_info",
        f"Auxiliary verified output ({stem}) for {campaign_slug}.",
        "NONE",
    )


def _collect_ledger_and_manifest_artifacts(
    out_root: Path,
    *,
    campaign_slug: str,
    all_passed: bool,
    bundle_status: BundleStatus,
) -> tuple[list[dict[str, Any]], list[PublicationArtifactEntry]]:
    excluded = {"figure_ledger.csv", "publication-manifest.json", "RECEIPT.json"}
    artifact_files = sorted(
        p
        for p in out_root.iterdir()
        if p.is_file()
        and p.name not in excluded
        and not p.name.endswith(".tmp")
        and not p.name.startswith("_preview_")
    )
    today_iso = dt.date.today().isoformat()
    ledger_rows: list[dict[str, Any]] = []
    manifest_artifacts: list[PublicationArtifactEntry] = []

    for p in artifact_files:
        atype, kind = _classify_artifact(p)
        caption_id, study_role, claim, comp_table = _infer_narrative_metadata(
            p, kind=kind, campaign_slug=campaign_slug
        )
        digest = sha256_file(p)
        size = p.stat().st_size
        status_str = "PASS" if all_passed else "FAIL"
        ext = p.suffix.lstrip(".")
        ledger_rows.append(
            {
                "artifact_id": p.stem,
                "artifact_type": atype,
                "file": p.name,
                "filename": p.name,
                "formats": ext,
                "kind": kind,
                "caption_id": caption_id,
                "title": f"{campaign_slug} {caption_id}",
                "study_role": study_role,
                "scientific_claim": claim,
                "companion_table_id": comp_table,
                "status": status_str,
                "bundle_status": bundle_status.value,
                "level": "CoChem-SCRIBE v1.0",
                "data_sources": "",
                "owner": "SCRIBE-v1",
                "script": "cochem_scribe.plugins.pipeline",
                "date": today_iso,
                "size_bytes": str(size),
                "sha256": digest,
                "campaign_slug": campaign_slug,
                "caption_fields": "{}",
                "notes": "",
            }
        )
        manifest_artifacts.append(
            PublicationArtifactEntry(
                artifact_id=p.stem,
                artifact_type=atype,
                filename=p.name,
                status=status_str,
                size_bytes=size,
                sha256=digest,
                campaign_slug=campaign_slug,
                study_role=study_role,
                scientific_claim=claim,
                companion_table_id=comp_table,
            )
        )
    return ledger_rows, manifest_artifacts


def run_script_pipeline(
    *,
    data_dir: str | Path,
    out_dir: str | Path,
    campaign_slug: str,
    scripts_dir: str | Path,
    pathway: str = "vdw_topos",
    bundle_status: BundleStatus = BundleStatus.AWAITING_HUMAN_VERIFICATION,
) -> dict[str, Any]:
    """Execute discovered modular stage scripts in `scripts_dir` and emit ledger + manifest."""
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    discovered = discover_stage_scripts(scripts_dir)
    if not discovered:
        raise RuntimeError(f"No SCRIBE pipeline scripts discovered in {scripts_dir}")

    creationflags = 0x08000000 if os.name == "nt" else 0
    stage_records: list[dict[str, Any]] = []
    all_passed = True

    for stage_name, script_path in discovered:
        t0 = time.monotonic()
        cmd = [
            sys.executable,
            str(script_path),
            "--data-dir",
            str(data_dir),
            "--out-dir",
            str(out_root),
            "--campaign-slug",
            campaign_slug,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, creationflags=creationflags)
        elapsed_s = round(time.monotonic() - t0, 3)
        ok = proc.returncode == 0
        stage_records.append(
            {
                "stage": stage_name,
                "script": script_path.name,
                "returncode": proc.returncode,
                "status": "PASS" if ok else "FAIL",
                "elapsed_seconds": elapsed_s,
                "stdout": proc.stdout.strip(),
                "stderr": proc.stderr.strip(),
            }
        )
        if not ok:
            all_passed = False
            break

    ledger_rows, manifest_artifacts = _collect_ledger_and_manifest_artifacts(
        out_root,
        campaign_slug=campaign_slug,
        all_passed=all_passed,
        bundle_status=bundle_status,
    )
    ledger_path = write_atomic_ledger(out_root / "figure_ledger.csv", ledger_rows, enforce_narrative=True)

    ver_summary: dict[str, Any] = {}
    for vpath in sorted(out_root.glob("*verification_report.json")):
        vdata = json.loads(vpath.read_text(encoding="utf-8"))
        ver_summary[vpath.name] = vdata.get("summary", {})
        if not vdata.get("overall_passed", False):
            all_passed = False

    manifest = PublicationPackageManifest(
        schema=PUBLICATION_PACKAGE_SCHEMA,
        campaign_slug=campaign_slug,
        pathway=resolve_pathway(pathway).pathway_id,
        bundle_status=bundle_status,
        overall_status="PASS" if all_passed else "FAIL",
        overall_passed=all_passed,
        stages=stage_records,
        verification_summary=ver_summary,
        figure_ledger={
            "filename": ledger_path.name,
            "sha256": sha256_file(ledger_path),
            "row_count": len(ledger_rows),
        },
        artifacts=manifest_artifacts,
    )
    write_publication_manifest(manifest, out_root / "publication-manifest.json")
    return manifest.to_manifest_dict()


def run_scribe_pipeline(
    *,
    data_dir: str | Path,
    out_dir: str | Path,
    campaign_slug: str | None = None,
    pathway: str = "vdw_topos",
    tables: Sequence[str] | None = None,
    compile_pdf: bool = True,
    with_manuscript_starters: bool = False,
    scripts_dir: str | Path | None = None,
    bundle_status: BundleStatus = BundleStatus.AWAITING_HUMAN_VERIFICATION,
    pdflatex_bin: str | Path | None = None,
) -> dict[str, Any]:
    """Run the 4-layer CoChem-SCRIBE v1.0 pipeline and emit ledger + `cochem-publication-package/1` manifest."""
    plugin = resolve_pathway(pathway)
    slug = campaign_slug or plugin.default_campaign_slug

    if scripts_dir is not None:
        return run_script_pipeline(
            data_dir=data_dir,
            out_dir=out_dir,
            campaign_slug=slug,
            scripts_dir=scripts_dir,
            pathway=plugin.pathway_id,
            bundle_status=bundle_status,
        )

    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    stage_records: list[dict[str, Any]] = []
    all_passed = True

    # Layer 1 & Layer 3b/3c: Verified table extraction + 6-format booktabs export
    t0 = time.monotonic()
    try:
        if plugin.pathway_id == "vdw_topos":
            selected_tids = tuple(tables) if tables is not None else ("T1A", "T2A", "T3")
            exported = export_vdw_tables(
                data_dir,
                out_root,
                slug,
                table_ids=selected_tids,
                compile_pdf=compile_pdf,
                pdflatex_bin=pdflatex_bin,
            )
            stage_records.append(
                {
                    "stage": "tables_6format_export",
                    "pathway": plugin.pathway_id,
                    "tables": [r.table_id for r in exported],
                    "status": "PASS",
                    "elapsed_seconds": round(time.monotonic() - t0, 3),
                }
            )
        elif plugin.pathway_id == "rotational_torq":
            selected_tids = tuple(tables) if tables is not None else ("Table1_master", "Table3_challenge2")
            exported = export_l1_l7_tables(
                data_dir,
                out_root,
                slug,
                table_ids=selected_tids,
                compile_pdf=compile_pdf,
                pdflatex_bin=pdflatex_bin,
            )
            stage_records.append(
                {
                    "stage": "tables_6format_export",
                    "pathway": plugin.pathway_id,
                    "tables": [r.table_id for r in exported],
                    "status": "PASS",
                    "elapsed_seconds": round(time.monotonic() - t0, 3),
                }
            )
        else:
            stage_records.append(
                {
                    "stage": "tables_6format_export",
                    "pathway": plugin.pathway_id,
                    "tables": [],
                    "status": "PASS",
                    "note": f"Pathway {plugin.pathway_id!r} plugin registered; no built-in table dataset invoked.",
                    "elapsed_seconds": round(time.monotonic() - t0, 3),
                }
            )
    except Exception as exc:
        all_passed = False
        stage_records.append(
            {
                "stage": "tables_6format_export",
                "pathway": plugin.pathway_id,
                "status": "FAIL",
                "error": str(exc),
                "elapsed_seconds": round(time.monotonic() - t0, 3),
            }
        )

    # Dynamic discovery probe for `cochem_scribe.figures` (W1-T04 plugin hook)
    discovered_figs = discover_figure_archetypes()
    stage_records.append(
        {
            "stage": "figures_plugin_discovery",
            "pathway": plugin.pathway_id,
            "figures_plugin_loaded": len(discovered_figs) > 0,
            "discovered_archetypes": sorted(discovered_figs.keys()),
            "status": "PASS",
        }
    )

    # Optional manuscript starter generation
    if with_manuscript_starters and all_passed:
        t_ms = time.monotonic()
        ms_receipt = build_manuscript_starters(
            out_root,
            campaign_slug=slug,
            pathway=plugin.pathway_id,
            tables_datasource_path=out_root / "tables_datasource.json",
            l1_l7_datasource_path=out_root / "l1_l7_datasource.json",
        )
        stage_records.append(
            {
                "stage": "manuscript_starters",
                "pathway": plugin.pathway_id,
                "citation_backend": ms_receipt["citations"]["backend"],
                "cite_keys": ms_receipt["citations"]["cite_keys"],
                "status": "PASS",
                "elapsed_seconds": round(time.monotonic() - t_ms, 3),
            }
        )

    ledger_rows, manifest_artifacts = _collect_ledger_and_manifest_artifacts(
        out_root,
        campaign_slug=slug,
        all_passed=all_passed,
        bundle_status=bundle_status,
    )
    ledger_path = write_atomic_ledger(out_root / "figure_ledger.csv", ledger_rows, enforce_narrative=True)

    ver_summary: dict[str, Any] = {}
    for vpath in sorted(out_root.glob("*verification_report.json")):
        vdata = json.loads(vpath.read_text(encoding="utf-8"))
        ver_summary[vpath.name] = vdata.get("summary", {})
        if not vdata.get("overall_passed", False):
            all_passed = False

    manifest = PublicationPackageManifest(
        schema=PUBLICATION_PACKAGE_SCHEMA,
        campaign_slug=slug,
        pathway=plugin.pathway_id,
        bundle_status=bundle_status,
        overall_status="PASS" if all_passed else "FAIL",
        overall_passed=all_passed,
        stages=stage_records,
        verification_summary=ver_summary,
        figure_ledger={
            "filename": ledger_path.name,
            "sha256": sha256_file(ledger_path),
            "row_count": len(ledger_rows),
        },
        artifacts=manifest_artifacts,
    )
    write_publication_manifest(manifest, out_root / "publication-manifest.json")
    return manifest.to_manifest_dict()


__all__ = [
    "discover_stage_scripts",
    "run_scribe_pipeline",
    "run_script_pipeline",
]
