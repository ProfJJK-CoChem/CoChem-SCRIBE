#!/usr/bin/env python3
"""
Layer 2 Panel F4(b): NBO Second-Order Perturbation Stabilization E(2) (kcal/mol)
across all 8 staged HCOOH...H2S working-set isomers with unified Okabe-Ito colors.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

COLOR_PRIMARY = "#0072B2"       # Okabe-Ito Blue (matches Panel a 1 deg callout)
COLOR_SECONDARY = "#E69F00"     # Okabe-Ito Orange (matches Panel a 2 deg callout)
COLOR_PRIMARY_DARK = "#004B7A"
COLOR_SECONDARY_DARK = "#8A5200"


def _load_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle
    return load_pubstyle()


def draw(ax: plt.Axes, datasource: dict[str, Any], data_dir: Path | None = None) -> None:
    """Render Panel F4(b) onto the provided Axes."""
    isomers = datasource["isomers"]
    labels = [r["short_label"] for r in isomers][::-1]
    e2_pri = [float(r["E2_primary_kcal"]) for r in isomers][::-1]
    e2_sec = [float(r["E2_secondary_kcal"]) for r in isomers][::-1]

    y = np.arange(len(labels), dtype=float)
    bar_h = 0.37

    ax.barh(
        y + bar_h / 2.0,
        e2_pri,
        height=bar_h,
        label="1° donation",
        color=COLOR_PRIMARY,
        edgecolor="black",
        lw=0.45,
        zorder=3,
    )
    ax.barh(
        y - bar_h / 2.0,
        e2_sec,
        height=bar_h,
        label="2° back-don.",
        color=COLOR_SECONDARY,
        edgecolor="black",
        lw=0.45,
        zorder=3,
    )

    vmax = max(e2_pri)
    for idx, (vp, vs) in enumerate(zip(e2_pri, e2_sec)):
        ax.text(
            vp + vmax * 0.025,
            idx + bar_h / 2.0,
            f"{vp:.1f}",
            va="center",
            ha="left",
            fontsize=5.8,
            fontweight="bold",
            color=COLOR_PRIMARY_DARK,
        )
        ax.text(
            vs + vmax * 0.025,
            idx - bar_h / 2.0,
            f"{vs:.1f}",
            va="center",
            ha="left",
            fontsize=5.5,
            color=COLOR_SECONDARY_DARK,
        )

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=6.6, fontweight="bold")
    ax.set_xlim(0.0, vmax * 1.30)
    ax.set_xticks([0, 5, 10, 15])
    ax.set_xlabel(r"$E^{(2)}$ (kcal/mol)", fontsize=7.6)
    ax.set_title("(b) NBO Stabilization\n$E^{(2)}$ Perturbation", fontsize=8.2, fontweight="bold", pad=5)
    # Place legend in the open white space right of Iso-01/Iso-02 (zero bar overlap)
    ax.legend(
        loc="center right",
        bbox_to_anchor=(0.99, 0.72),
        fontsize=5.6,
        frameon=True,
        framealpha=0.95,
        edgecolor="#CBD5E1",
        handlelength=1.1,
    )
    ax.grid(True, axis="x", color="0.88", lw=0.4, ls=":", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="both", labelsize=6.8)


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone preview for Panel F4(b).")
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()

    ps = _load_pubstyle(args.data_dir)
    ps.use()
    ds = json.loads((args.out_dir / "f4_f5_datasource.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(2.0, 3.6))
    draw(ax, ds, args.data_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out_dir / "panel_f4_b_e2.png", dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print("OK panel_f4_b_e2.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
