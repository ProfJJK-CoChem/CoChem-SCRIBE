#!/usr/bin/env python3
"""
Layer 2 Panel F5(b) v2: Multiwfn 2D IGMH Fingerprint (dg_inter vs sign(lambda2)*rho)
Polished per W2-AUDIT:
  - Clean ACS journal title: "(b) 2D IGMH Fingerprint"
  - Relocated dg^inter = 0.0042 label to clean open white space on the left
    (sign(lambda2)*rho = -0.038, compact 2-line pill) so it never touches the blue scatter points.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
import numpy as np

COLOR_HBOND = "#0072B2"
COLOR_VDW = "#009E73"
COLOR_STERIC = "#D55E00"
COLOR_HBOND_DARK = "#004B7A"
COLOR_VDW_DARK = "#006B4F"
COLOR_STERIC_DARK = "#9E4400"

UNIFIED_IGMH_CMAP = LinearSegmentedColormap.from_list(
    "okabe_ito_igmh",
    [
        (0.00, "#004B7A"),   # Strong H-bond (-0.032)
        (0.26, "#0072B2"),   # 1 deg H-bond spike (-0.019)
        (0.42, "#56B4E9"),   # Transition
        (0.56, "#009E73"),   # 2 deg vdW / S-H...O=C (-0.004 to -0.010)
        (0.74, "#E69F00"),   # Weak repulsive (+0.005)
        (1.00, "#D55E00"),   # Ring steric RCP (+0.018)
    ],
)


def _load_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle
    return load_pubstyle()


def draw(ax: plt.Axes, datasource: dict[str, Any], data_dir: Path | None = None) -> None:
    """Render polished Panel F5(b) onto the provided Axes."""
    sc_data = datasource["igmh_2d_scatter"]
    x_sc = np.asarray(sc_data["sign_lambda2_rho"], dtype=float)
    y_sc = np.asarray(sc_data["dg_inter"], dtype=float)
    iso_dg = float(sc_data["isosurface_dg_inter"])

    norm = Normalize(vmin=-0.032, vmax=0.018)
    ax.scatter(
        x_sc,
        y_sc,
        c=x_sc,
        cmap=UNIFIED_IGMH_CMAP,
        norm=norm,
        s=2.0,
        alpha=0.72,
        linewidths=0.0,
        rasterized=True,
        zorder=3,
    )

    ax.axhline(iso_dg, color="#1E293B", ls="--", lw=0.85, zorder=4)
    ax.axvline(0.0, color="0.50", ls=":", lw=0.75, zorder=2)

    # Place dg^inter = 0.0042 cleanly in open white space on the left (x = -0.038)
    ax.text(
        -0.038,
        iso_dg + 0.0014,
        "$\\delta g^\\mathrm{inter}$\n$= 0.0042$",
        fontsize=5.3,
        color="#1E293B",
        ha="left",
        va="bottom",
        linespacing=1.05,
        bbox=dict(boxstyle="round,pad=0.10", fc="white", ec="none", alpha=0.90),
        zorder=5,
    )

    # 3 unified-color callout boxes in upper white space
    ax.annotate(
        "1° H-bond\nspike",
        xy=(-0.0190, 0.0295),
        xytext=(-0.0395, 0.0445),
        ha="left",
        va="top",
        fontsize=5.8,
        fontweight="bold",
        color=COLOR_HBOND_DARK,
        bbox=dict(boxstyle="round,pad=0.16", fc="#F2F8FD", ec=COLOR_HBOND, lw=0.75, alpha=0.95),
        arrowprops=dict(arrowstyle="-|>,head_length=0.4,head_width=0.22", color=COLOR_HBOND, lw=0.95),
    )

    ax.annotate(
        "2° vdW /\nS\u2013H$\\cdots$O=C",
        xy=(-0.0097, 0.0168),
        xytext=(-0.0125, 0.0355),
        ha="center",
        va="top",
        fontsize=5.7,
        fontweight="bold",
        color=COLOR_VDW_DARK,
        bbox=dict(boxstyle="round,pad=0.16", fc="#F2FBF7", ec=COLOR_VDW, lw=0.75, alpha=0.95),
        arrowprops=dict(arrowstyle="-|>,head_length=0.4,head_width=0.22", color=COLOR_VDW, lw=0.95),
    )

    ax.annotate(
        "Ring steric\nRCP $(3,+1)$",
        xy=(0.0095, 0.0155),
        xytext=(0.0130, 0.0315),
        ha="center",
        va="top",
        fontsize=5.7,
        fontweight="bold",
        color=COLOR_STERIC_DARK,
        bbox=dict(boxstyle="round,pad=0.16", fc="#FFF7F2", ec=COLOR_STERIC, lw=0.75, alpha=0.95),
        arrowprops=dict(arrowstyle="-|>,head_length=0.4,head_width=0.22", color=COLOR_STERIC, lw=0.95),
    )

    ax.set_xlim(-0.042, 0.025)
    ax.set_ylim(0.0, 0.052)
    ax.set_xticks([-0.04, -0.02, 0.00, 0.02])
    ax.set_yticks([0.00, 0.01, 0.02, 0.03, 0.04, 0.05])
    ax.set_xlabel(r"$\mathrm{sign}(\lambda_2)\rho$ (a.u.)", fontsize=7.4)
    ax.set_ylabel(r"Multiwfn $\delta g^\mathrm{inter}$ (a.u.)", fontsize=7.4)
    ax.set_title("(b) 2D IGMH Fingerprint", fontsize=8.4, fontweight="bold", pad=6)
    ax.grid(True, color="0.90", lw=0.4, ls=":", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="both", labelsize=6.6)


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone preview for Panel F5(b) v2.")
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()

    ps = _load_pubstyle(args.data_dir)
    ps.use()
    ds = json.loads((args.out_dir / "f4_f5_datasource.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(2.1, 3.6))
    draw(ax, ds, args.data_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out_dir / "panel_f5_b_igmh2d.png", dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print("OK panel_f5_b_igmh2d.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
