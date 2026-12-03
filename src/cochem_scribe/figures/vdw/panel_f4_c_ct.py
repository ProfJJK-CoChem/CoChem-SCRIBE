#!/usr/bin/env python3
"""
Layer 2 Panel F4(c): Net Intermolecular NPA Charge Transfer Delta q_NPA (me)
directly from verified hcooh-hsh_T3_nbo_qtaim_led.csv values.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

COLOR_POS = "#009E73"   # Okabe-Ito Bluish-Green: positive Delta q_NPA
COLOR_NEG = "#D55E00"   # Okabe-Ito Vermillion: negative Delta q_NPA


def _load_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle
    return load_pubstyle()


def draw(ax: plt.Axes, datasource: dict[str, Any], data_dir: Path | None = None) -> None:
    """Render Panel F4(c) onto the provided Axes."""
    isomers = datasource["isomers"]
    # Reverse order so Iso-00 is aligned with Panel (b) at top
    dq = [float(r["Delta_q_NPA_me"]) for r in isomers][::-1]
    y = np.arange(len(dq), dtype=float)
    colors = [COLOR_POS if v >= 0.0 else COLOR_NEG for v in dq]

    ax.barh(y, dq, height=0.56, color=colors, edgecolor="black", lw=0.45, zorder=3)
    ax.axvline(0.0, color="black", lw=0.75, zorder=4)

    q_min = min(dq)
    q_max = max(dq)
    span = max(abs(q_min), abs(q_max), 1.0)
    # Give generous horizontal room for signed numeric labels on both sides
    ax.set_xlim(q_min - span * 0.42, max(q_max + span * 0.45, 3.6))

    for idx, val in enumerate(dq):
        if val >= 0.0:
            ax.text(val + span * 0.045, idx, f"{val:+.2f}", va="center", ha="left", fontsize=5.8, fontweight="bold", color="#006B4F")
        else:
            ax.text(val - span * 0.045, idx, f"{val:+.2f}", va="center", ha="right", fontsize=5.8, fontweight="bold", color="#9E4400")

    ax.set_yticks(y)
    ax.set_yticklabels([])
    ax.set_xlabel(r"$\Delta q_\mathrm{NPA}$ (me)", fontsize=7.6)
    ax.set_title("(c) Net NPA CT\n$\\Delta q_\\mathrm{NPA}$ (me)", fontsize=8.2, fontweight="bold", pad=5)
    ax.grid(True, axis="x", color="0.88", lw=0.4, ls=":", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="both", labelsize=6.8)


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone preview for Panel F4(c).")
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()

    ps = _load_pubstyle(args.data_dir)
    ps.use()
    ds = json.loads((args.out_dir / "f4_f5_datasource.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(2.0, 3.6))
    draw(ax, ds, args.data_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out_dir / "panel_f4_c_ct.png", dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print("OK panel_f4_c_ct.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
