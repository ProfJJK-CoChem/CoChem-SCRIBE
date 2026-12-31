"""Layer 3: Assembler for Keratin_Fig02A_Authentic.png/.pdf."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from .._common import BundleState, stamp_bundle_footer, write_figure_manifest
from .panel_fig02a_packing import (
    plot_panel_a_hair_packing,
    plot_panel_b_hap_packing,
    plot_panel_c_saturation,
)


def _plot_from_verified_datasource(axes: np.ndarray, datasource: dict) -> None:
    """Render authentic packing saturation curves directly from verified JSON datasource."""
    hair = datasource.get("hair_packing_series", [])
    hap = datasource.get("hap_packing_series", [])

    # Panel (a): Hair Amide I & Fingerprint max progression from verified JSON
    hx = [r["pack"] for r in hair]
    ham1 = [r["amide_i_peak_au"] for r in hair]
    hmax = [r["max_900_1800_au"] for r in hair]
    axes[0].plot(hx, hmax, "s-", color="#08519c", lw=1.8, ms=5.5, label="Hair max (900–1800 cm$^{-1}$)")
    axes[0].plot(hx, ham1, "^--", color="#4292c6", lw=1.5, ms=5.5, label="Hair Amide I peak")
    axes[0].set_xlabel("Hair Pack Number", fontsize=9.5)
    axes[0].set_ylabel("Peak ATR Absorbance (AU)", fontsize=9.5)
    axes[0].set_title("(a) Hair Keratin Packing Peaks (1–7 Pack)", fontsize=10, fontweight="bold", loc="left", pad=6)
    axes[0].spines["top"].set_visible(False)
    axes[0].spines["right"].set_visible(False)
    axes[0].grid(True, linestyle=":", alpha=0.35)
    axes[0].legend(frameon=True, facecolor="white", fontsize=7.6)

    # Panel (b): HAp PO4 nu3 peak stability across 10 packs
    ax_b = axes[1]
    px = [r["pack"] for r in hap]
    ppo4 = [r["po4_nu3_peak_au"] for r in hap]
    ax_b.plot(px, ppo4, "o-", color="#d95f02", lw=1.8, ms=5.5, label=r"HAp $\nu_3$ PO$_4^{3-}$")
    ax_b.set_ylim(0.0, 1.15)
    ax_b.set_xlabel("HAp Pack Number", fontsize=9.5)
    ax_b.set_ylabel("Peak ATR Absorbance (AU)", fontsize=9.5)
    ax_b.set_title("(b) Synthetic HAp Packing Peaks (1–10 Pack)", fontsize=10, fontweight="bold", loc="left", pad=6)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.grid(True, linestyle=":", alpha=0.35)
    ax_b.legend(frameon=True, facecolor="white", fontsize=7.6)

    # Panel (c): Combined optical-contact saturation overlay
    ax_c = axes[2]
    ax_c.plot(px, ppo4, "o-", color="#d95f02", lw=1.8, ms=5.5, label=r"HAp $\nu_3$ PO$_4^{3-}$ (1020 cm$^{-1}$)")
    ax_c.plot(hx, hmax, "s-", color="#08519c", lw=1.8, ms=5.5, label=r"Hair max (1216 cm$^{-1}$)")
    ax_c.plot(hx, ham1, "^--", color="#4292c6", lw=1.5, ms=5.5, label="Hair Amide I")
    ax_c.axvspan(4.8, 7.2, color="#deebf7", alpha=0.55, zorder=0)
    ax_c.set_xlim(0.5, 10.5)
    ax_c.set_ylim(0.0, 1.15)
    ax_c.set_xlabel("Sequential ATR Anvil Pack Number", fontsize=9.5)
    ax_c.set_ylabel("Peak ATR Absorbance (AU)", fontsize=9.5)
    ax_c.set_title("(c) Optical Contact Saturation (Verified Peaks)", fontsize=10, fontweight="bold", loc="left", pad=6)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.grid(True, linestyle=":", alpha=0.35)
    ax_c.legend(frameon=True, facecolor="white", fontsize=7.6, loc="lower right")


def build_fig02a(
    data_dir: Path | None,
    out_dir: Path,
    *,
    datasource: Path | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> tuple[Path, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.edgecolor": "#333333",
            "axes.linewidth": 0.9,
            "savefig.facecolor": "white",
        }
    )

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.9), constrained_layout=True)
    raw_ready = data_dir is not None and (Path(data_dir) / "20261015_keratin_Farid_32-1pack.csv").is_file()
    if raw_ready and data_dir is not None:
        plot_panel_a_hair_packing(axes[0], Path(data_dir))
        plot_panel_b_hap_packing(axes[1], Path(data_dir))
        plot_panel_c_saturation(axes[2], Path(data_dir))
    elif datasource is not None and Path(datasource).is_file():
        ds = json.loads(Path(datasource).read_text(encoding="utf-8"))
        _plot_from_verified_datasource(axes, ds)
    else:
        raise FileNotFoundError("Supply either --data-dir with raw packing CSVs or --datasource keratin_authentic_datasource.json")

    fig.suptitle(
        "Diamond ATR-FTIR Optical Contact Packing Series: Real Measured Hair Keratin (1–7 Pack) & Synthetic HAp (1–10 Pack)",
        fontsize=11.5,
        fontweight="bold",
        y=1.03,
    )
    stamp_bundle_footer(fig, bundle_state, "KER_FIG02A")

    png_path = out_dir / "Keratin_Fig02A_Authentic.png"
    pdf_path = out_dir / "Keratin_Fig02A_Authentic.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    write_figure_manifest(
        out_dir,
        archetype_id="KER_FIG02A",
        pathway_id="keratin_cure",
        companion_table_id="TK_ATR_5Region",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=datasource,
        bundle_state=bundle_state,
    )
    return png_path, pdf_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Assemble Keratin_Fig02A_Authentic.png/.pdf.")
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--datasource", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--bundle-state", type=str, default=BundleState.AWAITING_HUMAN_VERIFICATION.value)
    args = ap.parse_args(argv)
    p_png, p_pdf = build_fig02a(args.data_dir, args.out_dir, datasource=args.datasource, bundle_state=args.bundle_state)
    print(f"Wrote {p_png} and {p_pdf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
