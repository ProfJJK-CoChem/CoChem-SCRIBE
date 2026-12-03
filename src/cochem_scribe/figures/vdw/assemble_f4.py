"""Layer 3 Assembler for Figure F4 (NBO Donor-Acceptor Overlap & Charge Transfer).

Enforces exact 50% / 25% / 25% horizontal layout (``width_ratios=[2.0, 1.0, 1.0]``),
ACS double-column 7.0 in width, 300 DPI (2100 px), STIX serif, Okabe-Ito palette,
and W2-AUDIT visual polish fixes (notch-free 3D VdW shell & clean journal subtitles).
Supports both multi-isomer ``f4_f5_datasource.json`` and authentic native NBO 7
``nbo7_authentic_status.json`` inputs, plus explicit ``bundle_state`` stamping.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from .._common import (
    BundleState,
    load_pubstyle,
    stamp_bundle_footer,
    write_figure_manifest,
)
from . import panel_f4_a_3d, panel_f4_b_e2, panel_f4_c_ct

WIDTH_RATIOS = [2.0, 1.0, 1.0]
FIGSIZE_IN = (7.0, 3.85)


def _draw_native_nbo7_e2(ax: plt.Axes, nbo7_data: dict[str, Any] | None) -> None:
    ps = load_pubstyle()
    if not nbo7_data or nbo7_data.get("status") != "VERIFIED_NATIVE_NBO7":
        ax.set_facecolor("#F8F9FA")
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.0)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.text(
            0.5,
            0.5,
            "PENDING_NATIVE_NBO7\n\nReal NBO 7 $E^{(2)}$\noutput required",
            ha="center",
            va="center",
            fontsize=7.2,
            fontweight="bold",
            color="#8A5A00",
            bbox=dict(boxstyle="round,pad=0.35", fc="#FFF8E7", ec="#D59B00", lw=0.85),
        )
        ax.set_title(r"(b) Native NBO 7 $E^{(2)}$", fontsize=8.2, fontweight="bold", pad=5)
        return

    top = sorted(nbo7_data["e2_interactions"], key=lambda r: r["E2_kcal_mol"], reverse=True)[:5]
    y = np.arange(len(top), dtype=float)
    vals = [r["E2_kcal_mol"] for r in top]
    labels = [f"{r['donor_orbital']}\n→ {r['acceptor_orbital']}" for r in top]
    ax.barh(y, vals, color=ps.OKABE_ITO["blue"], edgecolor="black", lw=0.5)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=6.4)
    ax.invert_yaxis()
    ax.set_xlabel(r"$E^{(2)}$ (kcal/mol)", fontsize=7.6)
    ax.set_title(r"(b) Native NBO 7 $E^{(2)}$", fontsize=8.2, fontweight="bold", pad=5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def _draw_native_nbo7_npa(ax: plt.Axes, nbo7_data: dict[str, Any] | None) -> None:
    ps = load_pubstyle()
    if not nbo7_data or nbo7_data.get("status") != "VERIFIED_NATIVE_NBO7" or nbo7_data.get("q_h2s_me") is None:
        ax.set_facecolor("#F8F9FA")
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.0)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.text(
            0.5,
            0.5,
            "PENDING_NATIVE_NBO7\n\nSigned NPA $q(\\mathrm{H}_2\\mathrm{S})$\noutput required",
            ha="center",
            va="center",
            fontsize=7.2,
            fontweight="bold",
            color="#8A5A00",
            bbox=dict(boxstyle="round,pad=0.35", fc="#FFF8E7", ec="#D59B00", lw=0.85),
        )
        ax.set_title(r"(c) NPA $q(\mathrm{H}_2\mathrm{S})$", fontsize=8.2, fontweight="bold", pad=5)
        return

    q_me = float(nbo7_data["q_h2s_me"])
    col = ps.OKABE_ITO["blue"] if q_me >= 0 else ps.OKABE_ITO["vermillion"]
    ax.axhline(0.0, color="#333333", lw=0.7)
    ax.bar([0], [q_me], width=0.45, color=col, edgecolor="black", lw=0.6)
    ax.set_xticks([0])
    ax.set_xticklabels(["Iso-00"], fontsize=7.4)
    ax.set_ylabel(r"$q(\mathrm{H}_2\mathrm{S})$ (m$e$)", fontsize=7.6)
    ax.set_title(r"(c) NPA $q(\mathrm{H}_2\mathrm{S})$", fontsize=8.2, fontweight="bold", pad=5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def build_figure(
    data_dir: Path | None,
    datasource: dict[str, Any] | None = None,
    *,
    raw_3d_png: Path | None = None,
    nbo7_data: dict[str, Any] | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
    allow_preview_retouch: bool = False,
) -> tuple[plt.Figure, tuple[plt.Axes, plt.Axes, plt.Axes], dict[str, Any]]:
    ps = load_pubstyle()
    ps.use()

    fig, (ax_a, ax_b, ax_c) = plt.subplots(
        1,
        3,
        figsize=FIGSIZE_IN,
        gridspec_kw={"width_ratios": WIDTH_RATIOS, "wspace": 0.24},
    )
    fig.patch.set_facecolor("white")

    panel_a_meta = panel_f4_a_3d.draw(
        ax_a,
        datasource,
        data_dir,
        raw_3d_png=raw_3d_png,
        nbo7_data=nbo7_data,
        bundle_state=bundle_state,
        allow_preview_retouch=allow_preview_retouch,
    )
    ax_a.set_aspect("equal", adjustable="datalim")
    ax_a.set_facecolor("white")

    if datasource and datasource.get("isomers"):
        panel_f4_b_e2.draw(ax_b, datasource, data_dir)
        panel_f4_c_ct.draw(ax_c, datasource, data_dir)
    else:
        _draw_native_nbo7_e2(ax_b, nbo7_data)
        _draw_native_nbo7_npa(ax_c, nbo7_data)

    fig.subplots_adjust(left=0.015, right=0.985, top=0.88, bottom=0.14, wspace=0.28)
    stamp_bundle_footer(fig, bundle_state, "F4")
    return fig, (ax_a, ax_b, ax_c), panel_a_meta


def assemble(
    data_dir: Path | None,
    out_dir: Path,
    *,
    datasource: Path | None = None,
    raw_3d_png: Path | None = None,
    nbo_json: Path | None = None,
    prefix: str = "hcooh-hsh",
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
    allow_preview_retouch: bool = False,
) -> tuple[Path, Path]:
    ps = load_pubstyle()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    ds_path = Path(datasource) if datasource is not None else (out_dir / "f4_f5_datasource.json")
    if not ds_path.is_file() and data_dir is not None:
        cand = Path(data_dir) / "f4_f5_datasource.json"
        if cand.is_file():
            ds_path = cand
    ds_obj = json.loads(ds_path.read_text(encoding="utf-8")) if ds_path.is_file() else None
    nbo_obj = json.loads(Path(nbo_json).read_text(encoding="utf-8")) if nbo_json and Path(nbo_json).is_file() else None

    fig, axes, panel_a_meta = build_figure(
        data_dir,
        ds_obj,
        raw_3d_png=raw_3d_png,
        nbo7_data=nbo_obj,
        bundle_state=bundle_state,
        allow_preview_retouch=allow_preview_retouch,
    )
    titles = [ax.get_title() for ax in axes]
    pdf_path, png_path = ps.save(fig, out_dir / f"{prefix}_F4_modular", dpi=300, tight=False, close=True)
    write_figure_manifest(
        out_dir,
        archetype_id="F4",
        pathway_id="vdw_topos",
        companion_table_id="T3",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=ds_path if ds_path.is_file() else nbo_json,
        bundle_state=bundle_state,
        extra={
            "width_ratios": WIDTH_RATIOS,
            "panel_titles": titles,
            "panel_a_mode": panel_a_meta.get("mode"),
            "image_retouched": bool(panel_a_meta.get("image_retouched", False)),
        },
    )
    return pdf_path, png_path


assemble_f4 = assemble


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Assemble polished modular Figure F4 (50%/25%/25%).")
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--datasource", type=Path, default=None)
    ap.add_argument("--raw-3d-png", type=Path, default=None)
    ap.add_argument("--nbo-json", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--bundle-state", type=str, default=BundleState.AWAITING_HUMAN_VERIFICATION.value)
    args = ap.parse_args(argv)
    pdf_path, png_path = assemble(
        args.data_dir,
        args.out_dir,
        datasource=args.datasource,
        raw_3d_png=args.raw_3d_png,
        nbo_json=args.nbo_json,
        bundle_state=args.bundle_state,
    )
    print(f"OK {png_path.name} & {pdf_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
