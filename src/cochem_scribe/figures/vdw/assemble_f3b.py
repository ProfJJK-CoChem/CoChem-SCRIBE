#!/usr/bin/env python3
"""
Layer 3 Assembler for Figure F3B: Distance vs. Out-of-Plane / Elevation COM Angle
(R_COM, phi_COM) of HCOOH...H2S — preserving the exact 3-window (a), (b), (c) 2x2
gridspec layout of hcooh-hsh_F3_modular.png (7.0 in x 6.45 in, 300 DPI).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt

from .._common import BundleState, pubstyle as ps, stamp_bundle_footer, write_figure_manifest
from . import panel_f3b_a_polar
from . import panel_f3b_b_3d
from . import panel_f3b_c_valley


def build_figure(
    data: dict,
    *,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> plt.Figure:
    ps.use()
    fig = plt.figure(figsize=(ps.DOUBLE_COLUMN_IN, 6.45))
    gs = fig.add_gridspec(
        2, 2,
        height_ratios=[1.22, 0.88],
        width_ratios=[1.08, 1.02],
        left=0.07, right=0.92, top=0.94, bottom=0.075,
        hspace=0.40, wspace=0.14,
    )

    ax_a = fig.add_subplot(gs[0, 0], projection="polar")
    ax_b = fig.add_subplot(gs[0, 1], projection="3d")
    ax_c = fig.add_subplot(gs[1, :])

    info_a = panel_f3b_a_polar.render_panel(ax_a, data, add_colorbar=True)
    panel_f3b_b_3d.render_panel(ax_b, data)
    panel_f3b_c_valley.render_panel(ax_c, data)

    fig.canvas.draw()
    info_a["draw_center_diagram"]()
    stamp_bundle_footer(fig, bundle_state, "F3B")
    return fig


def assemble_f3b(
    datasource_path: Path,
    out_dir: Path,
    *,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[Path, Path]:
    datasource_path = Path(datasource_path)
    out_dir = Path(out_dir)
    data = json.loads(datasource_path.read_text(encoding="utf-8"))
    fig = build_figure(data, bundle_state=bundle_state)
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path, png_path = ps.save(
        fig, out_dir / "hcooh-hsh_F3B_R_phi_modular", dpi=300, tight=False, close=True
    )
    write_figure_manifest(
        out_dir,
        archetype_id="F3B",
        pathway_id="vdw_topos",
        companion_table_id="T1A",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=datasource_path,
        bundle_state=bundle_state,
    )
    return pdf_path, png_path


def main() -> int:
    ap = argparse.ArgumentParser(description="Layer 3 assembler for Figure F3B (R_COM, phi_COM).")
    ap.add_argument("--datasource", type=Path, required=True, help="Path to f3_com_datasource.json")
    ap.add_argument("--out-dir", type=Path, required=True, help="Output directory")
    args = ap.parse_args()
    assemble_f3b(args.datasource, args.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
