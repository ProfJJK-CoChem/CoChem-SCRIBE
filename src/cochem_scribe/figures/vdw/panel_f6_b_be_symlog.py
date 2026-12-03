#!/usr/bin/env python3
"""
Layer 2 Panel Script: panel_f6_b_be_symlog.py
Panel (b) of Figure F6: Rotational Constant B_e Signed % Error Distribution
with symmetric symlog y-axis centered at 0%.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

SYMLOG_TICKS: list[float] = [-20.0, -10.0, -5.0, -2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0]


def _import_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle
    return load_pubstyle()


def format_signed_pct_tick(val: float, _pos: int) -> str:
    """Explicit signed tick formatter for symlog y-axis centered at 0%."""
    if abs(val) < 1e-9:
        return "0"
    sign = "+" if val > 0 else "\u2212"
    av = abs(val)
    if abs(av - round(av)) < 1e-6:
        return f"{sign}{int(round(av))}"
    return f"{sign}{av:g}"


def draw_panel(ax: plt.Axes, datasource: dict[str, Any], ps: Any) -> dict[str, Any]:
    """Draw Panel F6(b) onto the provided Axes using verified datasource JSON."""
    methods = datasource["benchmark_methods"]
    be_errs = datasource["be_signed_pct_error_vs_revdsd"]

    err_data: list[np.ndarray] = []
    labels_b: list[str] = []
    box_colors: list[str] = []
    max_abs_err = 0.0

    for entry in methods:
        m_full = entry["key"]
        m_short = entry["short_label"]
        errs = np.asarray(be_errs[m_full], dtype=float)
        err_data.append(errs)
        labels_b.append(m_short)
        max_abs_err = max(max_abs_err, float(np.max(np.abs(errs))))
        if "MACE" in m_full or "AIMNet2" in m_full:
            box_colors.append(ps.OKABE_ITO["sky_blue"])
        elif "SCAN" in m_full or "B97X" in m_full:
            box_colors.append(ps.OKABE_ITO["bluish_green"])
        elif "GFN2" in m_full:
            box_colors.append(ps.OKABE_ITO["orange"])
        else:
            box_colors.append("#C8D1D9")

    # Symmetric symlog scale centered strictly at 0%
    sym_lim = max(32.0, math.ceil(max_abs_err / 5.0) * 5.0 + 10.0)
    ax.set_yscale("symlog", linthresh=0.5, linscale=0.55)
    ax.set_ylim(-sym_lim, sym_lim)

    ax.axhspan(
        -2.0,
        2.0,
        color=ps.OKABE_ITO["bluish_green"],
        alpha=0.12,
        zorder=0,
        label=r"$\pm 2\%$ FTMW target band",
    )
    ax.axhline(2.0, color=ps.OKABE_ITO["bluish_green"], lw=0.65, ls=":", alpha=0.65, zorder=1)
    ax.axhline(-2.0, color=ps.OKABE_ITO["bluish_green"], lw=0.65, ls=":", alpha=0.65, zorder=1)
    ax.axhline(0.0, color="k", lw=0.85, ls="--", alpha=0.85, zorder=2)

    box = ax.boxplot(
        err_data,
        patch_artist=True,
        widths=0.54,
        showmeans=True,
        meanline=True,
        zorder=3,
        flierprops=dict(
            marker="o",
            markersize=3.0,
            markerfacecolor="0.4",
            markeredgecolor="black",
            alpha=0.75,
        ),
    )
    for box_patch, c_fill in zip(box["boxes"], box_colors):
        box_patch.set_facecolor(c_fill)
        box_patch.set_edgecolor("black")
        box_patch.set_linewidth(0.55)
        box_patch.set_alpha(0.88)
    for median in box["medians"]:
        median.set_color("black")
        median.set_linewidth(1.1)
    for mean in box["means"]:
        mean.set_color(ps.OKABE_ITO["vermillion"])
        mean.set_linewidth(1.0)
        mean.set_linestyle("--")

    ax.set_yticks(SYMLOG_TICKS)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(format_signed_pct_tick))
    ax.yaxis.set_minor_locator(mticker.NullLocator())
    ax.tick_params(axis="y", labelsize=6.5)

    ax.set_xticks(np.arange(1, len(labels_b) + 1))
    ax.set_xticklabels(labels_b, rotation=32, ha="right", rotation_mode="anchor", fontsize=6.6)
    ax.set_ylabel(r"$B_e$ Signed Error vs revDSD (%, symlog)", fontsize=7.3)
    ax.set_title(r"(b) Rotational Constant $B_e$ Error (Symlog)", loc="left", fontsize=8.2, fontweight="bold")
    ax.legend(loc="lower right", fontsize=5.8, frameon=True, framealpha=0.93)
    ax.grid(True, axis="y", color="0.90", lw=0.4, ls=":")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    return {
        "panel": "f6_b",
        "yscale": ax.get_yscale(),
        "ylim": ax.get_ylim(),
        "yticks": list(ax.get_yticks()),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render standalone Panel F6(b) symlog B_e error plot.")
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
    pdf_path, png_path = ps.save(fig, args.out_dir / "panel_f6_b_be_symlog", dpi=ps.DPI, tight=True, close=True)
    print(f"OK {png_path.name} & {pdf_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
