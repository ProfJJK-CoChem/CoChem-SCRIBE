#!/usr/bin/env python3
"""
Layer 2 Panel Script: panel_f6_a_parity.py
Panel (a) of Figure F6: Relative Energy Parity & Linear Fits vs. DLPNO-CCSD(T1)/CBS.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

MODELS_PANEL_A: list[tuple[str, str, str]] = [
    ("MACE-OFF-23L", "blue", "o"),
    ("MACE-OFF-24M", "sky_blue", "D"),
    ("AIMNet2", "bluish_green", "^"),
    ("GFN2-xTB", "vermillion", "s"),
    ("\u03c9B97X-V", "orange", "*"),
]


def _import_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle
    return load_pubstyle()


def draw_panel(ax: plt.Axes, datasource: dict[str, Any], ps: Any) -> dict[str, Any]:
    """Draw Panel F6(a) onto the provided Axes using verified datasource JSON."""
    y_cbs = np.asarray(datasource["reference_series"]["dE_e_DLPNO_CBS_kcal"], dtype=float)
    method_dE = datasource["method_dE_kcal"]
    stats_cbs = datasource["stats_vs_dlpno_cbs"]
    complex_math = datasource.get("complex_math", "HCOOH\u2013H$_2$S")

    max_x = float(np.nanmax(y_cbs))
    ax.plot([0.0, max_x + 1.5], [0.0, max_x + 1.5], "k--", lw=0.95, alpha=0.75, label=r"Identity ($y=x$)")

    max_y_seen = max_x + 1.0
    plotted_stats: dict[str, dict[str, float]] = {}

    for m_name, col_key, mk in MODELS_PANEL_A:
        yv = np.asarray(method_dE[m_name], dtype=float)
        st = stats_cbs[m_name]
        col = ps.OKABE_ITO[col_key]
        max_y_seen = max(max_y_seen, float(np.max(yv)))
        plotted_stats[m_name] = {
            "slope": float(st["slope"]),
            "intercept": float(st["intercept"]),
            "r2": float(st["r2"]),
            "mae": float(st["mae"]),
        }
        disp_name = r"$\omega$B97X-V" if m_name == "\u03c9B97X-V" else m_name
        ax.scatter(
            y_cbs,
            yv,
            color=col,
            marker=mk,
            s=28 if mk != "*" else 46,
            edgecolor="black",
            lw=0.4,
            alpha=0.92,
            zorder=4,
            label=f"{disp_name} ($r^2={st['r2']:.3f}$, MAE={st['mae']:.2f})",
        )
        xx = np.linspace(0.0, max_x + 0.4, 50)
        ax.plot(xx, st["slope"] * xx + st["intercept"], color=col, lw=1.05, alpha=0.82, zorder=3)

    ax.set_xlim(-0.4, max_x + 0.8)
    ax.set_ylim(-0.5, max_y_seen + 1.55)
    ax.set_xlabel(r"Reference $\Delta E_e$ [DLPNO-CCSD(T1)/CBS] (kcal/mol)", fontsize=7.4)
    ax.set_ylabel(r"Predicted $\Delta E_e$ (kcal/mol)", fontsize=7.5)
    ax.set_title(f"(a) {complex_math} Energy Parity vs CBS", loc="left", fontsize=8.2, fontweight="bold")
    ax.legend(loc="upper left", fontsize=5.8, frameon=True, framealpha=0.93, handletextpad=0.3)
    ax.grid(True, color="0.90", lw=0.4, ls=":")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    return {"panel": "f6_a", "stats": plotted_stats}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render standalone Panel F6(a) energy parity plot.")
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

    fig, ax = plt.subplots(figsize=(ps.SINGLE_COLUMN_IN, 2.85))
    draw_panel(ax, ds, ps)
    pdf_path, png_path = ps.save(fig, args.out_dir / "panel_f6_a_parity", dpi=ps.DPI, tight=True, close=True)
    print(f"OK {png_path.name} & {pdf_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
