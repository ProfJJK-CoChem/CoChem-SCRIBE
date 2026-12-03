"""
Layer 2 Panel Script: F2(a) Multi-Level Energy Ladder (panel_f2_a_ladder.py).

Renders the real HCOOH...H2S multi-level energy ladder (GFN2-xTB -> DLPNO-CCSD(T1)/CBS)
with open Delta E_0 circles, subtle shaded 1.0-1.5 kcal/mol supersonic-jet relaxation
band, and non-overlapping right-hand leader lines.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from .._common import pubstyle as ps


def _spread_y(values: list[float], min_gap: float, y_lo: float, y_hi: float) -> list[float]:
    """Deterministic 1D non-overlapping label placement preserving monotonic order."""
    n = len(values)
    if n == 0:
        return []
    pos = list(values)
    # Forward pass to enforce minimum spacing
    for i in range(1, n):
        if pos[i] - pos[i - 1] < min_gap:
            pos[i] = pos[i - 1] + min_gap
    # Shift back if upper bound exceeded
    if pos[-1] > y_hi:
        shift = pos[-1] - y_hi
        pos = [p - shift for p in pos]
        for i in range(n - 2, -1, -1):
            if pos[i + 1] - pos[i] < min_gap:
                pos[i] = pos[i + 1] - min_gap
    # Recenter clusters gently toward original mean while respecting min_gap
    if pos[0] < y_lo:
        shift = y_lo - pos[0]
        pos = [p + shift for p in pos]
    return pos


def render_f2_a_ladder(ax, datasource: dict[str, Any]) -> None:
    """Draw Panel (a): Multi-level conformational energy ladder onto `ax`."""
    levels = datasource["ladder_levels"]
    isomers = datasource["isomers"]
    n_lev = len(levels)

    # Collect finite energy bounds
    all_vals: list[float] = []
    for iso in isomers:
        for lev in levels:
            ev = iso["energies"].get(lev["key"], {})
            for k in ("dE_e_kcal", "dE_0_kcal"):
                v = ev.get(k)
                if v is not None and np.isfinite(v):
                    all_vals.append(float(v))
    y_min = min(0.0, min(all_vals)) - 0.50
    y_max = max(all_vals) + 0.65
    ax.set_ylim(y_min, y_max)

    # Subtle shaded 1.0-1.5 kcal/mol supersonic-jet relaxation band
    ax.axhspan(1.0, 1.5, facecolor="#56B4E9", alpha=0.16, zorder=0)
    ax.axhline(1.0, color="#0072B2", lw=0.55, ls="--", alpha=0.45, zorder=1)
    ax.axhline(1.5, color="#0072B2", lw=0.55, ls="--", alpha=0.45, zorder=1)
    ax.text(
        0.5 * (n_lev - 1),
        1.25,
        "Supersonic-jet relaxation (1.0\u20131.5 kcal/mol)",
        ha="center",
        va="center",
        fontsize=6.3,
        fontstyle="italic",
        color="#005282",
        zorder=2,
    )

    bar_w = 0.52
    zpe_dx = 0.085

    for j, lev in enumerate(levels):
        lkey = lev["key"]
        is_search = j == 0 and lkey == "GFN2-xTB"
        for iso in isomers:
            fam = ps.motif_key(iso["motif_family"])
            col = ps.GREY_SEARCH if is_search else ps.PALETTE[fam]
            ev = iso["energies"].get(lkey, {})
            de_e = ev.get("dE_e_kcal")
            de_0 = ev.get("dE_0_kcal")
            if de_e is not None and np.isfinite(de_e):
                ax.hlines(de_e, j - bar_w / 2.0, j + bar_w / 2.0, colors=col, lw=2.0, zorder=3, capstyle="butt")
            if de_0 is not None and np.isfinite(de_0):
                ax.plot(
                    j + bar_w / 2.0 + zpe_dx,
                    de_0,
                    ls="none",
                    marker="o",
                    ms=3.3,
                    mfc="white",
                    mec=col,
                    mew=0.85,
                    zorder=4,
                    clip_on=False,
                )
        if j < n_lev - 1:
            next_key = levels[j + 1]["key"]
            for iso in isomers:
                fam = ps.motif_key(iso["motif_family"])
                col = ps.GREY_SEARCH if is_search else ps.PALETTE[fam]
                v1 = iso["energies"].get(lkey, {}).get("dE_e_kcal")
                v2 = iso["energies"].get(next_key, {}).get("dE_e_kcal")
                if v1 is not None and v2 is not None and np.isfinite(v1) and np.isfinite(v2):
                    ax.plot(
                        [j + bar_w / 2.0, j + 1 - bar_w / 2.0],
                        [v1, v2],
                        color=col,
                        lw=0.55,
                        alpha=0.72,
                        zorder=2,
                    )

    # Non-overlapping right-hand leader lines sorted monotonically by final level energy
    last_key = levels[-1]["key"]
    right_items: list[tuple[float, str, str]] = []
    for iso in isomers:
        v = iso["energies"].get(last_key, {}).get("dE_e_kcal")
        if v is not None and np.isfinite(v):
            fam = ps.motif_key(iso["motif_family"])
            right_items.append((float(v), iso["short_label"], ps.PALETTE[fam]))
    right_items.sort(key=lambda t: t[0])

    raw_ys = [t[0] for t in right_items]
    spread_ys = _spread_y(raw_ys, min_gap=0.58, y_lo=y_min + 0.35, y_hi=y_max - 0.30)

    x_start = (n_lev - 1) + bar_w / 2.0 + 2.0 * zpe_dx + 0.04
    x_elbow = x_start + 0.16
    x_text = x_elbow + 0.08
    for (v, lbl, col), yp in zip(right_items, spread_ys):
        ax.plot(
            [x_start, x_elbow, x_text - 0.03],
            [v, yp, yp],
            color="0.45",
            lw=0.50,
            zorder=2.5,
            clip_on=False,
        )
        ax.text(
            x_text,
            yp,
            lbl,
            ha="left",
            va="center",
            fontsize=6.6,
            color="#1A1A1A",
            zorder=5,
            clip_on=False,
        )

    ax.set_xlim(-0.48, (n_lev - 1) + 1.95)
    ax.set_xticks(range(n_lev))
    tick_labels = []
    for j, lev in enumerate(levels):
        if j == 0 and lev["key"] == "GFN2-xTB":
            tick_labels.append("GFN2-xTB (search)")
        else:
            tick_labels.append(lev["label"])
    ax.set_xticklabels(
        tick_labels,
        rotation=28,
        ha="right",
        rotation_mode="anchor",
        fontsize=6.9,
        fontweight="bold",
    )
    if levels and levels[0]["key"] == "GFN2-xTB":
        ax.get_xticklabels()[0].set_color(ps.GREY_SEARCH)

    ax.set_ylabel(r"$\Delta E$ (kcal/mol)", fontsize=8.4)
    ax.tick_params(axis="x", length=0)
    ax.tick_params(axis="y", labelsize=7.5)
    ax.spines["bottom"].set_visible(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="0.90", lw=0.45, ls=":")
    ax.set_title(
        rf"(a) {datasource['complex_name']} Multi-Level Conformational Energy Ladder",
        loc="left",
        fontsize=8.3,
        fontweight="bold",
        pad=8,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Layer 2: Render standalone F2(a) Energy Ladder panel.")
    parser.add_argument("--data-dir", required=True, type=Path, help="Input data directory.")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory.")
    parser.add_argument("--datasource", type=Path, default=None, help="Optional path to f1_f2_datasource.json.")
    args = parser.parse_args(argv)

    ds_path = args.datasource or (args.out_dir / "f1_f2_datasource.json")
    if not ds_path.is_file():
        from .verify_and_extract_f1_f2 import extract_f1_f2_datasource

        ds_path = extract_f1_f2_datasource(args.data_dir, args.out_dir)

    ps.use()
    datasource = json.loads(ds_path.read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(5.0, 3.6))
    render_f2_a_ladder(ax, datasource)
    fig.subplots_adjust(left=0.11, right=0.96, top=0.90, bottom=0.22)
    out_png = args.out_dir / "panel_f2_a_ladder.png"
    fig.savefig(out_png, dpi=ps.DPI)
    plt.close(fig)
    print(f"OK Layer 2 panel F2(a): {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
