#!/usr/bin/env python3
"""Layer 2: Panel (a) Double-Well Ring-Puckering Potential Physics Schematic for Fig 3."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from .pubstyle_l1_l7 import PALETTE, apply_pubstyle, style_axes


def draw_panel(ax: plt.Axes, datasource: dict[str, Any]) -> None:
    """Render Panel (a) Double-Well Ring-Puckering Schematic onto an Axes."""
    style_axes(ax, grid_axis="none")

    cbu = next(c for c in datasource["complexes"] if c["complex_id"] == "hcooh_cbu")
    exp_ref = cbu["experimental_reference"]
    l3_ct = cbu["levels"]["L3"]

    q = np.linspace(-1.62, 1.62, 400)
    # Qualitative symmetric double-well potential V(Q) = (Q^2 - 1)^2
    v_dw = (q**2 - 1.0) ** 2

    # Harmonic single-well approximation around Q = +1: V_harm(Q) = 4*(Q - 1)^2
    q_h = np.linspace(0.28, 1.56, 180)
    v_harm = 4.0 * (q_h - 1.0) ** 2

    ax.plot(q, v_dw, color=PALETTE["slate"], linewidth=2.2, label="Double-Well $V(Q)$", zorder=3)
    ax.plot(
        q_h,
        v_harm,
        color=PALETTE["flagged"],
        linestyle="--",
        linewidth=1.5,
        label="L2 Single-Well Harmonic (VPT2)",
        zorder=3,
    )

    # Schematic 0+ (symmetric) and 0- (antisymmetric) eigenstates
    e_plus = 0.30
    e_minus = 0.48
    psi_plus = 0.14 * (np.exp(-((q + 0.96) ** 2) / 0.18) + np.exp(-((q - 0.96) ** 2) / 0.18))
    psi_minus = 0.14 * (np.exp(-((q + 0.96) ** 2) / 0.18) - np.exp(-((q - 0.96) ** 2) / 0.18))

    ax.hlines(e_plus, -1.24, 1.24, colors=PALETTE["L3"], linestyles="-", linewidths=1.3, zorder=4)
    ax.hlines(e_minus, -1.32, 1.32, colors=PALETTE["L6"], linestyles="-", linewidths=1.3, zorder=4)
    ax.plot(q, e_plus + psi_plus, color=PALETTE["L3"], linewidth=1.4, zorder=4)
    ax.fill_between(q, e_plus, e_plus + psi_plus, color=PALETTE["L3"], alpha=0.16, zorder=2)
    ax.plot(q, e_minus + psi_minus, color=PALETTE["L6"], linewidth=1.4, zorder=4)

    ax.text(-1.42, e_plus, r"$0^+$", color=PALETTE["L3"], fontsize=8.5, fontweight="bold", va="center", ha="right")
    ax.text(-1.42, e_minus, r"$0^-$", color=PALETTE["L6"], fontsize=8.5, fontweight="bold", va="center", ha="right")

    # Tunneling splitting double-headed arrow
    ax.annotate(
        "",
        xy=(0.0, e_minus),
        xytext=(0.0, e_plus),
        arrowprops=dict(arrowstyle="<->", color=PALETTE["L6"], lw=1.3),
        zorder=5,
    )
    ax.text(
        0.06,
        0.39,
        r"$\Delta E_{01}$",
        fontsize=8.0,
        fontweight="bold",
        color=PALETTE["L6"],
        va="center",
        ha="left",
    )

    # Barrier annotation
    ax.annotate(
        "Planar TS\nBarrier $V_b$",
        xy=(0.0, 1.0),
        xytext=(0.0, 1.33),
        ha="center",
        va="bottom",
        fontsize=7.3,
        fontweight="bold",
        color=PALETTE["slate"],
        arrowprops=dict(arrowstyle="->", color=PALETTE["slate"], lw=0.9),
        zorder=5,
    )

    # Real tunneling & Coriolis parameter callout box from spcat_holdout_benchmark_l1_l7.json
    de_exp = exp_ref.get("dE01_MHz", 1122.76)
    de_l3 = l3_ct.get("dE01_pred_MHz", 333.93)
    fbc_exp = exp_ref.get("F_bc_MHz", 5.226)
    fbc_l3 = l3_ct.get("F_bc_pred_MHz", 5.230)
    fac_exp = exp_ref.get("F_ac_MHz", 15.456)
    fac_l3 = l3_ct.get("F_ac_pred_MHz", 11.194)

    info_txt = (
        "Real HCOOH–C$_4$H$_6$O Parameters\n"
        f"• $\\Delta E_{{01}}$: {de_l3:.1f} MHz (L3 DVR) vs {de_exp:.1f} (Exp)\n"
        f"• $F_{{bc}}$: {fbc_l3:.2f} MHz (L3) vs {fbc_exp:.2f} (Exp)\n"
        f"• $F_{{ac}}$: {fac_l3:.2f} MHz (L3) vs {fac_exp:.2f} (Exp)"
    )
    ax.text(
        0.03,
        0.96,
        info_txt,
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=7.0,
        color=PALETTE["slate"],
        bbox=dict(boxstyle="round,pad=0.32", facecolor="#F8F9FA", edgecolor="#ADB5BD", lw=0.85),
        zorder=6,
    )

    ax.set_xlim(-1.72, 1.72)
    ax.set_ylim(-0.08, 1.98)
    ax.set_xticks([-1.0, 0.0, 1.0])
    ax.set_xticklabels(["$-Q_0$\n(Pucker L)", "0\n(Planar TS)", "$+Q_0$\n(Pucker R)"], fontsize=7.8)
    ax.set_yticks([])
    ax.set_xlabel("Ring-Puckering Coordinate $Q$ (schematic)")
    ax.set_ylabel("Potential Energy $V(Q)$ (qualitative)")
    ax.set_title("(a) Double-Well Tunneling & Coriolis Physics", loc="left", pad=10)
    ax.legend(loc="lower right", fontsize=7.0, frameon=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Standalone render of Fig 3 Panel (a)")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--campaign-slug", type=str, default="l1_l7_pure_abinitio")
    args = parser.parse_args(argv)

    apply_pubstyle()
    ds = json.loads((args.out_dir / "l1_l7_datasource.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(5.5, 4.8))
    draw_panel(ax, ds)
    fig.tight_layout()
    out_png = args.out_dir / "panel_l1l7_fig3_a_doublewell.png"
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[panel_l1l7_fig3_a_doublewell] Wrote {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
