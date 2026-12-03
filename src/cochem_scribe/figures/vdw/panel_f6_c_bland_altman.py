#!/usr/bin/env python3
"""
Layer 2 Panel Script: panel_f6_c_bland_altman.py
Panel (c) of Figure F6: Bland-Altman Residual Agreement (MACE-OFF-23L vs. DLPNO-CCSD(T1)/CBS)
with deterministic 2D overlap-free isomer label solver.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np


def _import_pubstyle(data_dir: Path | None = None):
    from .._common import load_pubstyle
    return load_pubstyle()


def solve_deterministic_label_offsets(
    xs: np.ndarray,
    ys: np.ndarray,
    labels: list[str],
    x_lim: tuple[float, float],
    y_lim: tuple[float, float],
    avoid_y_lines: tuple[float, ...] = (),
    ax_width_pt: float = 205.0,
    ax_height_pt: float = 142.0,
    min_dx_pt: float = 16.0,
    min_dy_pt: float = 11.0,
    point_clearance_pt: float = 8.5,
    max_iter: int = 260,
) -> list[tuple[float, float]]:
    """Deterministic 2D label offset solver in display-point coordinates."""
    x0, x1 = x_lim
    y0, y1 = y_lim
    sx = ax_width_pt / max(x1 - x0, 1e-12)
    sy = ax_height_pt / max(y1 - y0, 1e-12)

    px = (np.asarray(xs, dtype=float) - x0) * sx
    py = (np.asarray(ys, dtype=float) - y0) * sy
    avoid_py = [(yl - y0) * sy for yl in avoid_y_lines]
    n = len(labels)

    candidates = [
        (0.0, 10.0),
        (0.0, -11.0),
        (11.0, 8.0),
        (-11.0, 8.0),
        (12.0, -9.5),
        (-12.0, -9.5),
        (14.5, 0.0),
        (-14.5, 0.0),
        (14.0, -13.5),
        (-14.0, -13.5),
        (13.0, 13.0),
        (-13.0, 13.0),
    ]

    order = sorted(range(n), key=lambda idx: (round(float(px[idx]), 4), round(float(py[idx]), 4), labels[idx]))
    lx = np.zeros(n, dtype=float)
    ly = np.zeros(n, dtype=float)
    placed: list[int] = []

    margin_x = 12.0
    margin_y = 9.5

    for idx in order:
        best_score = -1e18
        best_pos = (px[idx] + 9.0, py[idx] + 9.0)
        for dx, dy in candidates:
            cx = px[idx] + dx
            cy = py[idx] + dy

            bound_pen = 0.0
            if cx < margin_x:
                bound_pen -= 60.0 * (margin_x - cx)
            if cx > ax_width_pt - margin_x:
                bound_pen -= 60.0 * (cx - (ax_width_pt - margin_x))
            if cy < margin_y:
                bound_pen -= 60.0 * (margin_y - cy)
            if cy > ax_height_pt - margin_y:
                bound_pen -= 60.0 * (cy - (ax_height_pt - margin_y))
            if cx > ax_width_pt * 0.56 and cy > ax_height_pt * 0.64:
                bound_pen -= 140.0

            line_pen = 0.0
            for ay in avoid_py:
                if abs(cy - ay) < 6.5:
                    line_pen -= 18.0 * (6.5 - abs(cy - ay))

            pt_dists = [math.hypot(cx - px[j], cy - py[j]) for j in range(n)]
            min_pt = min(pt_dists)
            pt_pen = -35.0 * max(0.0, point_clearance_pt - min_pt)

            lbl_pen = 0.0
            for j in placed:
                ox = min_dx_pt - abs(cx - lx[j])
                oy = min_dy_pt - abs(cy - ly[j])
                if ox > 0.0 and oy > 0.0:
                    lbl_pen -= 90.0 * (ox + oy)
                else:
                    lbl_pen += min(math.hypot(cx - lx[j], cy - ly[j]), 24.0) * 0.08

            dist_pen = -0.28 * math.hypot(dx, dy)
            score = bound_pen + line_pen + pt_pen + lbl_pen + dist_pen
            if score > best_score:
                best_score = score
                best_pos = (cx, cy)

        lx[idx], ly[idx] = best_pos
        placed.append(idx)

    for _ in range(max_iter):
        moved = False
        for i in range(n):
            for j in range(i + 1, n):
                dx = lx[j] - lx[i]
                dy = ly[j] - ly[i]
                ox = min_dx_pt - abs(dx)
                oy = min_dy_pt - abs(dy)
                if ox > 0.0 and oy > 0.0:
                    moved = True
                    if oy <= ox:
                        sgn = 1.0 if dy >= 0.0 else -1.0
                        shift = 0.52 * oy + 0.3
                        ly[i] -= sgn * shift
                        ly[j] += sgn * shift
                    else:
                        sgn = 1.0 if dx >= 0.0 else -1.0
                        shift = 0.52 * ox + 0.3
                        lx[i] -= sgn * shift
                        lx[j] += sgn * shift

        for i in range(n):
            for j in range(n):
                dx = lx[i] - px[j]
                dy = ly[i] - py[j]
                dist = math.hypot(dx, dy)
                if dist < point_clearance_pt:
                    moved = True
                    ux, uy = (0.0, 1.0) if dist < 1e-6 else (dx / dist, dy / dist)
                    push = (point_clearance_pt - dist) + 0.4
                    lx[i] += ux * push
                    ly[i] += uy * push

        for i in range(n):
            lx[i] = float(np.clip(lx[i], margin_x, ax_width_pt - margin_x))
            ly[i] = float(np.clip(ly[i], margin_y, ax_height_pt - margin_y))

        if not moved:
            break

    return [(float(lx[i] - px[i]), float(ly[i] - py[i])) for i in range(n)]


def draw_panel(ax: plt.Axes, datasource: dict[str, Any], ps: Any) -> dict[str, Any]:
    """Draw Panel F6(c) onto the provided Axes using verified datasource JSON."""
    ba = datasource["bland_altman_mace23l_vs_cbs"]
    ba_model = str(ba["model"])
    means = np.asarray(ba["means_kcal"], dtype=float)
    diffs = np.asarray(ba["diffs_kcal"], dtype=float)
    iso_shorts = list(ba["isomer_shorts"])
    mean_bias = float(ba["mean_bias_kcal"])
    std_bias = float(ba["std_bias_kcal"])
    loa_up = float(ba["loa_upper_kcal"])
    loa_lo = float(ba["loa_lower_kcal"])

    c_xlim = (float(np.min(means)) - 0.70, float(np.max(means)) + 0.90)
    y_span = max(1.96 * std_bias * 1.90, 0.36)
    c_ylim = (mean_bias - y_span, mean_bias + y_span)

    ax.fill_between([c_xlim[0], c_xlim[1]], loa_lo, loa_up, color="#EEF4FA", zorder=1)
    ax.axhline(0.0, color="0.65", lw=0.6, ls=":", zorder=2)
    ax.axhline(mean_bias, color=ps.OKABE_ITO["vermillion"], lw=1.1, ls="-", zorder=3, label=f"Mean bias: {mean_bias:+.2f}")
    ax.axhline(loa_up, color="0.40", lw=0.9, ls="--", zorder=3, label=f"+1.96 SD: {loa_up:+.2f}")
    ax.axhline(loa_lo, color="0.40", lw=0.9, ls="--", zorder=3, label=f"\u22121.96 SD: {loa_lo:+.2f}")
    ax.scatter(means, diffs, color=ps.OKABE_ITO["blue"], s=32, edgecolor="black", lw=0.5, zorder=5)

    offsets_pt = solve_deterministic_label_offsets(
        means,
        diffs,
        iso_shorts,
        x_lim=c_xlim,
        y_lim=c_ylim,
        avoid_y_lines=(mean_bias, loa_up, loa_lo),
    )
    for m_val, d_val, iso_s, (dx_pt, dy_pt) in zip(means, diffs, iso_shorts, offsets_pt):
        dist_pt = math.hypot(dx_pt, dy_pt)
        arrow_kw = (
            dict(arrowstyle="-", color="0.45", lw=0.55, shrinkA=1.0, shrinkB=2.5)
            if dist_pt > 11.5
            else None
        )
        ax.annotate(
            iso_s,
            (m_val, d_val),
            xytext=(dx_pt, dy_pt),
            textcoords="offset points",
            ha="center",
            va="center",
            fontsize=6.0,
            fontweight="bold",
            color="#1B365D",
            arrowprops=arrow_kw,
            zorder=6,
        )

    ax.set_xlim(*c_xlim)
    ax.set_ylim(*c_ylim)
    ax.set_xlabel(r"Mean Energy $(\Delta E_\mathrm{MACE-23L} + \Delta E_\mathrm{CBS})/2$ (kcal/mol)", fontsize=7.2)
    ax.set_ylabel(r"Residual $\Delta E_\mathrm{MACE-23L} - \Delta E_\mathrm{CBS}$ (kcal/mol)", fontsize=7.2)
    ax.set_title(f"(c) Bland\u2013Altman Agreement ({ba_model} vs CBS)", loc="left", fontsize=8.2, fontweight="bold")
    ax.legend(loc="upper right", fontsize=5.8, frameon=True, framealpha=0.93)
    ax.grid(True, color="0.90", lw=0.4, ls=":")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    return {
        "panel": "f6_c",
        "mean_bias": mean_bias,
        "std_bias": std_bias,
        "offsets_pt": dict(zip(iso_shorts, offsets_pt)),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render standalone Panel F6(c) Bland-Altman plot.")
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
    pdf_path, png_path = ps.save(fig, args.out_dir / "panel_f6_c_bland_altman", dpi=ps.DPI, tight=True, close=True)
    print(f"OK {png_path.name} & {pdf_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
