#!/usr/bin/env python3
"""Layer 3 Assembler: Figure F_S3 — 298 K -> 2 K Jet Relaxation Network & Isotopologue Visibility."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt

from .._common import BundleState, stamp_bundle_footer, write_figure_manifest
from .._common import pubstyle as ps
from . import panel_fs3_a_jet_network as p_fs3a
from . import panel_fs3_b_isotopes as p_fs3b
from . import verify_and_extract_vdw_extended as layer1


def load_or_extract(data_dir: Path | None, out_dir: Path, datasource: Path | None = None) -> tuple[dict, Path | None]:
    if datasource is not None and Path(datasource).is_file():
        return json.loads(Path(datasource).read_text(encoding="utf-8")), Path(datasource)
    ds_path = Path(out_dir) / "vdw_extended_datasource.json"
    if ds_path.exists():
        return json.loads(ds_path.read_text(encoding="utf-8")), ds_path
    if data_dir is None:
        raise FileNotFoundError(f"Datasource not found: {ds_path}")
    return layer1.extract_datasource(data_dir, out_dir), ds_path


def assemble(
    data_dir: Path | None,
    out_dir: Path,
    *,
    datasource: Path | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[Path, Path]:
    ps.use()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    data, ds_path = load_or_extract(data_dir, out_dir, datasource=datasource)

    fig, (ax_l, ax_r) = plt.subplots(
        1,
        2,
        figsize=(ps.DOUBLE_COLUMN_IN, 3.85),
        gridspec_kw={"width_ratios": [1.18, 1.0], "wspace": 0.28},
    )
    fig.subplots_adjust(left=0.08, right=0.985, top=0.84, bottom=0.14)

    p_fs3a.render_jet_network(ax_l, data)
    p_fs3b.render_isotopologues(ax_r, data)

    fig.suptitle(
        r"$\mathrm{HCOOH\cdots H_2S}$ Supersonic-Jet Cooling (298 K $\to$ 2 K) & Predicted CP-FTMW Isotopologue Visibility",
        fontsize=10.0,
        y=0.96,
    )

    stamp_bundle_footer(fig, bundle_state, "F_S3")
    pdf_path, png_path = ps.save(fig, out_dir / "F_S3_jet_relaxation_isotopes", dpi=300, tight=False, close=True)
    write_figure_manifest(
        out_dir,
        archetype_id="F_S3",
        pathway_id="vdw_topos",
        companion_table_id="TS3",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=ds_path if ds_path and ds_path.is_file() else None,
        bundle_state=bundle_state,
    )
    return pdf_path, png_path


assemble_fs3 = assemble


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assemble Figure F_S3.")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    pdf_p, png_p = assemble(args.data_dir, args.out_dir)
    print(f"OK {png_p.name} ({png_p.stat().st_size} B) + {pdf_p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
