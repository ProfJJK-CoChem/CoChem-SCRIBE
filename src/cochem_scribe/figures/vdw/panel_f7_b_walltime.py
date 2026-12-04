#!/usr/bin/env python3
"""
Layer 2 Panel Script: panel_f7_b_walltime.py
Panel (b) of Figure F7: Measured-Only Campaign Wall-Times with explicit hardware labels.
Strictly enforces measured-walltime-only validation before rendering (zero synthetic CPU-eq bars
and honest PENDING bars when solver logs are not staged).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

from .verify_and_extract_f6_f7 import assert_measured_walltime_only


def _import_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle

    return load_pubstyle()


def _resolve_color(color_key: str, ps: Any) -> str:
    if color_key.startswith("#"):
        return color_key
    return ps.OKABE_ITO.get(color_key, ps.OKABE_ITO["black"])


def draw_panel(ax: plt.Axes, datasource: dict[str, Any], ps: Any) -> dict[str, Any]:
    """Draw Panel F7(b) onto the provided Axes after enforcing measured-walltime-only checks."""
    entries = list(datasource["f7_b_measured_walltime"])
    pending_entries = list(datasource.get("f7_b_pending_walltime", []))
    # Hard gate: raises ValueError if any synthetic, derived, or untagged entry is present
    assert_measured_walltime_only(entries)

    n_isos = int(datasource["n_isomers"])

    labels = [str(e["stage_label"]) for e in entries]
    mins = [float(e["campaign_min"]) for e in entries]
    colors = [_resolve_color(str(e["color_key"]), ps) for e in entries]
    hw_tags = [str(e["hardware_tag"]) for e in entries]

    all_labels = labels + [str(p["stage_label"]) for p in pending_entries]
    total_rows = len(all_labels)
    bars_y = np.arange(total_rows)

    bars = ax.barh(
        bars_y[: len(entries)],
        mins,
        height=0.54,
        color=colors,
        edgecolor="black",
        lw=0.55,
        zorder=3,
    )

    # Subtle hatching on GPU bars vs solid fill on CPU bars for clear hardware distinction
    for bar, hw in zip(bars, hw_tags):
        if "GPU" in hw.upper():
            bar.set_hatch("///")
            bar.set_edgecolor("#1B2A41")

    max_min = max(mins)
    for offset, _pend in enumerate(pending_entries):
        row_idx = len(entries) + offset
        ax.barh(
            row_idx,
            max(0.45, max_min * 0.25),
            height=0.54,
            color="#F1F5F9",
            edgecolor="#94A3B8",
            linestyle="--",
            hatch="...",
            lw=0.65,
            zorder=2,
        )
        ax.text(
            max(0.45, max_min * 0.25) * 1.18,
            row_idx,
            "PENDING (no log)",
            va="center",
            fontsize=5.6,
            fontstyle="italic",
            color="#64748B",
        )

    ax.set_yticks(bars_y)
    ax.set_yticklabels(all_labels, fontsize=6.1)
    ax.set_xscale("log")
    ax.set_xlim(0.25, max(max_min, 1.0) * 9.0)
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
        Patch(
            facecolor=ps.OKABE_ITO["orange"],
            edgecolor="#1B2A41",
            hatch="///",
            lw=0.55,
            label="RTX 3090 GPU (measured)",
        ),
        Patch(
            facecolor=ps.OKABE_ITO["bluish_green"],
            edgecolor="black",
            lw=0.55,
            label="ORCA CPU (measured)",
        ),
    ]
    if pending_entries:
        legend_handles.append(
            Patch(
                facecolor="#F1F5F9",
                edgecolor="#94A3B8",
                linestyle="--",
                hatch="...",
                lw=0.65,
                label="PENDING (no solver log)",
            )
        )
    ax.legend(handles=legend_handles, loc="lower right", fontsize=5.6, frameon=True, framealpha=0.93)

    return {
        "panel": "f7_b",
        "count": len(entries),
        "pending_count": len(pending_entries),
        "keys": [str(e["key"]) for e in entries],
        "pending_keys": [str(p["key"]) for p in pending_entries],
        "hardware_tags": hw_tags,
        "campaign_mins": mins,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render standalone Panel F7(b) measured-only wall-time plot."
    )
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
