#!/usr/bin/env python3
"""
Layer 2 Panel F5(c): Corrected DLPNO-CCSD(T1) LED Decomposition
Showing positive Pauli/electronic-preparation repulsion vs. stacked attractive
components (E_elstat, E_CT, E_exch, E_disp, dE_triples) and exact Net E_int diamonds.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np

COLOR_ELSTAT = "#0072B2"    # Okabe-Ito Blue (matches 1 deg H-bond)
COLOR_CT = "#E69F00"        # Okabe-Ito Orange (matches F4 CT/back-donation)
COLOR_EXCH = "#56B4E9"      # Okabe-Ito Sky Blue
COLOR_DISP = "#009E73"      # Okabe-Ito Bluish-Green (matches 2 deg vdW)
COLOR_TRIPLES = "#CC79A7"   # Okabe-Ito Reddish-Purple
COLOR_PAULI = "#D55E00"     # Okabe-Ito Vermillion (matches steric repulsion)


def _load_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle
    return load_pubstyle()


def draw(ax: plt.Axes, datasource: dict[str, Any], data_dir: Path | None = None) -> None:
    """Render Panel F5(c) onto the provided Axes."""
    led_rows = datasource["led_isomers"]
    labels = [r["display_label"] for r in led_rows]
    e_elstat = np.array([float(r["LED_E_elstat_kcal"]) for r in led_rows])
    e_ct = np.array([float(r["LED_E_CT_total_kcal"]) for r in led_rows])
    e_exch = np.array([float(r["LED_E_exch_kcal"]) for r in led_rows])
    e_disp = np.array([float(r["LED_E_disp_total_kcal"]) for r in led_rows])
    de_trip = np.array([float(r["LED_dE_triples_kcal"]) for r in led_rows])
    e_pauli = np.array([float(r["E_pauli_prep_kcal"]) for r in led_rows])
    e_int = np.array([float(r["E_int_total_kcal"]) for r in led_rows])

    x = np.arange(len(labels), dtype=float)
    bar_w = 0.50

    ax.bar(
        x,
        e_pauli,
        width=bar_w,
        color=COLOR_PAULI,
        edgecolor="#1E293B",
        linewidth=0.55,
        hatch="///",
        zorder=3,
    )

    b0 = np.zeros_like(e_elstat)
    ax.bar(x, e_elstat, bottom=b0, width=bar_w, color=COLOR_ELSTAT, edgecolor="#1E293B", lw=0.45, zorder=3)
    b1 = b0 + e_elstat
    ax.bar(x, e_ct, bottom=b1, width=bar_w, color=COLOR_CT, edgecolor="#1E293B", lw=0.45, zorder=3)
    b2 = b1 + e_ct
    ax.bar(x, e_exch, bottom=b2, width=bar_w, color=COLOR_EXCH, edgecolor="#1E293B", lw=0.45, zorder=3)
    b3 = b2 + e_exch
    ax.bar(x, e_disp, bottom=b3, width=bar_w, color=COLOR_DISP, edgecolor="#1E293B", lw=0.45, zorder=3)
    b4 = b3 + e_disp
    ax.bar(x, de_trip, bottom=b4, width=bar_w, color=COLOR_TRIPLES, edgecolor="#1E293B", lw=0.40, zorder=3)

    ax.scatter(
        x,
        e_int,
        marker="D",
        s=28,
        facecolor="white",
        edgecolor="black",
        linewidths=1.05,
        zorder=6,
    )
    for xi, ei in zip(x, e_int):
        ax.text(
            xi,
            ei - 3.6,
            f"{ei:.1f}",
            ha="center",
            va="top",
            fontsize=5.6,
            fontweight="bold",
            color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="#475569", lw=0.45, alpha=0.95),
            zorder=7,
        )

    ax.axhline(0.0, color="black", lw=0.80, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=6.0, fontweight="bold")
    ax.set_xlim(-0.55, len(labels) - 0.45)
    ax.set_ylim(-56.0, 52.0)
    ax.set_yticks([-40, -20, 0, 20, 40])
    ax.set_ylabel("LED Energy (kcal/mol)", fontsize=7.4)
    ax.set_title("(c) Corrected LED\n(Attr. vs. Pauli + Net $E_\\mathrm{int}$)", fontsize=8.0, fontweight="bold", pad=5)
    ax.grid(True, axis="y", color="0.90", lw=0.4, ls=":", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="both", labelsize=6.6)

    handles = [
        Line2D([0], [0], marker="D", ls="none", ms=4.2, mfc="white", mec="black", mew=0.9, label=r"Net $E_\mathrm{int}$"),
        Patch(fc=COLOR_ELSTAT, ec="#1E293B", lw=0.45, label=r"$E_\mathrm{elstat}$"),
        Patch(fc=COLOR_CT, ec="#1E293B", lw=0.45, label=r"$E_\mathrm{CT}$"),
        Patch(fc=COLOR_EXCH, ec="#1E293B", lw=0.45, label=r"$E_\mathrm{exch}$"),
        Patch(fc=COLOR_DISP, ec="#1E293B", lw=0.45, label=r"$E_\mathrm{disp}$"),
        Patch(fc=COLOR_PAULI, ec="#1E293B", lw=0.5, hatch="///", label=r"$E_\mathrm{Pauli}$ (+)"),
    ]
    ax.legend(
        handles=handles,
        loc="lower right",
        ncol=2,
        fontsize=5.1,
        frameon=True,
        framealpha=0.96,
        edgecolor="#CBD5E1",
        handlelength=1.05,
        columnspacing=0.55,
        handletextpad=0.35,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone preview for Panel F5(c).")
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()

    ps = _load_pubstyle(args.data_dir)
    ps.use()
    ds = json.loads((args.out_dir / "f4_f5_datasource.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(2.2, 3.6))
    draw(ax, ds, args.data_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out_dir / "panel_f5_c_led.png", dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print("OK panel_f5_c_led.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
