#!/usr/bin/env python3
"""
Layer 3 Assembler: assemble_f7.py
Assembles Figure F7 (Dual-Log Cost-Accuracy Pareto vs. DLPNO-CCSD(T1)/CBS +
Measured-Only Campaign Wall-Times parsed from genuine solver logs and runtime receipts).
Emits hcooh-hsh_F7_modular.png (300 DPI, 7.0 in wide) and hcooh-hsh_F7_modular.pdf.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt

from .._common import BundleState, stamp_bundle_footer, write_figure_manifest
from . import panel_f7_a_pareto, panel_f7_b_walltime
from .verify_and_extract_f6_f7 import DATASOURCE_FILENAME, extract_f6_f7_datasource

OUT_BASENAME = "hcooh-hsh_F7_modular"


def _import_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle

    return load_pubstyle()


def assemble_f7(
    data_dir: Path | None,
    out_dir: Path,
    datasource_path: Path | None = None,
    close: bool = True,
    *,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
    walltime_manifest: Path | Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble and save Figure F7 (7.0 in x 4.15 in, 300 DPI)."""
    ps = _import_pubstyle(data_dir)
    ps.use()

    out_dir = Path(out_dir)
    ds_path = datasource_path or (out_dir / DATASOURCE_FILENAME)
    if not ds_path.is_file():
        if data_dir is None:
            raise FileNotFoundError(f"Datasource not found: {ds_path}")
        datasource = extract_f6_f7_datasource(
            data_dir, out_dir, walltime_manifest=walltime_manifest
        )
    else:
        datasource = json.loads(ds_path.read_text(encoding="utf-8"))

    fig, (ax_a, ax_b) = plt.subplots(
        1,
        2,
        figsize=(ps.DOUBLE_COLUMN_IN, 4.15),
        gridspec_kw={"width_ratios": [1.35, 1.0], "wspace": 0.44},
    )
    fig.subplots_adjust(left=0.085, right=0.985, top=0.905, bottom=0.135)

    res_a = panel_f7_a_pareto.draw_panel(ax_a, datasource, ps)
    res_b = panel_f7_b_walltime.draw_panel(ax_b, datasource, ps)

    state = stamp_bundle_footer(fig, bundle_state, "F7")
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path, png_path = ps.save(fig, out_dir / OUT_BASENAME, dpi=ps.DPI, tight=False, close=close)
    manifest_path = write_figure_manifest(
        out_dir,
        archetype_id="F7",
        pathway_id="vdw_topos",
        companion_table_id="T_STAT",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=ds_path if ds_path.is_file() else None,
        bundle_state=state,
        extra={
            "measured_walltime_only": True,
            "measured_bars": res_b["count"],
            "pending_bars": res_b["pending_count"],
        },
    )

    return {
        "status": "final",
        "bundle_state": state,
        "manifest": manifest_path,
        "pdf": pdf_path,
        "png": png_path,
        "fig": None if close else fig,
        "panels": {"a": res_a, "b": res_b},
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Layer 3 Assembler: Build hcooh-hsh_F7_modular.png/.pdf."
    )
    parser.add_argument("--data-dir", type=Path, required=True, help="Directory with staged CSVs and pubstyle.py.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for F7 figures.")
    parser.add_argument("--datasource", type=Path, default=None, help="Optional path to f6_f7_datasource.json.")
    parser.add_argument(
        "--walltime-manifest",
        type=Path,
        default=None,
        help="Optional explicit JSON manifest or directory of measured solver wall-time logs.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    res = assemble_f7(
        args.data_dir,
        args.out_dir,
        datasource_path=args.datasource,
        close=True,
        walltime_manifest=args.walltime_manifest,
    )
    print(
        f"OK {res['png'].name} & {res['pdf'].name} "
        f"(measured_bars={res['panels']['b']['count']}, "
        f"pending_bars={res['panels']['b']['pending_count']}, "
        f"pareto={res['panels']['a']['pareto_keys']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
