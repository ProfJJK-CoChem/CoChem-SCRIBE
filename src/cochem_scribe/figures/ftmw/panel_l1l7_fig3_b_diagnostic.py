#!/usr/bin/env python3
"""Layer 2: Panel (b) L1 -> L2 Blow-up (1266.4 MHz) -> L3 Rescue (277.5 MHz) Diagnostic."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from .pubstyle_l1_l7 import PALETTE, apply_pubstyle, style_axes


def draw_panel(ax_top: plt.Axes, ax_bot: plt.Axes, datasource: dict[str, Any]) -> None:
    """Render Panel (b) split diagnostic (top: RMSD trajectory, bottom: % dA/dB/dC)."""
    style_axes(ax_top, grid_axis="y")
    style_axes(ax_bot, grid_axis="y")

    cbu = next(c for c in datasource["complexes"] if c["complex_id"] == "hcooh_cbu")
    tiers = ("L1", "L2", "L3")
    x = np.arange(len(tiers), dtype=float)
    rmsds = [cbu["levels"][t]["rmsd_MHz"] for t in tiers]

    colors = [PALETTE["L1"], PALETTE["flagged"], PALETTE["L3"]]
    ax_top.bar(x, rmsds, width=0.52, color=colors, edgecolor="#212529", linewidth=0.9, zorder=3)
    ax_top.plot(x, rmsds, color=PALETTE["slate"], linewidth=1.4, marker="o", markersize=5.0, linestyle="--", zorder=4)

    for xi, val in zip(x, rmsds):
        ax_top.text(
            xi,
            val + 45.0,
            f"{val:.1f} MHz",
            ha="center",
            va="bottom",
            fontsize=8.0,
            fontweight="bold",
            color=PALETTE["flagged"] if xi == 1 else PALETTE["slate"],
            zorder=5,
        )

    ax_top.annotate(
        "VPT2 Blow-Up\n(+230% vs L1)",
        xy=(1.0, rmsds[1] * 0.72),
        xytext=(0.15, 1140.0),
        ha="center",
        fontsize=7.2,
        fontweight="bold",
        color=PALETTE["flagged"],
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFF5F5", edgecolor=PALETTE["flagged"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=PALETTE["flagged"], lw=1.0),
        zorder=6,
    )
    ax_top.annotate(
        "DVR + LAM Rescue\n(4.56× drop vs L2)",
        xy=(2.0, rmsds[2] + 95.0),
        xytext=(1.88, 920.0),
        ha="center",
        fontsize=7.2,
        fontweight="bold",
        color=PALETTE["L3"],
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#EBFBEE", edgecolor=PALETTE["L3"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=PALETTE["L3"], lw=1.0),
        zorder=6,
    )

    ax_top.set_ylim(0.0, 1520.0)
    ax_top.set_xticks(x)
    ax_top.set_xticklabels(["L1\n($B_e$)", "L2\n(+VPT2)", "L3\n(+DVR/LAM)"], fontsize=8.0, fontweight="bold")
    ax_top.set_ylabel("All-Line RMSD (MHz)")
    ax_top.set_title("(b) L1 → L2 Blow-Up → L3 Rescue Diagnostic (84 Lines)", loc="left", pad=10)

    w = 0.24
    da_vals = [cbu["levels"][t]["dA_pct"] for t in tiers]
    db_vals = [cbu["levels"][t]["dB_pct"] for t in tiers]
    dc_vals = [cbu["levels"][t]["dC_pct"] for t in tiers]

    ax_bot.axhline(0.0, color="#212529", linewidth=0.9, zorder=2)
    ax_bot.bar(x - w, da_vals, width=w * 0.9, color="#4C78A8", edgecolor="#212529", lw=0.6, label=r"$\Delta A_0/A_0$", zorder=3)
    ax_bot.bar(x, db_vals, width=w * 0.9, color="#F58518", edgecolor="#212529", lw=0.6, label=r"$\Delta B_0/B_0$", zorder=3)
    ax_bot.bar(x + w, dc_vals, width=w * 0.9, color="#54A24B", edgecolor="#212529", lw=0.6, label=r"$\Delta C_0/C_0$", zorder=3)

    ax_bot.text(1 - w, da_vals[1] + 0.7, f"+{da_vals[1]:.1f}%", ha="center", va="bottom", fontsize=6.8, fontweight="bold", color="#2B3A4A")
    ax_bot.text(1, db_vals[1] - 0.8, f"{db_vals[1]:.1f}%", ha="center", va="top", fontsize=6.8, fontweight="bold", color="#B2182B")
    ax_bot.text(1 + w, dc_vals[1] - 0.8, f"{dc_vals[1]:.1f}%", ha="center", va="top", fontsize=6.8, fontweight="bold", color="#B2182B")

    ax_bot.set_ylim(-18.5, 14.5)
    ax_bot.set_xticks(x)
    ax_bot.set_xticklabels(["L1", "L2 (Blow-up)", "L3 (Rescued)"], fontsize=8.0, fontweight="bold")
    ax_bot.set_ylabel("Signed Error (%)")
    ax_bot.legend(loc="upper right", fontsize=6.8, ncol=1, frameon=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Standalone render of Fig 3 Panel (b)")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--campaign-slug", type=str, default="l1_l7_pure_abinitio")
    args = parser.parse_args(argv)

    apply_pubstyle()
    ds = json.loads((args.out_dir / "l1_l7_datasource.json").read_text(encoding="utf-8"))
    fig, (ax_top, ax_bot) = plt.subplots(2, 1, figsize=(5.2, 5.2), gridspec_kw={"height_ratios": [1.35, 1.0], "hspace": 0.32})
    draw_panel(ax_top, ax_bot, ds)
    fig.tight_layout()
    out_png = args.out_dir / "panel_l1l7_fig3_b_diagnostic.png"
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[panel_l1l7_fig3_b_diagnostic] Wrote {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
