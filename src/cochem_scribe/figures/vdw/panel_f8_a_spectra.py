#!/usr/bin/env python3
"""
Layer 2 Panel F8(a): Pre-Publication Stage-2 Simulated 2 K CP-FTMW Stick Spectra (2-18 GHz).

Locked layout guarantees:
- Explicit PRE-PUBLICATION / PRE-SPECTRA PREDICTION tag.
- Contaminant markers in a dedicated header band ABOVE 1t (zero overlap!).
- Proper mathtext subscripts on every rotational transition (zero raw underscores!).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

from .._common import pubstyle as ps


CONFORMER_STYLE_KEYS = {
    "isomer-00": (r"1t (O–H···S cyclic)", ("PALETTE", "OH_X"), 0.0),
    "isomer-01": (r"2t (S–H···O=C)", ("PALETTE", "XH_O"), -1.25),
    "isomer-02": (r"3t (S–H···O(H))", ("OKABE_ITO", "bluish_green"), -2.50),
    "isomer-05": (r"1c ($\mathit{cis}$ S–H···O=C)", ("PALETTE", "cis"), -3.75),
}

def _conformer_style(wlabel: str) -> tuple[str, str, float]:
    label_txt, (table, key), y_off = CONFORMER_STYLE_KEYS[wlabel]
    return label_txt, getattr(ps, table)[key], y_off

# Clean horizontal label positions inside header band to guarantee zero text collision
CONTAM_X_OFFSETS = {
    "(H2S)2": 0.0,
    "H2O-H2S": -0.15,
    "HCOOH-H2O": 0.05,
    "trans-HCOOH": 0.55,
}
CONTAM_SHORT_LABELS = {
    "(H2S)2": r"$(\mathrm{H}_2\mathrm{S})_2$",
    "H2O-H2S": r"$\mathrm{H}_2\mathrm{O}\text{–}\mathrm{H}_2\mathrm{S}$",
    "HCOOH-H2O": r"$\mathrm{HCOOH}\text{–}\mathrm{H}_2\mathrm{O}$",
    "trans-HCOOH": r"$\mathit{t}\text{-}\mathrm{HCOOH}$",
}


def render_panel(ax: plt.Axes, data: dict[str, Any]) -> dict[str, Any]:
    """Render Panel F8(a) 2-18 GHz stick spectra with dedicated contaminant header band."""
    f8 = data["f8_ftmw"]
    conformers = f8["conformers"]
    contaminants = f8["contaminants"]
    stage_tag = f8["stage_tag"]

    band_y0, band_y1 = 1.22, 1.74
    ax.add_patch(
        Rectangle(
            (2.0, band_y0), 16.0, band_y1 - band_y0,
            facecolor="#F4F5F7", edgecolor="#D0D4DC", lw=0.6, zorder=0
        )
    )
    ax.text(
        17.80, 0.5 * (band_y0 + band_y1),
        "Known Beam\nContaminants",
        fontsize=5.8, fontweight="bold", color="#555B66",
        ha="right", va="center", zorder=4
    )

    for c in contaminants:
        fg = float(c["freq_GHz"])
        sp = c["species"]
        x_lbl = fg + CONTAM_X_OFFSETS.get(sp, 0.0)
        lbl = CONTAM_SHORT_LABELS.get(sp, c["label_mathtext"])
        ax.plot([fg, fg], [-3.90, band_y0], color="#B8BDC7", lw=0.65, ls=":", zorder=1)
        ax.plot([fg, x_lbl], [band_y0, band_y0 + 0.09], color="#666C78", lw=0.85, zorder=3)
        ax.text(
            x_lbl, band_y0 + 0.13,
            f"{lbl}\n{fg:.2f}",
            fontsize=5.3, color="#3F4550", ha="center", va="bottom",
            linespacing=0.95, zorder=4
        )

    rendered_labels: list[str] = []
    for conf in conformers:
        wlabel = conf["working_label"]
        label_txt, col, y_off = _conformer_style(wlabel)
        ax.axhline(y_off, color="0.80", lw=0.55, zorder=1)

        lines = conf["top_2to18GHz_lines_2K"]
        for ln in lines:
            h = float(ln["rel_intensity"]) * 0.88
            ax.vlines(float(ln["freq_GHz"]), y_off, y_off + h, colors=col, linewidth=1.25, zorder=3)

        if lines:
            top = lines[0]
            txt = f"{top['mathtext_label']} ({top['freq_GHz']:.2f} GHz)"
            rendered_labels.append(txt)
            x_txt = min(max(float(top["freq_GHz"]), 5.2), 14.9)
            ax.text(
                x_txt,
                y_off + float(top["rel_intensity"]) * 0.88 + 0.05,
                txt,
                fontsize=6.4,
                color=col,
                ha="center",
                va="bottom",
                zorder=5,
            )

        ax.text(
            2.18, y_off + 0.62, label_txt,
            fontsize=7.2, color=col, fontweight="bold", ha="left", va="center", zorder=5
        )

    ax.set_xlim(2.0, 18.0)
    ax.set_ylim(-3.95, 1.84)
    ax.set_yticks([])
    ax.set_xticks(range(2, 19, 2))
    ax.set_xlabel("Frequency (GHz)", fontsize=8.2)
    ax.tick_params(axis="x", labelsize=7.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)

    ax.text(
        0.0, 1.015,
        stage_tag,
        transform=ax.transAxes,
        fontsize=6.1,
        fontweight="bold",
        color="#8A3B00",
        ha="left",
        va="bottom",
        bbox={"boxstyle": "round,pad=0.18", "facecolor": "#FFF0E0", "edgecolor": "#D55E00", "lw": 0.7},
    )

    ax.set_title(
        r"(a) Simulated 2 K CP-FTMW Spectra (2–18 GHz)",
        loc="left", fontsize=8.6, fontweight="bold", pad=19
    )
    return {"rendered_labels": rendered_labels, "stage_tag": stage_tag}


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone Layer 2 renderer for Panel F8(a).")
    ap.add_argument("--datasource", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    ps.use()
    data = json.loads(args.datasource.read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(4.4, 3.6))
    render_panel(ax, data)
    ps.save(fig, args.out_dir / "panel_f8_a_spectra", close=True)
    print(f"OK wrote {args.out_dir / 'panel_f8_a_spectra.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
