#!/usr/bin/env python3
"""
Layer 3 Assembler for Figure F3C: Angle-vs-Angle PES (theta_COM vs phi_COM)
of HCOOH···H2S.

Preserves the EXACT 3-window (a), (b), (c) 2x2 gridspec layout of approved
hcooh-hsh_F3_modular.png (7.0 in x 6.45 in, 300 DPI -> 2100 x 1935 px):
  - (a) Top-left: 2D Angle-vs-Angle PES map (theta_COM vs phi_COM + colorbar)
  - (b) Top-right: 3D PES surface (projection='3d') over (theta_COM, phi_COM, E_rel)
  - (c) Bottom full-width: 1D inter-isomer angular valley & TS saddle profile
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt

from .._common import BundleState, pubstyle as ps, stamp_bundle_footer, write_figure_manifest
from . import panel_f3c_a_2d_angles
from . import panel_f3c_b_3d_angles
from . import panel_f3c_c_valley_ts

FIGSIZE_IN = (7.0, 6.45)
GRIDSPEC_KW: dict[str, Any] = {
    "nrows": 2,
    "ncols": 2,
    "height_ratios": [1.22, 0.88],
    "width_ratios": [1.08, 1.02],
    "left": 0.07,
    "right": 0.92,
    "top": 0.94,
    "bottom": 0.075,
    "hspace": 0.40,
    "wspace": 0.14,
}


def build_f3c_figure(data: dict[str, Any]) -> tuple[plt.Figure, dict[str, Any]]:
    """Build and return the 3-panel Figure F3C object and axes metadata."""
    ps.use()
    fig = plt.figure(figsize=FIGSIZE_IN)
    gs = fig.add_gridspec(**GRIDSPEC_KW)

    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1], projection="3d")
    ax_c = fig.add_subplot(gs[1, :])

    info_a = panel_f3c_a_2d_angles.render_panel(ax_a, data, add_colorbar=True)
    info_b = panel_f3c_b_3d_angles.render_panel(ax_b, data)
    info_c = panel_f3c_c_valley_ts.render_panel(ax_c, data)

    meta = {
        "ax_a": ax_a,
        "ax_b": ax_b,
        "ax_c": ax_c,
        "info_a": info_a,
        "info_b": info_b,
        "info_c": info_c,
    }
    return fig, meta


def assemble_f3c(
    datasource_path: Path,
    out_dir: Path,
    *,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[Path, Path]:
    datasource_path = Path(datasource_path)
    out_dir = Path(out_dir)
    data = json.loads(datasource_path.read_text(encoding="utf-8"))
    fig, _ = build_f3c_figure(data)
    stamp_bundle_footer(fig, bundle_state, "F3C")
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path, png_path = ps.save(
        fig,
        out_dir / "hcooh-hsh_F3C_theta_phi_modular",
        dpi=300,
        tight=False,
        close=True,
    )
    write_figure_manifest(
        out_dir,
        archetype_id="F3C",
        pathway_id="vdw_topos",
        companion_table_id="T1A",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=datasource_path,
        bundle_state=bundle_state,
    )
    return pdf_path, png_path


def main() -> int:
    ap = argparse.ArgumentParser(description="Layer 3 assembler for Figure F3C (Angle vs. Angle).")
    ap.add_argument("--datasource", type=Path, help="Path to f3c_angles_datasource.json.")
    ap.add_argument("--f3-suite", type=Path, help="Optional: run Layer 1 first if datasource missing.")
    ap.add_argument("--dense-angle-grid", type=Path, default=None, help="Optional dense angle grid.")
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()

    ds = args.datasource or (args.out_dir / "f3c_angles_datasource.json")
    if not ds.is_file() and args.f3_suite is not None:
        from . import verify_and_extract_f3c_angles
        verify_and_extract_f3c_angles.verify_and_extract_f3c_angles(
            args.f3_suite, ds, args.dense_angle_grid
        )
    assemble_f3c(ds, args.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
