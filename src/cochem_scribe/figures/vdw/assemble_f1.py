#!/usr/bin/env python3
"""
Layer 3 Assembler: F1 Isomer Gallery v2 (assemble_f1.py).

Assembles hcooh-hsh_F1_modular_v2.png and hcooh-hsh_F1_modular_v2.pdf at exact ACS
double-column 7.0 in width, 300 DPI, STIX serif, Okabe-Ito palette.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .._common import BundleState, stamp_bundle_footer, write_figure_manifest
from .._common import pubstyle as ps
from .panel_f1_gallery import render_f1_gallery


def assemble_f1(
    data_dir: Path | None,
    out_dir: Path,
    *,
    datasource_path: Path | None = None,
    prefix: str = "hcooh-hsh",
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[Path, Path]:
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    ds_path = datasource_path or (out_dir / "f1_f2_datasource.json")
    if not ds_path.is_file() and data_dir is not None:
        ds_path = Path(data_dir) / "f1_f2_datasource.json"

    datasource = json.loads(ds_path.read_text(encoding="utf-8"))
    fig = render_f1_gallery(datasource, fig_width=ps.DOUBLE_COLUMN_IN, fig_height=5.25)
    stamp_bundle_footer(fig, bundle_state, "F1")
    out_base = out_dir / f"{prefix}_F1_modular_v2"
    pdf_path, png_path = ps.save(fig, out_base, dpi=ps.DPI, tight=False, close=True)
    write_figure_manifest(
        out_dir,
        archetype_id="F1",
        pathway_id="vdw_topos",
        companion_table_id="T1A",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=ds_path,
        bundle_state=bundle_state,
    )
    return pdf_path, png_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Layer 3: Assemble F1 v2 Isomer Gallery PNG + PDF.")
    parser.add_argument("--data-dir", required=True, type=Path, help="Input data directory.")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory.")
    parser.add_argument("--datasource", type=Path, default=None, help="Optional f1_f2_datasource.json.")
    parser.add_argument("--prefix", default="hcooh-hsh", help="Output filename prefix.")
    args = parser.parse_args(argv)
    pdf_path, png_path = assemble_f1(args.data_dir, args.out_dir, datasource_path=args.datasource, prefix=args.prefix)
    print(f"OK Layer 3 F1 v2 assembled: {png_path} | {pdf_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
