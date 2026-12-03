#!/usr/bin/env python3
"""
Layer 2 Panel Script: panel_f7_b_walltime.py
Panel (b) of Figure F7: Measured-Only Campaign Wall-Times with explicit hardware labels.
Strictly enforces GATE-MEASURED-WALLTIME-ONLY before rendering (zero synthetic CPU-eq bars).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

from .verify_and_extract_f6_f7 import assert_measured_walltime_only


def _import_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle
    return load_pubstyle()


def _resolve_color(color_key: str, ps: Any) -> str:
    if color_key.startswith("#"):
        return color_key
    return ps.OKABE_ITO.get(color_key, ps.OKABE_ITO["black"])


def draw_panel(ax: plt.Axes, datasource: dict[str, Any], ps: Any) -> dict[str, Any]:
    """Draw Panel F7(b) onto the provided Axes after enforcing GATE-MEASURED-WALLTIME-ONLY."""
    entries = list(datasource["f7_b_measured_walltime"])
    # Hard gate: raises ValueError if any synthetic or untagged entry is present
    assert_measured_walltime_only(entries)

    n_isos = int(datasource["n_isomers"])

    labels = [str(e["stage_label"]) for e in entries]
    mins = [float(e["campaign_min"]) for e in entries]
    colors = [_resolve_color(str(e["color_key"]), ps) for e in entries]
    hw_tags = [str(e["hardware_tag"]) for e in entries]

    bars_y = np.arange(len(entries))
    bars = ax.barh(bars_y, mins, height=0.54, color=colors, edgecolor="black", lw=0.55, zorder=3)

    # Subtle hatching on GPU bars vs solid fill on CPU bars for clear hardware distinction
    for bar, hw in zip(bars, hw_tags):
        if "GPU" in hw.upper():
            bar.set_hatch("///")
            bar.set_edgecolor("#1B2A41")

    ax.set_yticks(bars_y)
    ax.set_yticklabels(labels, fontsize=6.1)
    ax.set_xscale("log")
    ax.set_xlim(0.25, max(mins) * 9.0)
    ax.set_xlabel(f"Measured {n_isos}-Isomer Campaign Wall Time (min, log)", fontsize=7.1)
    ax.set_title("(b) Measured Campaign Wall-Time", loc="left", fontsize=8.0, fontweight="bold")
    ax.grid(True, axis="x", which="both", color="0.88", lw=0.4, ls=":")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for idx_b, (val_m, hw) in enumerate(zip(mins, hw_tags)):
        if val_m < 1.0:
            txt_m = f"{val_m:.2f} min"
        elif val_m < 60.0:
            txt_m = f"{val_m:.1f} min"
        else:
            txt_m = f"{val_m:.0f} min ({val_m / 60.0:.1f} h)"
        is_gpu = "GPU" in hw.upper()
        ax.text(
            val_m * 1.18,
            idx_b,
            txt_m,
            va="center",
            fontsize=5.8,
            fontweight="bold" if is_gpu else "normal",
            color="#0B2545" if is_gpu else "#222222",
        )

    legend_handles = [
        Patch(facecolor=ps.OKABE_ITO["orange"], edgecolor="#1B2A41", hatch="///", lw=0.55, label="RTX 3090 GPU (measured)"),
        Patch(facecolor=ps.OKABE_ITO["bluish_green"], edgecolor="black", lw=0.55, label="ORCA CPU (measured)"),
    ]
    ax.legend(handles=legend_handles, loc="lower right", fontsize=5.6, frameon=True, framealpha=0.93)

    return {
        "panel": "f7_b",
        "count": len(entries),
        "keys": [str(e["key"]) for e in entries],
        "hardware_tags": hw_tags,
        "campaign_mins": mins,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render standalone Panel F7(b) measured-only wall-time plot.")
    parser.add_argument("--data-dir", type=Path, required=True, help="Directory with pubstyle.py / staged data.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory containing f6_f7_datasource.json.")
    parser.add_argument("--datasource", type=Path, default=None, help="Optional explicit path to f6_f7_datasource.json.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    ps = _import_pubstyle(args.data_dir)
    ps.use()
    ds_path = args.datasource or (args.out_dir / "f6_f7_datasource.json")
    ds = json.loads(ds_path.read_text(encoding="utf-8"))

    fig, ax = plt.subplots(figsize=(3.4, 3.8))
    draw_panel(ax, ds, ps)
    pdf_path, png_path = ps.save(fig, args.out_dir / "panel_f7_b_walltime", dpi=ps.DPI, tight=True, close=True)
    print(f"OK {png_path.name} & {pdf_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
