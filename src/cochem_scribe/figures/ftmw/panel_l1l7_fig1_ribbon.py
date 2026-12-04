#!/usr/bin/env python3
"""Layer 2: Top 3-Challenge Physics Ribbon for L1-L7 Figure 1 (DEC-05 anchor)."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from .pubstyle_l1_l7 import PALETTE, apply_pubstyle

CHALLENGES = [
    {
        "tag": "CHALLENGE 1  |  NUCLEAR QUADRUPOLE HFS",
        "title": "14N / 2H Hyperfine Splitting",
        "body": "EFG tensors (χaa, χbb−χcc) resolve sub-MHz\nsplittings; centroid offsets mask HFS unless\nchecked via ORACLE centroid-subtracted gate.",
        "examples": "Formamide–CO2 Iso I & II (730 lines), DCOOH–DME, HCOOH–NH3",
        "bg": PALETTE["ribbon_c1"],
        "edge": PALETTE["ribbon_c1_edge"],
    },
    {
        "tag": "CHALLENGE 2  |  LARGE-AMPLITUDE TUNNELING",
        "title": "Double-Well Ring-Puckering & Coriolis",
        "body": "Single-well harmonic VPT2 blows up at L2\n(1266.4 MHz); 1D-DVR + Coriolis (Fbc, Fac)\n+ LAM projection rescues L3 (277.5 MHz).",
        "examples": "HCOOH–C4H6O (84 lines: 78 intrastate, 6 interstate)",
        "bg": PALETTE["ribbon_c2"],
        "edge": PALETTE["ribbon_c2_edge"],
    },
    {
        "tag": "CHALLENGE 3  |  FLOPPY INTERMOLECULAR LAMs",
        "title": "Inner+Outer Mode Projection & Scaling",
        "body": "Low-frequency vdW stretches/bends break\nrigid-rotor Be; GPU VPT2 (L2) + LAM projection\n(L3) cut RMSD by 2.8×–3.6× at 4×–6× L1 cost.",
        "examples": "HCOOH–DME (22 lines), DCOOH–DME (35 lines), Reserved Targets",
        "bg": PALETTE["ribbon_c3"],
        "edge": PALETTE["ribbon_c3_edge"],
    },
]


def draw_panel(ax: plt.Axes, datasource: dict[str, Any]) -> None:
    """Render the 3-Challenge Physics Ribbon onto an existing Axes."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    n = len(CHALLENGES)
    gap = 0.016
    card_w = (1.0 - gap * (n - 1)) / n

    for i, ch in enumerate(CHALLENGES):
        x0 = i * (card_w + gap)
        box = FancyBboxPatch(
            (x0, 0.04),
            card_w,
            0.92,
            boxstyle="round,pad=0.012,rounding_size=0.025",
            facecolor=ch["bg"],
            edgecolor=ch["edge"],
            linewidth=1.35,
            zorder=2,
        )
        ax.add_patch(box)

        ax.text(
            x0 + 0.014,
            0.84,
            ch["tag"],
            fontsize=7.3,
            fontweight="bold",
            color=ch["edge"],
            va="top",
            ha="left",
            zorder=3,
        )
        ax.text(
            x0 + 0.014,
            0.67,
            ch["title"],
            fontsize=9.2,
            fontweight="bold",
            color=PALETTE["slate"],
            va="top",
            ha="left",
            zorder=3,
        )
        ax.text(
            x0 + 0.014,
            0.48,
            ch["body"],
            fontsize=7.6,
            color="#2B2D42",
            va="top",
            ha="left",
            linespacing=1.22,
            zorder=3,
        )
        ax.text(
            x0 + 0.014,
            0.09,
            f"Targets: {ch['examples']}",
            fontsize=6.9,
            fontstyle="italic",
            color=PALETTE["muted"],
            va="bottom",
            ha="left",
            zorder=3,
        )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Standalone render of Fig 1 Physics Ribbon")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--campaign-slug", type=str, default="l1_l7_pure_abinitio")
    args = parser.parse_args(argv)

    apply_pubstyle()
    ds = json.loads((args.out_dir / "l1_l7_datasource.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(15.0, 1.55))
    draw_panel(ax, ds)
    fig.tight_layout(pad=0.2)
    out_png = args.out_dir / "panel_l1l7_fig1_ribbon.png"
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[panel_l1l7_fig1_ribbon] Wrote {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
