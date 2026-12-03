#!/usr/bin/env python3
"""Layer 2: Panel (c) Band-Resolved Hold-Out RMSD (All, Intrastate, Interstate)
with explicit L4-L7 Q slots & Reserved Target slots (DEC-04).
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch, Rectangle

from .pubstyle_l1_l7 import LEVEL_ORDER, LEVEL_SHORT_LABELS, PALETTE, apply_pubstyle, style_axes


def draw_panel(ax: plt.Axes, datasource: dict[str, Any]) -> None:
    """Render Panel (c) Band-Resolved Hold-Out RMSD with L4-L7 Q & Reserved slots."""
    style_axes(ax, grid_axis="y")

    bands = datasource["challenge2_hcooh_cbu_bands"]
    groups = [
        {"key": "all_rmsd_MHz", "label": "All Lines\n(n = 84)", "kind": "band"},
        {"key": "intrastate_rmsd_MHz", "label": "Intrastate\n0⁺/0⁻ (n = 78)", "kind": "band"},
        {"key": "interstate_rmsd_MHz", "label": "Interstate\n0⁺↔0⁻ (n = 6)", "kind": "band"},
        {"key": "reserved", "label": "Reserved Target\n(Challenge 2 Q)", "kind": "reserved"},
    ]

    n_groups = len(groups)
    n_levels = len(LEVEL_ORDER)
    centers = np.arange(n_groups, dtype=float)
    bar_w = 0.105
    offsets = (np.arange(n_levels) - (n_levels - 1) / 2.0) * bar_w

    y_floor = 50.0
    y_top = 4200.0
    ax.set_yscale("log")
    ax.set_ylim(y_floor, y_top)
    ax.set_xlim(-0.55, n_groups - 0.45)

    for g_idx, grp in enumerate(groups):
        cx = centers[g_idx]
        if grp["kind"] == "reserved":
            rect = Rectangle(
                (cx - 0.36, y_floor * 1.15),
                0.72,
                520.0,
                facecolor=PALETTE["pending_bg"],
                edgecolor=PALETTE["pending_edge"],
                linestyle="--",
                linewidth=1.1,
                hatch="///",
                zorder=2,
            )
            ax.add_patch(rect)
            ax.text(
                cx,
                215.0,
                "RESERVED\nTARGET\n(L1–L7 Q)",
                ha="center",
                va="center",
                fontsize=7.4,
                fontweight="bold",
                color=PALETTE["muted"],
                bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=PALETTE["pending_edge"], lw=0.75),
                zorder=4,
            )
            continue

        key = grp["key"]
        for l_idx, lv in enumerate(LEVEL_ORDER):
            bx = cx + offsets[l_idx]
            val = bands[lv].get(key)
            if val is None:
                q_rect = Rectangle(
                    (bx - bar_w * 0.44, y_floor * 1.06),
                    bar_w * 0.88,
                    42.0,
                    facecolor=PALETTE["pending_bg"],
                    edgecolor=PALETTE["pending_edge"],
                    linewidth=0.75,
                    linestyle=":",
                    zorder=2,
                )
                ax.add_patch(q_rect)
                ax.text(
                    bx,
                    y_floor * 1.44,
                    "Q",
                    ha="center",
                    va="center",
                    fontsize=6.5,
                    fontweight="bold",
                    color=PALETTE["muted"],
                    zorder=3,
                )
            else:
                color = PALETTE["flagged"] if lv == "L2" else PALETTE[lv]
                ax.bar(
                    bx,
                    val,
                    width=bar_w * 0.88,
                    color=color,
                    edgecolor="#212529",
                    linewidth=0.8,
                    zorder=3,
                )
                ax.text(
                    bx,
                    val * 1.09,
                    f"{val:.0f}",
                    ha="center",
                    va="bottom",
                    fontsize=6.8,
                    fontweight="bold",
                    color=PALETTE["flagged"] if lv == "L2" else PALETTE["slate"],
                    rotation=90,
                    zorder=5,
                )

    ax.axvline(2.5, color="#ADB5BD", linestyle=":", linewidth=1.0, zorder=1)
    ax.set_xticks(centers)
    ax.set_xticklabels([g["label"] for g in groups], fontsize=8.0, fontweight="bold")
    ax.set_ylabel("Band-Resolved Hold-Out RMSD (MHz, log scale)")
    ax.set_title("(c) Band-Resolved RMSD & Queued L4–L7 / Reserved Slots", loc="left", pad=10)

    handles = [
        Patch(facecolor=PALETTE["L1"], edgecolor="#212529", lw=0.7, label=LEVEL_SHORT_LABELS["L1"]),
        Patch(facecolor=PALETTE["flagged"], edgecolor="#212529", lw=0.7, label="L2: +VPT2 (Blow-up)"),
        Patch(facecolor=PALETTE["L3"], edgecolor="#212529", lw=0.7, label="L3: +1D-DVR & LAM"),
        Patch(facecolor=PALETTE["pending_bg"], edgecolor=PALETTE["pending_edge"], linestyle=":", lw=0.8, label="L4–L7 [Q] Queued"),
    ]
    ax.legend(handles=handles, loc="upper right", fontsize=6.9, frameon=True, ncol=2)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Standalone render of Fig 3 Panel (c)")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--campaign-slug", type=str, default="l1_l7_pure_abinitio")
    args = parser.parse_args(argv)

    apply_pubstyle()
    ds = json.loads((args.out_dir / "l1_l7_datasource.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(6.8, 4.8))
    draw_panel(ax, ds)
    fig.tight_layout()
    out_png = args.out_dir / "panel_l1l7_fig3_c_bands.png"
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[panel_l1l7_fig3_c_bands] Wrote {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
