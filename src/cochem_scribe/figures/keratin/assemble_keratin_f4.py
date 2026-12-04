"""Layer 3: Assembler for Keratin_F4_NNCLS_Authentic.png/.pdf."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from .._common import BundleState, stamp_bundle_footer, write_figure_manifest
from .panel_f4_nncls import (
    plot_panel_a_real_mixture_series,
    plot_panel_b_real_50_50_decomposition,
    plot_panel_c_real_calibration,
)


def _plot_from_verified_datasource(axes: np.ndarray, datasource: dict) -> None:
    mixes = datasource.get("nncls_real_mixtures", {}).get("mixtures", [])
    nom = np.array([m["nominal_keratin_wt_pct"] for m in mixes], dtype=float)
    po4 = np.array([m["po4_peak_au"] for m in mixes], dtype=float)
    am1 = np.array([m["amide_i_peak_au"] for m in mixes], dtype=float)
    rec_raw = np.array([m["nnls_raw_ker_fraction_pct"] for m in mixes], dtype=float)
    rec_s1e = np.array([m["nnls_s1e_ker_fraction_pct"] for m in mixes], dtype=float)
    r2_raw = [m["nnls_raw_r2"] for m in mixes]

    axes[0].plot(nom, po4, "o-", color="#d95f02", lw=1.8, label=r"$\nu_3$ PO$_4^{3-}$ peak")
    axes[0].plot(nom, am1, "s-", color="#08519c", lw=1.8, label="Amide I peak")
    axes[0].set_xlabel("Nominal Keratin Loading (wt%)", fontsize=9.5)
    axes[0].set_ylabel("Measured Peak ATR Absorbance (AU)", fontsize=9.5)
    axes[0].set_title("(a) Measured Diagnostic Band Intensities", fontsize=10, fontweight="bold", loc="left", pad=6)
    axes[0].spines["top"].set_visible(False)
    axes[0].spines["right"].set_visible(False)
    axes[0].grid(True, linestyle=":", alpha=0.35)
    axes[0].legend(frameon=True, facecolor="white", fontsize=7.6)

    c_ha = [m["nnls_raw_c_ha"] for m in mixes]
    c_ker = [m["nnls_raw_c_ker"] for m in mixes]
    x = np.arange(len(mixes), dtype=float)
    axes[1].bar(x - 0.18, c_ha, width=0.34, color="#d95f02", label="HAp NN-CLS coeff.")
    axes[1].bar(x + 0.18, c_ker, width=0.34, color="#08519c", label="Keratin NN-CLS coeff.")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([f"{int(w)}%" for w in nom], fontsize=8.4)
    axes[1].set_xlabel("Nominal Keratin Loading (wt%)", fontsize=9.5)
    axes[1].set_ylabel("NN-CLS Endmember Weight", fontsize=9.5)
    axes[1].set_title("(b) Real NN-CLS Endmember Coefficients", fontsize=10, fontweight="bold", loc="left", pad=6)
    axes[1].spines["top"].set_visible(False)
    axes[1].spines["right"].set_visible(False)
    axes[1].grid(True, axis="y", linestyle=":", alpha=0.35)
    axes[1].legend(frameon=True, facecolor="white", fontsize=7.6)

    axes[2].plot([0, 55], [0, 55], color="#888888", ls="--", lw=1.0, label="1:1 Ideal Parity")
    axes[2].plot(nom, rec_raw, "o-", color="#08519c", lw=1.8, ms=6.0, label="NN-CLS [HAp 10-pack + Hair 7-pack]")
    axes[2].plot(nom, rec_s1e, "s--", color="#1b9e77", lw=1.5, ms=5.5, label="NN-CLS [HAp 10-pack + S1E Keratin]")
    for xv, yv, rv in zip(nom, rec_raw, r2_raw):
        axes[2].text(xv, yv + 2.8, f"$R^2$={rv:.2f}", ha="center", va="bottom", fontsize=7.2, color="#08306b")
    axes[2].set_xlim(-2, 55)
    axes[2].set_ylim(-3, 55)
    axes[2].set_xlabel("Nominal Keratin Loading (wt%)", fontsize=9.5)
    axes[2].set_ylabel("NN-CLS Spectral Keratin Fraction (%)", fontsize=9.5)
    axes[2].set_title("(c) Authentic NN-CLS Recovery Across 5 Real Mixtures", fontsize=10, fontweight="bold", loc="left", pad=6)
    axes[2].spines["top"].set_visible(False)
    axes[2].spines["right"].set_visible(False)
    axes[2].grid(True, linestyle=":", alpha=0.35)
    axes[2].legend(frameon=True, facecolor="white", fontsize=7.4, loc="upper left")


def build_f4(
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

    fig, axes = plt.subplots(1, 3, figsize=(16.8, 5.0), constrained_layout=True)
    raw_ready = data_dir is not None and (Path(data_dir) / "20261029-50HA-50Kar-Marv-64scans-10pack.csv").is_file()
    if raw_ready and data_dir is not None:
        plot_panel_a_real_mixture_series(axes[0], Path(data_dir))
        plot_panel_b_real_50_50_decomposition(axes[1], Path(data_dir))
        plot_panel_c_real_calibration(axes[2], Path(data_dir))
    elif datasource is not None and Path(datasource).is_file():
        ds = json.loads(Path(datasource).read_text(encoding="utf-8"))
        _plot_from_verified_datasource(axes, ds)
    else:
        raise FileNotFoundError("Supply either --data-dir with raw mixture CSVs or --datasource keratin_authentic_datasource.json")

    fig.suptitle(
        "Authentic NN-CLS Unmixing of Real Measured Keratin-in-HAp ATR-FTIR Mixtures (1–50 wt% Keratin, Zero Synthetic Data)",
        fontsize=11.5,
        fontweight="bold",
        y=1.03,
    )
    stamp_bundle_footer(fig, bundle_state, "KER_F4")

    png_path = out_dir / "Keratin_F4_NNCLS_Authentic.png"
    pdf_path = out_dir / "Keratin_F4_NNCLS_Authentic.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    write_figure_manifest(
        out_dir,
        archetype_id="KER_F4",
        pathway_id="keratin_cure",
        companion_table_id="TK_ATR_5Region",
        png_path=png_path,
        pdf_path=pdf_path,
        datasource_path=datasource,
        bundle_state=bundle_state,
    )
    return png_path, pdf_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Assemble Keratin_F4_NNCLS_Authentic.png/.pdf.")
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--datasource", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--bundle-state", type=str, default=BundleState.AWAITING_HUMAN_VERIFICATION.value)
    args = ap.parse_args(argv)
    p_png, p_pdf = build_f4(args.data_dir, args.out_dir, datasource=args.datasource, bundle_state=args.bundle_state)
    print(f"Wrote {p_png} and {p_pdf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
