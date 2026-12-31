#!/usr/bin/env python3
"""Layer 2: Panel (a) Master L1-L7 Hold-Out RMSD preserving PENDING/Reserved slots.

Zero embedded matplotlib table (DEC-03). Preserves HCOOH-NH3, L4-L7 queued slots,
and Reserved 1-2 blind campaign slots (DEC-04).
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
    """Render Panel (a) Master L1-L7 Hold-Out RMSD onto an existing Axes."""
    style_axes(ax, grid_axis="y")

    complexes = datasource["complexes"]
    reserved = datasource["reserved_slots"]
    all_slots: list[dict[str, Any]] = []
    for c in complexes:
        all_slots.append({"kind": "complex", "data": c, "label": c["short_name"]})
    for r in reserved:
        all_slots.append({"kind": "reserved", "data": r, "label": r["label"]})

    n_slots = len(all_slots)
    n_levels = len(LEVEL_ORDER)
    group_centers = np.arange(n_slots, dtype=float)
    bar_w = 0.105
    offsets = (np.arange(n_levels) - (n_levels - 1) / 2.0) * bar_w

    y_floor = 15.0
    y_top = 3600.0
    ax.set_yscale("log")
    ax.set_ylim(y_floor, y_top)
    ax.set_xlim(-0.55, n_slots - 0.45)

    for s_idx, slot in enumerate(all_slots):
        cx = group_centers[s_idx]
        if slot["kind"] == "reserved":
            rect = Rectangle(
                (cx - 0.38, y_floor * 1.18),
                0.76,
                210.0,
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
                68.0,
                "RESERVED\nSLOT\n(L1–L7 Q)",
                ha="center",
                va="center",
                fontsize=7.3,
                fontweight="bold",
                color=PALETTE["muted"],
                bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=PALETTE["pending_edge"], lw=0.7),
                zorder=4,
            )
            continue

        c = slot["data"]
        if c["n_exp_lines"] == 0:
            rect = Rectangle(
                (cx - 0.38, y_floor * 1.18),
                0.76,
                210.0,
                facecolor="#FFF9DB",
                edgecolor="#D9A300",
                linestyle="--",
                linewidth=1.1,
                hatch="...",
                zorder=2,
            )
            ax.add_patch(rect)
            ax.text(
                cx,
                72.0,
                "HOLD-OUT\nPENDING\n(B0 in b)",
                ha="center",
                va="center",
                fontsize=7.2,
                fontweight="bold",
                color="#8A6500",
                bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#D9A300", lw=0.75),
                zorder=4,
            )
            continue

        for l_idx, lv in enumerate(LEVEL_ORDER):
            bx = cx + offsets[l_idx]
            lv_data = c["levels"][lv]
            rmsd = lv_data.get("rmsd_MHz")
            flagged = bool(lv_data.get("audit_flagged", False))

            if rmsd is None:
                q_rect = Rectangle(
                    (bx - bar_w * 0.44, y_floor * 1.05),
                    bar_w * 0.88,
                    12.5,
                    facecolor=PALETTE["pending_bg"],
                    edgecolor=PALETTE["pending_edge"],
                    linewidth=0.7,
                    linestyle=":",
                    zorder=2,
                )
                ax.add_patch(q_rect)
                ax.text(
                    bx,
                    y_floor * 1.42,
                    "Q",
                    ha="center",
                    va="center",
                    fontsize=6.2,
                    fontweight="bold",
                    color=PALETTE["muted"],
                    zorder=3,
                )
            else:
                edge_col = PALETTE["flagged"] if flagged else "#212529"
                lw = 1.45 if flagged else 0.75
                hatch = "///" if flagged else None
                ax.bar(
                    bx,
                    rmsd,
                    width=bar_w * 0.88,
                    bottom=0.0,
                    color=PALETTE[lv],
                    edgecolor=edge_col,
                    linewidth=lw,
                    hatch=hatch,
                    zorder=3,
                )
                lbl = f"{rmsd:.0f}" if rmsd >= 100 else f"{rmsd:.1f}"
                if flagged:
                    lbl = f"{lbl}!"
                ax.text(
                    bx,
                    rmsd * 1.10,
                    lbl,
                    ha="center",
                    va="bottom",
                    fontsize=6.6,
                    fontweight="bold" if (flagged or lv in ("L2", "L3")) else "normal",
                    color=PALETTE["flagged"] if flagged else PALETTE["slate"],
                    rotation=90 if rmsd < 900 else 0,
                    zorder=5,
                )

    cbu_x = group_centers[4]
    ax.annotate(
        "L2 VPT2 blow-up\n(1266 MHz)",
        xy=(cbu_x + offsets[1], 1266.4),
        xytext=(cbu_x - 0.85, 1950.0),
        fontsize=7.3,
        fontweight="bold",
        color="#B2182B",
        ha="center",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFF5F5", edgecolor="#B2182B", lw=0.8),
        arrowprops=dict(arrowstyle="->", color="#B2182B", lw=1.0, connectionstyle="arc3,rad=-0.12"),
        zorder=6,
    )
    ax.annotate(
        "L3 DVR+LAM\nrescue (278 MHz)",
        xy=(cbu_x + offsets[2], 277.5),
        xytext=(cbu_x + 0.70, 980.0),
        fontsize=7.2,
        fontweight="bold",
        color=PALETTE["L3"],
        ha="center",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#EBFBEE", edgecolor=PALETTE["L3"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=PALETTE["L3"], lw=1.0, connectionstyle="arc3,rad=0.14"),
        zorder=6,
    )

    ax.axvline(4.5, color="#ADB5BD", linestyle=":", linewidth=1.0, zorder=1)
    ax.axvline(5.5, color="#ADB5BD", linestyle=":", linewidth=1.0, zorder=1)

    ax.set_xticks(group_centers)
    ax.set_xticklabels([s["label"] for s in all_slots], fontsize=8.0, fontweight="bold")
    ax.set_ylabel("Hold-Out Transition RMSD (MHz, log scale)")
    ax.set_title(
        "(a) Master L1–L7 Pure Ab Initio Hold-Out RMSD Across Benchmark Suite (Preserving PENDING & Reserved Slots)",
        loc="left",
        pad=38,
    )

    legend_handles = [
        Patch(facecolor=PALETTE[lv], edgecolor="#212529", lw=0.7, label=LEVEL_SHORT_LABELS[lv])
        for lv in LEVEL_ORDER
    ] + [
        Patch(
            facecolor="#FFFFFF",
            edgecolor=PALETTE["flagged"],
            hatch="///",
            lw=1.2,
            label="! Composite-tier regression (L4/L5)",
        ),
        Patch(facecolor=PALETTE["pending_bg"], edgecolor=PALETTE["pending_edge"], linestyle=":", lw=0.8, label="Q = Queued / PENDING"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.155),
        ncol=5,
        fontsize=7.3,
        handlelength=1.4,
        columnspacing=1.0,
        frameon=True,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Standalone render of Fig 1 Panel (a)")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--campaign-slug", type=str, default="l1_l7_pure_abinitio")
    args = parser.parse_args(argv)

    apply_pubstyle()
    ds = json.loads((args.out_dir / "l1_l7_datasource.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(15.0, 4.6))
    draw_panel(ax, ds)
    fig.tight_layout()
    out_png = args.out_dir / "panel_l1l7_fig1_a_rmsd.png"
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[panel_l1l7_fig1_a_rmsd] Wrote {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
