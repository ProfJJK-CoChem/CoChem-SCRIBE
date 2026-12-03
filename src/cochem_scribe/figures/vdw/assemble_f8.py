#!/usr/bin/env python3
"""
Layer 3 Assembler for Figure F8: Pre-Publication Stage-2 Simulated 2 K CP-FTMW Spectra.

Composes panel_f8_a_spectra and panel_f8_b_quadrupole (with dedicated footer strip)
into hcooh-hsh_F8_modular.png (300 DPI, 7.0 in wide) and hcooh-hsh_F8_modular.pdf.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt

from .._common import BundleState, pubstyle as ps, stamp_bundle_footer, write_figure_manifest
from . import panel_f8_a_spectra
from . import panel_f8_b_quadrupole


PRE_PUBLICATION_TAG = "PRE_PUBLICATION_PRE_SPECTRA"


def assemble_f8(
    datasource_path: Path,
    out_dir: Path,
    *,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[Path, Path]:
    ps.use()
    datasource_path = Path(datasource_path)
    out_dir = Path(out_dir)
    data = json.loads(datasource_path.read_text(encoding="utf-8"))

    fig = plt.figure(figsize=(ps.DOUBLE_COLUMN_IN, 4.15))
    # Outer grid: top row for main panels (a) & (b), bottom row for dedicated footer strip
    gs = fig.add_gridspec(
        2, 2,
        height_ratios=[4.3, 0.95],
        width_ratios=[1.48, 1.0],
        left=0.04, right=0.98, top=0.88, bottom=0.03,
        hspace=0.34, wspace=0.25,
    )

    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_footer = fig.add_subplot(gs[1, :])

    info_a = panel_f8_a_spectra.render_panel(ax_a, data)
    panel_f8_b_quadrupole.render_panel(ax_b, ax_footer, data)

    stamp_bundle_footer(fig, bundle_state, "F8")
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path, png_path = ps.save(fig, out_dir / "hcooh-hsh_F8_modular", dpi=300, tight=False, close=True)
    write_figure_manifest(
        out_dir,
        archetype_id="F8",
        pathway_id="vdw_topos",
        companion_table_id="T2A",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=datasource_path,
        bundle_state=bundle_state,
        extra={
            "publication_stage_tag": PRE_PUBLICATION_TAG,
            "stage_tag_rendered": info_a.get("stage_tag"),
        },
    )
    return pdf_path, png_path


def main() -> int:
    ap = argparse.ArgumentParser(description="Layer 3 assembler for Figure F8.")
    ap.add_argument("--data-dir", type=Path, help="Optional: run Layer 1 first if datasource missing.")
    ap.add_argument("--datasource", type=Path, help="Path to f3_f8_datasource.json.")
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()

    ds = args.datasource or (args.out_dir / "f3_f8_datasource.json")
    if not ds.is_file() and args.data_dir is not None:
        from . import verify_and_extract_f3_f8
        ds = verify_and_extract_f3_f8.extract_all(args.data_dir, args.out_dir)
    assemble_f8(ds, args.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
