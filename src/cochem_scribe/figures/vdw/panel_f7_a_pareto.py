#!/usr/bin/env python3
"""
Layer 2 Panel Script: panel_f7_a_pareto.py
Panel (a) of Figure F7: Dual-Log Cost-Accuracy Pareto Frontier
with explicit y-axis label 'MAE vs. DLPNO-CCSD(T1)/CBS (kcal/mol)'.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt

from .verify_and_extract_f6_f7 import (
    compute_pareto_frontier,
    enforce_measured_pareto_points,
)


def _import_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle

    return load_pubstyle()


def _resolve_color(color_key: str, ps: Any) -> str:
    if color_key.startswith("#"):
        return color_key
    return ps.OKABE_ITO.get(color_key, ps.OKABE_ITO["black"])


# Tuned point-space label offsets (dx, dy) for zero overlap on hcooh-hsh dual-log axes
PARETO_LABEL_OFFSETS: dict[str, tuple[float, float]] = {
    "MMFF94s": (7, -14),
    "GFN-FF": (7, 8),
    "GFN2-xTB": (8, 4),
    "ANI-2x": (10, 12),
    "AIMNet2": (-56, -15),
    "MACE-OFF-24M": (-56, -12),
    "MACE-OFF-23L": (10, -14),
    "r2SCAN-3c": (-24, 18),
    "\u03c9B97X-V": (8, 12),
    "revDSD": (-32, 16),
    "DLPNO-CBS": (-76, -4),
}


def draw_panel(ax: plt.Axes, datasource: dict[str, Any], ps: Any) -> dict[str, Any]:
    """Draw Panel F7(a) onto the provided Axes using verified measured datasource JSON."""
    raw_pts = list(datasource.get("f7_a_pareto_points", []))
    accepted_pts, demoted_pts = enforce_measured_pareto_points(raw_pts)
    pts = compute_pareto_frontier(accepted_pts)
    pending_pts = list(datasource.get("f7_a_pending_points", []))
    existing_pending_keys = {str(p.get("key", "")) for p in pending_pts}
    for dem in demoted_pts:
        dkey = str(dem.get("key", ""))
        if dkey not in existing_pending_keys:
            pending_pts.append(dem)
            existing_pending_keys.add(dkey)
    n_isos = int(datasource["n_isomers"])
    complex_math = datasource.get("complex_math", "HCOOH\u2013H$_2$S")

    pareto_pts = sorted([p for p in pts if p.get("pareto")], key=lambda d: d["mean_wall_s"])
    if pareto_pts:
        px = [p["mean_wall_s"] for p in pareto_pts]
        py = [p["mae_vs_cbs"] for p in pareto_pts]
        ax.plot(px, py, color=ps.OKABE_ITO["orange"], lw=1.7, ls="-", zorder=3, label="Pareto Frontier")
        ax.fill_between(px, py, 20.0, color="#FFF5E6", alpha=0.45, zorder=1)

    for p in pts:
        col = _resolve_color(p["color_key"], ps)
        mk = p["marker"]
        sz = 52 if mk == "*" else (42 if p.get("pareto") else 30)
        ax.scatter(
            p["mean_wall_s"],
            p["mae_vs_cbs"],
            color=col,
            marker=mk,
            s=sz,
            edgecolor="black",
            lw=0.55,
            zorder=5,
        )
        dx, dy = PARETO_LABEL_OFFSETS.get(p["key"], (6, 4))
        ws = float(p["mean_wall_s"])
        w_str = f"{ws:.2f}s" if ws < 1.0 else (f"{ws:.1f}s" if ws < 100.0 else f"{ws:.0f}s")
        mae_str = "ref. floor" if p.get("is_reference_precision_floor") else f"{p['mae_vs_cbs']:.2f}"
        lbl_txt = f"{p['display']}\n({w_str}, {mae_str})"
        ax.annotate(
            lbl_txt,
            (ws, p["mae_vs_cbs"]),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=5.2,
            fontweight="bold" if p.get("pareto") else "normal",
            color="#0B2545" if p.get("pareto") else "#222222",
            bbox={
                "boxstyle": "round,pad=0.14",
                "fc": "#FFFDF9" if p.get("pareto") else "white",
                "ec": ps.OKABE_ITO["orange"] if p.get("pareto") else "0.78",
                "lw": 0.55 if p.get("pareto") else 0.35,
                "alpha": 0.92,
            },
            arrowprops={"arrowstyle": "-", "color": "0.40", "lw": 0.45, "shrinkA": 0, "shrinkB": 2},
            zorder=6,
        )

    if pending_pts:
        pending_names = ", ".join(str(p.get("key", "")) for p in pending_pts)
        ax.text(
            0.98,
            0.97,
            f"Wall-time PENDING:\n{pending_names}",
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=5.0,
            color="#64748B",
            bbox={"boxstyle": "round,pad=0.18", "fc": "#F8FAFC", "ec": "#CBD5E1", "lw": 0.5},
        )

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.006, 22000.0)
    ax.set_ylim(0.011, 22.0)
    ax.set_xlabel("Mean Wall Time per Isomer (seconds, log scale)", fontsize=7.3)
    ax.set_ylabel("MAE vs. DLPNO-CCSD(T1)/CBS (kcal/mol)", fontsize=7.3)
    ax.set_title(
        f"(a) {complex_math} Cost\u2013Accuracy Pareto ($N={n_isos}$)",
        loc="left",
        fontsize=8.0,
        fontweight="bold",
    )
    if pareto_pts:
        ax.legend(loc="lower left", fontsize=6.0, frameon=True, framealpha=0.92)
    ax.grid(True, which="both", color="0.88", lw=0.4, ls=":")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    return {
        "panel": "f7_a",
        "xscale": ax.get_xscale(),
        "yscale": ax.get_yscale(),
        "ylabel": ax.get_ylabel(),
        "pareto_keys": [p["key"] for p in pareto_pts],
        "pending_keys": [p["key"] for p in pending_pts],
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render standalone Panel F7(a) dual-log Pareto frontier.")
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

    fig, ax = plt.subplots(figsize=(4.2, 3.8))
    draw_panel(ax, ds, ps)
    pdf_path, png_path = ps.save(fig, args.out_dir / "panel_f7_a_pareto", dpi=ps.DPI, tight=True, close=True)
    print(f"OK {png_path.name} & {pdf_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
