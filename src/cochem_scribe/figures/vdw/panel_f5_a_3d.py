"""Layer 2 Panel F5(a): 3D Multiwfn IGMH Isosurface & QTAIM Topology Render.

W2-AUDIT visual polish fixes enforced:
  1. Clean ACS journal title: ``"(a) 3D Multiwfn IGMH & QTAIM"`` (all internal
     spec phrases stripped from panel subtitles).
  2. Zero white rectangular mask notch at the bottom of the 3D Multiwfn VdW
     surface:
       - Clean unannotated ``raw_3d_png`` is rendered directly (zero pixel edits).
       - Legacy annotated ``hcooh-hsh_F5_interaction_topology.png`` uses pure
         ``scipy.ndimage`` soft-feathered VdW shell continuation (zero ``cv2``
         dependency, zero hard white rectangular mask notch).
       - Honest ``PENDING`` frame when neither image is supplied.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from .._common import BundleState, load_pubstyle, normalize_bundle_state
from .panel_f4_a_3d import _inpaint_mask_scipy, _soft_clean_box

COLOR_HBOND = "#0072B2"         # Okabe-Ito Blue: 1 deg O-H...S H-bond
COLOR_VDW = "#009E73"           # Okabe-Ito Bluish-Green: 2 deg S-H...O=C / vdW
COLOR_STERIC = "#D55E00"        # Okabe-Ito Vermillion: Ring steric RCP (3,+1)
COLOR_HBOND_DARK = "#004B7A"
COLOR_VDW_DARK = "#006B4F"
COLOR_STERIC_DARK = "#9E4400"

PANEL_TITLE_F5A = "(a) 3D Multiwfn IGMH & QTAIM"


def prepare_clean_f5_3d_image(f5_png: Path) -> np.ndarray:
    """Crop the Multiwfn 3D IGMH/QTAIM render and reconstruct VdW shell smoothly with zero notch."""
    im = np.array(Image.open(f5_png).convert("RGB"))
    crop = im[228:826, 12:695].copy()
    h, w, _ = crop.shape

    sub_top = crop[84:225, 335:372]
    r_t, g_t, b_t = sub_top[..., 0].astype(int), sub_top[..., 1].astype(int), sub_top[..., 2].astype(int)
    arr_top = (r_t > 120) & (g_t < 85) & (b_t < 85) & ((r_t - g_t) > 50)
    crop[84:225, 335:372] = _inpaint_mask_scipy(sub_top, arr_top, radius=2)

    sub_bot = crop[378:482, 365:402]
    r_b, g_b, b_b = sub_bot[..., 0].astype(int), sub_bot[..., 1].astype(int), sub_bot[..., 2].astype(int)
    arr_bot = (g_b > 60) & (r_b < 80) & (b_b < 100) & ((g_b - r_b) > 16)
    crop[378:482, 365:402] = _inpaint_mask_scipy(sub_bot, arr_bot, radius=2)

    _soft_clean_box(crop, 0, 108, 168, 550, shell_rgb=(245, 246, 248))
    _soft_clean_box(crop, 438, 574, 246, 496, shell_rgb=(242, 243, 245))

    pad_t, pad_b, pad_l, pad_r = 125, 115, 22, 22
    canvas = np.full((h + pad_t + pad_b, w + pad_l + pad_r, 3), 255, dtype=np.uint8)
    canvas[pad_t : pad_t + h, pad_l : pad_l + w] = crop
    return canvas


def draw(
    ax: plt.Axes,
    datasource: dict[str, Any] | None = None,
    data_dir: Path | None = None,
    *,
    raw_3d_png: Path | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
    allow_preview_retouch: bool = False,
) -> dict[str, Any]:
    """Render Panel F5(a) onto ``ax``, recording honest ``image_retouched`` provenance."""
    state = normalize_bundle_state(bundle_state)
    # Mode 1: Clean unannotated 3D PNG (authentic path, zero pixel erasing)
    if raw_3d_png is not None and Path(raw_3d_png).is_file():
        img = mpimg.imread(str(raw_3d_png))
        ax.imshow(img, interpolation="nearest")
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#CCCCCC")
            sp.set_linewidth(0.7)
        ax.text(
            0.02,
            0.03,
            "Blue: H-bond (attract.)  •  Green: vdW  •  Red: steric",
            transform=ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=6.4,
            color="#333333",
            bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "#DDDDDD", "alpha": 0.92, "lw": 0.6},
        )
        ax.set_title(PANEL_TITLE_F5A, fontsize=8.4, fontweight="bold", pad=6)
        return {"title": PANEL_TITLE_F5A, "mode": "raw_3d_png", "image_retouched": False, "notch_free": True}

    # Mode 2: Legacy annotated preview retouch (strictly prohibited for PUBLICATION_READY)
    f5_png = (Path(data_dir) / "hcooh-hsh_F5_interaction_topology.png") if data_dir is not None else None
    if f5_png is not None and f5_png.is_file() and datasource and datasource.get("isomers"):
        if state == BundleState.PUBLICATION_READY.value:
            raise ValueError(
                "F5(a) PUBLICATION_READY requires an authentic unmodified raw_3d_png; "
                "pixel retouching of legacy preview images is forbidden."
            )
        if allow_preview_retouch and state != BundleState.AWAITING_HUMAN_VERIFICATION.value:
            raise ValueError(
                f"F5(a) allow_preview_retouch=True is permitted only for "
                f"AWAITING_HUMAN_VERIFICATION, not {state!r}."
            )
        if not allow_preview_retouch:
            raise ValueError(
                "F5(a) legacy preview retouch requires explicit allow_preview_retouch=True "
                "(AWAITING_HUMAN_VERIFICATION only) or an authentic unmodified raw_3d_png."
            )
        img = prepare_clean_f5_3d_image(f5_png)
        h_im, w_im = img.shape[:2]

        iso0 = datasource["isomers"][0]
        rho_oh_s = float(iso0["QTAIM_rho_BCP_au"])
        rho_sh_o = 0.009682
        rho_rcp = 0.007253
        for cp in datasource.get("iso00_qtaim_cps", []):
            if cp.get("contact") == "O3...H6":
                rho_sh_o = float(cp["rho_au"])
            elif cp.get("cp_type") == "(3,+1)":
                rho_rcp = float(cp["rho_au"])

        ax.imshow(img, interpolation="lanczos")
        ax.set_xlim(0, w_im)
        ax.set_ylim(h_im, 0)
        ax.axis("off")

        ax.annotate(
            f"2° S\u2013H$\\cdots$O=C BCP $(3,-1)$\n$\\rho = {rho_sh_o:.4f}$ a.u.",
            xy=(w_im * 0.51, h_im * 0.42),
            xytext=(w_im * 0.02, h_im * 0.03),
            ha="left",
            va="top",
            fontsize=6.3,
            fontweight="bold",
            color=COLOR_VDW_DARK,
            bbox=dict(boxstyle="round,pad=0.20", fc="#F2FBF7", ec=COLOR_VDW, lw=0.85, alpha=0.97),
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.45,head_width=0.25",
                color=COLOR_VDW,
                lw=1.25,
                connectionstyle="arc3,rad=-0.16",
            ),
        )

        ax.annotate(
            f"Ring steric RCP $(3,+1)$\n$\\rho = {rho_rcp:.4f}$ a.u.",
            xy=(w_im * 0.53, h_im * 0.49),
            xytext=(w_im * 0.98, h_im * 0.03),
            ha="right",
            va="top",
            fontsize=6.3,
            fontweight="bold",
            color=COLOR_STERIC_DARK,
            bbox=dict(boxstyle="round,pad=0.20", fc="#FFF7F2", ec=COLOR_STERIC, lw=0.85, alpha=0.97),
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.45,head_width=0.25",
                color=COLOR_STERIC,
                lw=1.25,
                connectionstyle="arc3,rad=0.20",
            ),
        )

        ax.annotate(
            f"1° O\u2013H$\\cdots$S BCP $(3,-1)$\n$\\rho = {rho_oh_s:.4f}$ a.u., $H < 0$",
            xy=(w_im * 0.59, h_im * 0.61),
            xytext=(w_im * 0.98, h_im * 0.97),
            ha="right",
            va="bottom",
            fontsize=6.3,
            fontweight="bold",
            color=COLOR_HBOND_DARK,
            bbox=dict(boxstyle="round,pad=0.20", fc="#F2F8FD", ec=COLOR_HBOND, lw=0.85, alpha=0.97),
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.45,head_width=0.25",
                color=COLOR_HBOND,
                lw=1.25,
                connectionstyle="arc3,rad=-0.16",
            ),
        )

        ax.text(
            0.01,
            0.01,
            "Multiwfn 3D IGMH ($\\delta g^\\mathrm{inter} = 0.0042$ a.u.)\n+ QTAIM & VdW Shell",
            transform=ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=5.5,
            color="#334155",
        )

        ax.set_title(PANEL_TITLE_F5A, fontsize=8.4, fontweight="bold", pad=6)
        return {
            "title": PANEL_TITLE_F5A,
            "mode": "polished_multiwfn_3d",
            "image_retouched": True,
            "notch_free": True,
            "image_shape": img.shape,
        }

    # Mode 3: Honest PENDING placeholder
    ax.set_facecolor("#F8F9FA")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#CCCCCC")
        sp.set_linewidth(0.7)
    ax.text(
        0.5,
        0.54,
        "PENDING: Raw 3D IGMH / QTAIM Render\n(--raw-3d-png <clean_unannotated_render.png>)",
        ha="center",
        va="center",
        fontsize=8.0,
        fontweight="bold",
        color="#555555",
        bbox=dict(boxstyle="round,pad=0.42", fc="#FFF8E7", ec="#D59B00", lw=0.9),
    )
    ax.set_title(PANEL_TITLE_F5A, fontsize=8.4, fontweight="bold", pad=6)
    return {"title": PANEL_TITLE_F5A, "mode": "pending", "image_retouched": False, "notch_free": True}


def render_panel_f5_a(
    ax: plt.Axes,
    *,
    raw_3d_png: Path | None = None,
    datasource: dict[str, Any] | None = None,
    data_dir: Path | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
    allow_preview_retouch: bool = False,
) -> dict[str, Any]:
    """Alias matching W4-B signature."""
    return draw(
        ax,
        datasource=datasource,
        data_dir=data_dir,
        raw_3d_png=raw_3d_png,
        bundle_state=bundle_state,
        allow_preview_retouch=allow_preview_retouch,
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Standalone preview for Panel F5(a).")
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--datasource", type=Path, default=None)
    ap.add_argument("--raw-3d-png", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args(argv)

    ps = load_pubstyle()
    ps.use()
    ds = json.loads(args.datasource.read_text(encoding="utf-8")) if args.datasource and args.datasource.is_file() else None
    fig, ax = plt.subplots(figsize=(3.5, 3.6))
    draw(ax, ds, args.data_dir, raw_3d_png=args.raw_3d_png)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out_dir / "panel_f5_a_3d.png", dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
