#!/usr/bin/env python3
"""Layer 2: Panel (b) Completed-Complex % B0 Signed Accuracy.

Plots ALL 6 real completed complexes (including HCOOH-NH3 where B0 constants
are completed even while hold-out lines are pending) instead of blanking out.
"""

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
    """Render Panel (b) Completed-Complex % B0 Signed Accuracy onto an Axes."""
    style_axes(ax, grid_axis="x")

    complexes = datasource["complexes"]
    n = len(complexes)
    y_pos = np.arange(n, dtype=float)

    ax.axvspan(-0.5, 0.5, color="#EBFBEE", alpha=0.85, zorder=0, label="±0.5% ORACLE Band")
    ax.axvline(0.0, color="#2B8A3E", linestyle="-", linewidth=1.0, zorder=1)
    ax.axvline(-0.5, color="#B2182B", linestyle="--", linewidth=0.85, alpha=0.75, zorder=1)
    ax.axvline(0.5, color="#2B8A3E", linestyle="--", linewidth=0.75, alpha=0.65, zorder=1)

    tier_styles = [
        ("L1", "o", 6.5, -0.22, "L1: ωB97X-V $B_e$"),
        ("L2", "s", 6.5, -0.07, "L2: +GPU VPT2"),
        ("L3", "D", 6.8, +0.08, "L3: +Specialist"),
        ("L4", "X", 7.8, +0.22, "L4/L5: revDSD* (FLAGGED)"),
    ]

    for row_idx, comp in enumerate(complexes):
        yc = y_pos[row_idx]
        ax.axhline(yc, color="#E9ECEF", linewidth=0.8, zorder=0)

        db_l1 = comp["levels"]["L1"].get("dB_pct")
        db_l3 = comp["levels"]["L3"].get("dB_pct")
        if db_l1 is not None and db_l3 is not None:
            ax.plot([db_l1, db_l3], [yc - 0.07, yc - 0.07], color="#ADB5BD", lw=1.1, zorder=2)

        for lv, marker, ms, dy, lbl in tier_styles:
            lv_data = comp["levels"][lv]
            db_val = lv_data.get("dB_pct")
            if db_val is None:
                continue
            flagged = bool(lv_data.get("audit_flagged", False))
            color = PALETTE["flagged"] if flagged else PALETTE[lv]
            edge = "#FFFFFF" if flagged else "#212529"
            ax.plot(
                db_val,
                yc + dy,
                marker=marker,
                markersize=ms,
                color=color,
                markeredgecolor=edge,
                markeredgewidth=0.8,
                linestyle="None",
                label=lbl if row_idx == 0 else None,
                zorder=5 if flagged else 4,
            )

        if db_l3 is not None:
            offset_x = 0.16 if db_l3 >= 0 else -0.16
            ha = "left" if db_l3 >= 0 else "right"
            ax.text(
                db_l3 + offset_x,
                yc + 0.11,
                f"L3: {db_l3:+.2f}%",
                fontsize=7.0,
                fontweight="bold",
                color=PALETTE["L3"],
                va="center",
                ha=ha,
                zorder=6,
            )
        if comp["complex_id"] == "hcooh_cbu":
            db_l2 = comp["levels"]["L2"].get("dB_pct")
            if db_l2 is not None:
                ax.annotate(
                    f"L2: {db_l2:+.2f}%\n(VPT2 blow-up)",
                    xy=(db_l2, yc - 0.07),
                    xytext=(-3.85, yc + 0.55),
                    fontsize=7.0,
                    fontweight="bold",
                    color="#B2182B",
                    va="center",
                    ha="center",
                    bbox={"boxstyle": "round,pad=0.20", "facecolor": "#FFF5F5", "edgecolor": "#B2182B", "lw": 0.75},
                    arrowprops={"arrowstyle": "->", "color": "#B2182B", "lw": 0.9},
                    zorder=6,
                )
        if comp["complex_id"] == "fm_co2_iso1":
            db_l4 = comp["levels"]["L4"].get("dB_pct")
            if db_l4 is not None:
                ax.annotate(
                    f"L4/L5: {db_l4:+.2f}%\n(Regression)",
                    xy=(db_l4, yc + 0.22),
                    xytext=(-3.45, yc + 0.18),
                    fontsize=7.0,
                    fontweight="bold",
                    color=PALETTE["flagged"],
                    va="center",
                    ha="center",
                    bbox={"boxstyle": "round,pad=0.20", "facecolor": "#FFF5F5", "edgecolor": PALETTE["flagged"], "lw": 0.75},
                    arrowprops={"arrowstyle": "->", "color": PALETTE["flagged"], "lw": 0.9},
                    zorder=6,
                )

    ax.set_yticks(y_pos)
    ax.set_yticklabels([c["plain_name"] for c in complexes], fontsize=8.1, fontweight="bold")
    ax.invert_yaxis()
    ax.set_ylim(5.55, -0.55)
    ax.set_xlim(-6.1, 3.6)
    ax.set_xlabel(r"Signed Rotational Constant Error $\Delta B_0 / B_0^{\mathrm{exp}}$ (%)")
    ax.set_title("(b) Completed-Complex % $B_0$ Accuracy (All 6 Complexes)", loc="left", pad=10)
    # Place legend cleanly in empty mid-left space (y=1.6..3.4, x=-6..-1.5)
    ax.legend(loc="center left", bbox_to_anchor=(0.01, 0.54), fontsize=7.0, frameon=True, ncol=1)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Standalone render of Fig 1 Panel (b)")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--campaign-slug", type=str, default="l1_l7_pure_abinitio")
    args = parser.parse_args(argv)

    apply_pubstyle()
    ds = json.loads((args.out_dir / "l1_l7_datasource.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(7.8, 4.3))
    draw_panel(ax, ds)
    fig.tight_layout()
    out_png = args.out_dir / "panel_l1l7_fig1_b_b0_acc.png"
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[panel_l1l7_fig1_b_b0_acc] Wrote {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
