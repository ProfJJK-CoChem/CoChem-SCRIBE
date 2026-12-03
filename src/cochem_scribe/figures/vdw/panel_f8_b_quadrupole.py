#!/usr/bin/env python3
"""
Layer 2 Panel F8(b): Unobstructed 33S Nuclear Quadrupole chi_aa/bb/cc Bars
with isotopic-shift & tunneling summary in a dedicated footer strip (zero bar overlap!).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from .._common import pubstyle as ps


def render_panel(ax_bars: plt.Axes, ax_footer: plt.Axes | None, data: dict[str, Any]) -> dict[str, Any]:
    """Render Panel F8(b) unobstructed 33S quadrupole bars + dedicated footer strip."""
    conformers = data["f8_ftmw"]["conformers"]
    x_b = np.arange(len(conformers), dtype=float)
    w_b = 0.25

    chi_aa = [float(c["chi_aa_33S_proj_MHz"]) for c in conformers]
    chi_bb = [float(c["chi_bb_33S_proj_MHz"]) for c in conformers]
    chi_cc = [float(c["chi_cc_33S_proj_MHz"]) for c in conformers]

    ax_bars.axhline(0.0, color="0.45", lw=0.65, zorder=1)
    ax_bars.bar(
        x_b - w_b, chi_aa, width=w_b, color=ps.OKABE_ITO["blue"],
        edgecolor="black", lw=0.45, zorder=3, label=r"$\chi_{aa}(^{33}\mathrm{S})$"
    )
    ax_bars.bar(
        x_b, chi_bb, width=w_b, color=ps.OKABE_ITO["orange"],
        edgecolor="black", lw=0.45, zorder=3, label=r"$\chi_{bb}(^{33}\mathrm{S})$"
    )
    ax_bars.bar(
        x_b + w_b, chi_cc, width=w_b, color=ps.OKABE_ITO["bluish_green"],
        edgecolor="black", lw=0.45, zorder=3, label=r"$\chi_{cc}(^{33}\mathrm{S})$"
    )

    ax_bars.set_xticks(x_b)
    ax_bars.set_xticklabels(
        [f"{c['conformer_tag']}\n({c['short_id']})" for c in conformers],
        fontsize=7.3
    )
    ax_bars.set_ylim(-36.0, 48.0)
    ax_bars.set_yticks([-30, -20, -10, 0, 10, 20, 30, 40])
    ax_bars.tick_params(axis="y", labelsize=7.3)
    ax_bars.set_ylabel(r"Projected $^{33}\mathrm{S}\ \chi_{\alpha\alpha}$ (MHz)", fontsize=8.0)
    ax_bars.spines["top"].set_visible(False)
    ax_bars.spines["right"].set_visible(False)
    ax_bars.legend(loc="upper left", fontsize=6.5, frameon=False, ncol=1, handlelength=1.4)
    ax_bars.text(
        0.0, 1.015,
        r"MP2/AutoAux EFG + $\mathrm{revDSD}$/VPT2 $B_0$",
        transform=ax_bars.transAxes,
        fontsize=6.1,
        color="#4B5260",
        ha="left",
        va="bottom",
    )
    ax_bars.set_title(
        r"(b) $^{33}\mathrm{S}$ Quadrupole & Isotopic Shifts",
        loc="left", fontsize=8.6, fontweight="bold", pad=19
    )

    iso0 = conformers[0]
    d34s = iso0["dABC_34S_MHz"][1]
    dhds_b = iso0["dABC_HDS_bound_MHz"][1]
    dhds_f = iso0["dABC_HDS_free_MHz"][1]
    dd2s = iso0["dABC_D2S_MHz"][1]
    dvr_parent = data["f8_ftmw"]["isomer_00_dvr_tunneling"][0]
    v_wag = dvr_parent["V_eff_barrier_kcal"]

    footer_text = (
        rf"$\mathbf{{1t\ (Iso\text{{-}}00)\ \Delta B_0\ Shifts:}}$ "
        rf"$^{{34}}\mathrm{{S}}\ {d34s:+.1f}$ | "
        rf"$\mathrm{{HDS(b)}}\ {dhds_b:+.1f}$ | "
        rf"$\mathrm{{HDS(f)}}\ {dhds_f:+.1f}$ | "
        rf"$\mathrm{{D_2S}}\ {dd2s:+.1f}$ MHz"
        "\n"
        rf"$\mathbf{{1t\ Tunneling\ (1D\text{{-}}DVR):}}$ "
        rf"$V_{{\mathrm{{wag}}}}={v_wag:.2f}$ kcal/mol; "
        r"$a/b$-type unsplit ($<2$ kHz); $\mathrm{HDS(f)}/\mathrm{D_2S}$ quenched"
    )

    if ax_footer is not None:
        ax_footer.axis("off")
        ax_footer.text(
            0.5, 0.5, footer_text,
            transform=ax_footer.transAxes,
            fontsize=6.2,
            color="#222222",
            ha="center",
            va="center",
            linespacing=1.35,
            bbox={"boxstyle": "round,pad=0.35", "facecolor": "#F7F8FA", "edgecolor": "#C6CBD4", "lw": 0.7},
        )

    return {"chi_aa": chi_aa, "chi_bb": chi_bb, "chi_cc": chi_cc, "footer_text": footer_text}


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone Layer 2 renderer for Panel F8(b).")
    ap.add_argument("--datasource", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    ps.use()
    data = json.loads(args.datasource.read_text(encoding="utf-8"))
    fig = plt.figure(figsize=(3.5, 3.8))
    gs = fig.add_gridspec(2, 1, height_ratios=[4.0, 1.15], hspace=0.32)
    ax_b = fig.add_subplot(gs[0])
    ax_f = fig.add_subplot(gs[1])
    render_panel(ax_b, ax_f, data)
    ps.save(fig, args.out_dir / "panel_f8_b_quadrupole", close=True)
    print(f"OK wrote {args.out_dir / 'panel_f8_b_quadrupole.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
