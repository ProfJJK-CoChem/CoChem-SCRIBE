#!/usr/bin/env python3
"""
Layer 2 Panel Script: panel_f6_d_rank.py
Panel (d) of Figure F6: Conformer Rank Concordance (Spearman rho & Kendall tau)
anchored to DLPNO-CCSD(T1)/CBS.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np


def _import_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle
    return load_pubstyle()


def draw_panel(ax: plt.Axes, datasource: dict[str, Any], ps: Any) -> dict[str, Any]:
    """Draw Panel F6(d) onto the provided Axes using verified datasource JSON."""
    methods = datasource["benchmark_methods"]
    stats_cbs = datasource["stats_vs_dlpno_cbs"]

    rho_vals: list[float] = []
    tau_vals: list[float] = []
    labels_d: list[str] = []
    panel_d_stats: dict[str, dict[str, float]] = {}

    for entry in methods:
        full_m = entry["key"]
        short_m = entry["short_label"]
        st = stats_cbs[full_m]
        rho_f = float(st["spearman_rho"])
        tau_f = float(st["kendall_tau"])
        rho_vals.append(rho_f)
        tau_vals.append(tau_f)
        labels_d.append(short_m)
        panel_d_stats[full_m] = {"rho": rho_f, "tau": tau_f}

    x_d = np.arange(len(methods))
    w_d = 0.38
    ax.bar(
        x_d - w_d / 2.0,
        rho_vals,
        width=w_d,
        color=ps.OKABE_ITO["bluish_green"],
        edgecolor="black",
        lw=0.45,
        label=r"Spearman $\rho$",
    )
    ax.bar(
        x_d + w_d / 2.0,
        tau_vals,
        width=w_d,
        color=ps.OKABE_ITO["orange"],
        edgecolor="black",
        lw=0.45,
        label=r"Kendall $\tau$",
    )

    ax.set_xticks(x_d)
    ax.set_xticklabels(labels_d, rotation=32, ha="right", rotation_mode="anchor", fontsize=6.6)
    ax.set_ylim(0.0, 1.24)
    ax.set_ylabel("Rank Concordance Coefficient", fontsize=7.5)
    ax.legend(loc="lower right", fontsize=5.8, frameon=True, framealpha=0.93)
    ax.set_title(r"(d) Conformer Rank Concordance vs CBS", loc="left", fontsize=8.2, fontweight="bold")
    ax.grid(True, axis="y", color="0.90", lw=0.4, ls=":")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for i, (r_v, t_v) in enumerate(zip(rho_vals, tau_vals)):
        ax.text(
            i - w_d / 2.0,
            max(r_v, 0.0) + 0.02,
            f"{r_v:.2f}",
            ha="center",
            va="bottom",
            fontsize=5.5,
            fontweight="bold",
            color="#005A40",
            rotation=90,
        )
        ax.text(
            i + w_d / 2.0,
            max(t_v, 0.0) + 0.02,
            f"{t_v:.2f}",
            ha="center",
            va="bottom",
            fontsize=5.5,
            color="#8C4A00",
            rotation=90,
        )

    return {"panel": "f6_d", "stats": panel_d_stats}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render standalone Panel F6(d) rank concordance plot.")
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
    pdf_path, png_path = ps.save(fig, args.out_dir / "panel_f6_d_rank", dpi=ps.DPI, tight=True, close=True)
    print(f"OK {png_path.name} & {pdf_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
