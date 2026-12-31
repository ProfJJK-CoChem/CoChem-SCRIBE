"""Layer 3 Assembler for Figure F5 (Interaction Topology: IGMH + QTAIM + Corrected LED).

Enforces exact 50% / 25% / 25% horizontal layout (``width_ratios=[2.0, 1.0, 1.0]``),
ACS double-column 7.0 in width, 300 DPI (2100 px), STIX serif, Okabe-Ito palette,
W2-AUDIT visual polish fixes (notch-free 3D VdW shell & clean ACS subtitles),
and explicit ``bundle_state`` stamping.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt

from .._common import (
    BundleState,
    load_pubstyle,
    stamp_bundle_footer,
    write_figure_manifest,
)
from . import panel_f5_a_3d, panel_f5_b_igmh2d, panel_f5_c_led

WIDTH_RATIOS = [2.0, 1.0, 1.0]
FIGSIZE_IN = (7.0, 3.85)


def build_figure(
    data_dir: Path | None,
    datasource: dict[str, Any],
    *,
    raw_3d_png: Path | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
    allow_preview_retouch: bool = False,
) -> tuple[plt.Figure, tuple[plt.Axes, plt.Axes, plt.Axes], dict[str, Any]]:
    ps = load_pubstyle()
    ps.use()

    fig, (ax_a, ax_b, ax_c) = plt.subplots(
        1,
        3,
        figsize=FIGSIZE_IN,
        gridspec_kw={"width_ratios": WIDTH_RATIOS, "wspace": 0.34},
    )
    fig.patch.set_facecolor("white")

    panel_a_meta = panel_f5_a_3d.draw(
        ax_a,
        datasource,
        data_dir,
        raw_3d_png=raw_3d_png,
        bundle_state=bundle_state,
        allow_preview_retouch=allow_preview_retouch,
    )
    ax_a.set_aspect("equal", adjustable="datalim")
    ax_a.set_facecolor("white")

    panel_f5_b_igmh2d.draw(ax_b, datasource, data_dir)
    panel_f5_c_led.draw(ax_c, datasource, data_dir)

    fig.subplots_adjust(left=0.015, right=0.985, top=0.88, bottom=0.14, wspace=0.38)
    stamp_bundle_footer(fig, bundle_state, "F5")
    return fig, (ax_a, ax_b, ax_c), panel_a_meta


def assemble(
    data_dir: Path | None,
    out_dir: Path,
    *,
    datasource: Path | None = None,
    raw_3d_png: Path | None = None,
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
    ds_obj = json.loads(ds_path.read_text(encoding="utf-8"))

    fig, axes, panel_a_meta = build_figure(
        data_dir,
        ds_obj,
        raw_3d_png=raw_3d_png,
        bundle_state=bundle_state,
        allow_preview_retouch=allow_preview_retouch,
    )
    titles = [ax.get_title() for ax in axes]
    pdf_path, png_path = ps.save(fig, out_dir / f"{prefix}_F5_modular", dpi=300, tight=False, close=True)
    write_figure_manifest(
        out_dir,
        archetype_id="F5",
        pathway_id="vdw_topos",
        companion_table_id="T3",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=ds_path,
        bundle_state=bundle_state,
        extra={
            "width_ratios": WIDTH_RATIOS,
            "panel_titles": titles,
            "panel_a_mode": panel_a_meta.get("mode"),
            "image_retouched": bool(panel_a_meta.get("image_retouched", False)),
        },
    )
    return pdf_path, png_path


assemble_f5 = assemble


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Assemble polished modular Figure F5 (50%/25%/25%).")
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--datasource", type=Path, default=None)
    ap.add_argument("--raw-3d-png", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--bundle-state", type=str, default=BundleState.AWAITING_HUMAN_VERIFICATION.value)
    args = ap.parse_args(argv)
    pdf_path, png_path = assemble(
        args.data_dir,
        args.out_dir,
        datasource=args.datasource,
        raw_3d_png=args.raw_3d_png,
        bundle_state=args.bundle_state,
    )
    print(f"OK {png_path.name} & {pdf_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
