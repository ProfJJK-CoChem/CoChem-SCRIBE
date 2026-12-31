"""Layer 2 Panel F4(a): 3D Multiwfn Frontier Orbital / Native NBO 7 & VdW Render.

W2-AUDIT visual polish fixes enforced:
  1. Clean ACS journal title: ``"(a) 3D Multiwfn Orbitals & VdW Shell"``
     (or ``"(a) Native NBO 7 Donor–Acceptor Overlap"`` for native NBO 7 runs);
     all internal spec phrases (such as corner-callout or color-palette notes)
     are stripped from panel subtitles.
  2. Zero white rectangular mask notch at the bottom of the 3D Multiwfn VdW
     surface:
       - When a clean unannotated ``raw_3d_png`` is supplied (W4-B authentic
         mode), it is rendered verbatim with zero pixel modification.
       - When polishing a legacy annotated ``hcooh-hsh_F4_nbo_overlap.png``
         preview, pure ``scipy.ndimage`` soft-feathered VdW shell continuation
         and nearest-valid-pixel inpainting reconstruct the translucent surface
         smoothly with zero white rectangular notch and zero ``cv2`` dependency.
       - If neither image is present, renders an honest ``PENDING`` placeholder.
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
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter

from .._common import BundleState, load_pubstyle, normalize_bundle_state

COLOR_PRIMARY = "#0072B2"       # Okabe-Ito Blue: 1 deg n_S(3p) -> sigma*(O-H)
COLOR_SECONDARY = "#E69F00"     # Okabe-Ito Orange: 2 deg n_O=C -> sigma*(S-H)
COLOR_PRIMARY_DARK = "#004B7A"
COLOR_SECONDARY_DARK = "#8A5200"

PANEL_TITLE_F4A = "(a) 3D Multiwfn Orbitals & VdW Shell"
PANEL_TITLE_F4A_NATIVE = "(a) Native NBO 7 Donor–Acceptor Overlap"


def _inpaint_mask_scipy(region: np.ndarray, mask: np.ndarray, radius: int = 2) -> np.ndarray:
    """Fill masked pixels from nearest unmasked pixels + light Gaussian blend (pure SciPy)."""
    if not np.any(mask):
        return region
    dilated = binary_dilation(mask, structure=np.ones((2 * radius + 1, 2 * radius + 1), dtype=bool))
    if np.all(dilated):
        return region
    _, nearest = distance_transform_edt(dilated, return_distances=True, return_indices=True)
    filled = region[nearest[0], nearest[1]].astype(np.float32)
    smoothed = np.stack([gaussian_filter(filled[..., c], sigma=1.4) for c in range(3)], axis=-1)
    alpha = gaussian_filter(dilated.astype(np.float32), sigma=1.2)[..., None]
    out = alpha * smoothed + (1.0 - alpha) * region.astype(np.float32)
    return np.clip(out, 0, 255).astype(np.uint8)


def _soft_clean_box(
    crop: np.ndarray,
    y0: int,
    y1: int,
    x0: int,
    x1: int,
    shell_rgb: tuple[int, int, int] = (242, 243, 245),
) -> None:
    """Reconstruct translucent VdW shell smoothly across a legacy text box (zero white notch)."""
    h, w, _ = crop.shape
    y0, y1 = max(0, y0), min(h, y1)
    x0, x1 = max(0, x0), min(w, x1)
    if y1 <= y0 or x1 <= x0:
        return

    lx = max(0, x0 - 4)
    rx = min(w - 1, x1 + 4)
    left_col = crop[y0:y1, lx, :].astype(np.float32)
    right_col = crop[y0:y1, rx, :].astype(np.float32)

    shell = np.array(shell_rgb, dtype=np.float32)
    for col in (left_col, right_col):
        chroma = col.max(axis=1) - col.min(axis=1)
        dark = col.mean(axis=1) < 220.0
        bad = (chroma > 18.0) | dark
        col[bad] = shell

    left_col = np.stack([gaussian_filter(left_col[:, c], sigma=5.0) for c in range(3)], axis=-1)
    right_col = np.stack([gaussian_filter(right_col[:, c], sigma=5.0) for c in range(3)], axis=-1)

    t = np.linspace(0.0, 1.0, x1 - x0, dtype=np.float32)[None, :, None]
    patch = (1.0 - t) * left_col[:, None, :] + t * right_col[:, None, :]

    mask = np.zeros((h, w), dtype=np.float32)
    mask[y0:y1, x0:x1] = 1.0
    alpha = gaussian_filter(mask, sigma=5.5)[..., None]

    buf = crop.astype(np.float32)
    buf[y0:y1, x0:x1] = patch
    pad = 12
    by0, by1 = max(0, y0 - pad), min(h, y1 + pad)
    bx0, bx1 = max(0, x0 - pad), min(w, x1 + pad)
    buf[by0:y0, x0:x1] = patch[0:1, :, :]
    buf[y1:by1, x0:x1] = patch[-1:, :, :]
    buf[y0:y1, bx0:x0] = patch[:, 0:1, :]
    buf[y0:y1, x1:bx1] = patch[:, -1:, :]

    crop[:] = np.clip(alpha * buf + (1.0 - alpha) * crop.astype(np.float32), 0, 255).astype(np.uint8)


def prepare_clean_f4_3d_image(f4_png: Path) -> np.ndarray:
    """Crop the Multiwfn 3D orbital render and reconstruct VdW shell smoothly with zero white notch."""
    im = np.array(Image.open(f4_png).convert("RGB"))
    crop = im[208:862, 10:745].copy()
    h, w, _ = crop.shape

    sub_top = crop[100:255, 348:388]
    r_t, g_t, b_t = sub_top[..., 0].astype(int), sub_top[..., 1].astype(int), sub_top[..., 2].astype(int)
    arr_top = (r_t > 150) & (g_t < 150) & (b_t < 115) & ((r_t - b_t) > 55)
    crop[100:255, 348:388] = _inpaint_mask_scipy(sub_top, arr_top, radius=2)

    sub_bot = crop[405:525, 380:428]
    r_b, b_b = sub_bot[..., 0].astype(int), sub_bot[..., 2].astype(int)
    arr_bot = (b_b > 100) & (r_b < 115) & ((b_b - r_b) > 40)
    crop[405:525, 380:428] = _inpaint_mask_scipy(sub_bot, arr_bot, radius=2)

    _soft_clean_box(crop, 0, 122, 196, 528, shell_rgb=(244, 245, 247))
    _soft_clean_box(crop, 480, 622, 232, 520, shell_rgb=(241, 242, 244))

    pad_t, pad_b, pad_l, pad_r = 95, 95, 22, 22
    canvas = np.full((h + pad_t + pad_b, w + pad_l + pad_r, 3), 255, dtype=np.uint8)
    canvas[pad_t : pad_t + h, pad_l : pad_l + w] = crop
    return canvas


def draw(
    ax: plt.Axes,
    datasource: dict[str, Any] | None = None,
    data_dir: Path | None = None,
    *,
    raw_3d_png: Path | None = None,
    nbo7_data: dict[str, Any] | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
    allow_preview_retouch: bool = False,
) -> dict[str, Any]:
    """Render Panel F4(a) onto ``ax``, recording honest ``image_retouched`` provenance."""
    state = normalize_bundle_state(bundle_state)
    # Mode 1: Direct unannotated 3D PNG (authentic path, zero pixel erasing)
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
        title = PANEL_TITLE_F4A_NATIVE if nbo7_data is not None else PANEL_TITLE_F4A
        ax.set_title(title, fontsize=8.4, fontweight="bold", pad=6)
        if nbo7_data and nbo7_data.get("status") == "VERIFIED_NATIVE_NBO7":
            top_e2 = sorted(nbo7_data["e2_interactions"], key=lambda r: r["E2_kcal_mol"], reverse=True)[:2]
            lines = [
                f"{r['donor_orbital']} → {r['acceptor_orbital']}: $E^{{(2)}}={r['E2_kcal_mol']:.2f}$ kcal/mol"
                for r in top_e2
            ]
            if nbo7_data.get("q_h2s_me") is not None:
                lines.append(f"$q(\\mathrm{{H}}_2\\mathrm{{S}}) = {nbo7_data['q_h2s_me']:+.1f}$ m$e$")
            ax.text(
                0.02,
                0.03,
                "\n".join(lines),
                transform=ax.transAxes,
                ha="left",
                va="bottom",
                fontsize=6.8,
                color=COLOR_PRIMARY_DARK,
                bbox={"boxstyle": "round,pad=0.22", "fc": "white", "ec": COLOR_PRIMARY, "alpha": 0.95, "lw": 0.7},
            )
        return {"title": title, "mode": "raw_3d_png", "image_retouched": False, "notch_free": True}

    # Mode 2: Legacy annotated preview retouch (strictly prohibited for PUBLICATION_READY)
    f4_png = (Path(data_dir) / "hcooh-hsh_F4_nbo_overlap.png") if data_dir is not None else None
    if f4_png is not None and f4_png.is_file() and datasource and datasource.get("isomers"):
        if state == BundleState.PUBLICATION_READY.value:
            raise ValueError(
                "F4(a) PUBLICATION_READY requires an authentic unmodified raw_3d_png; "
                "pixel retouching of legacy preview images is forbidden."
            )
        if allow_preview_retouch and state != BundleState.AWAITING_HUMAN_VERIFICATION.value:
            raise ValueError(
                f"F4(a) allow_preview_retouch=True is permitted only for "
                f"AWAITING_HUMAN_VERIFICATION, not {state!r}."
            )
        if not allow_preview_retouch:
            raise ValueError(
                "F4(a) legacy preview retouch requires explicit allow_preview_retouch=True "
                "(AWAITING_HUMAN_VERIFICATION only) or an authentic unmodified raw_3d_png."
            )
        img = prepare_clean_f4_3d_image(f4_png)
        h_im, w_im = img.shape[:2]

        iso0 = datasource["isomers"][0]
        e2_pri = float(iso0["E2_primary_kcal"])
        e2_sec = float(iso0["E2_secondary_kcal"])

        ax.imshow(img, interpolation="lanczos")
        ax.set_xlim(0, w_im)
        ax.set_ylim(h_im, 0)
        ax.axis("off")

        ax.text(
            w_im * 0.785,
            h_im * 0.532,
            r"$\mathbf{H_2S}$",
            ha="center",
            va="center",
            fontsize=7.6,
            color="#111111",
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#7A4B00", lw=0.75, alpha=0.96),
            zorder=8,
        )

        ax.annotate(
            f"2° Back-donation: $n_\\mathrm{{O=C}} \\rightarrow \\sigma^*_\\mathrm{{S-H}}$\n($E^{{(2)}} = {e2_sec:.1f}$ kcal/mol)",
            xy=(w_im * 0.50, h_im * 0.37),
            xytext=(w_im * 0.02, h_im * 0.04),
            ha="left",
            va="top",
            fontsize=6.5,
            fontweight="bold",
            color=COLOR_SECONDARY_DARK,
            bbox=dict(boxstyle="round,pad=0.22", fc="#FFFBF2", ec=COLOR_SECONDARY, lw=0.85, alpha=0.97),
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.45,head_width=0.25",
                color=COLOR_SECONDARY,
                lw=1.25,
                connectionstyle="arc3,rad=-0.16",
            ),
        )

        ax.annotate(
            f"1° Primary: $n_\\mathrm{{S}}(3p) \\rightarrow \\sigma^*_\\mathrm{{O-H}}$\n($E^{{(2)}} = {e2_pri:.1f}$ kcal/mol)",
            xy=(w_im * 0.56, h_im * 0.60),
            xytext=(w_im * 0.98, h_im * 0.96),
            ha="right",
            va="bottom",
            fontsize=6.5,
            fontweight="bold",
            color=COLOR_PRIMARY_DARK,
            bbox=dict(boxstyle="round,pad=0.22", fc="#F2F8FD", ec=COLOR_PRIMARY, lw=0.85, alpha=0.97),
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.45,head_width=0.25",
                color=COLOR_PRIMARY,
                lw=1.25,
                connectionstyle="arc3,rad=-0.18",
            ),
        )

        ax.text(
            0.01,
            0.01,
            "Multiwfn 3D Orbitals ($\\pm 0.042$ a.u.)\n+ VdW ($\\rho = 0.0022$ a.u.)",
            transform=ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=5.6,
            color="#334155",
        )

        ax.set_title(PANEL_TITLE_F4A, fontsize=8.4, fontweight="bold", pad=6)
        return {
            "title": PANEL_TITLE_F4A,
            "mode": "polished_multiwfn_3d",
            "image_retouched": True,
            "notch_free": True,
            "image_shape": img.shape,
        }

    # Mode 3: Honest PENDING placeholder when no 3D render is staged yet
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
        "PENDING: Native NBO 7 3D Orbital Render\n(--raw-3d-png <clean_unannotated_render.png>)",
        ha="center",
        va="center",
        fontsize=8.0,
        fontweight="bold",
        color="#555555",
        bbox=dict(boxstyle="round,pad=0.42", fc="#FFF8E7", ec="#D59B00", lw=0.9),
    )
    ax.text(
        0.98,
        0.03,
        "STATUS: PENDING_NATIVE_NBO7",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=6.6,
        fontweight="bold",
        color="#8A5A00",
        bbox=dict(boxstyle="round,pad=0.20", fc="#FFF8E7", ec="#D59B00", alpha=0.95, lw=0.7),
    )
    ax.set_title(PANEL_TITLE_F4A_NATIVE, fontsize=8.4, fontweight="bold", pad=6)
    return {"title": PANEL_TITLE_F4A_NATIVE, "mode": "pending", "image_retouched": False, "notch_free": True}


def render_panel_f4_a(
    ax: plt.Axes,
    *,
    raw_3d_png: Path | None = None,
    nbo7_data: dict[str, Any] | None = None,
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
        nbo7_data=nbo7_data,
        bundle_state=bundle_state,
        allow_preview_retouch=allow_preview_retouch,
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Standalone preview for Panel F4(a).")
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
    fig.savefig(args.out_dir / "panel_f4_a_3d.png", dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
