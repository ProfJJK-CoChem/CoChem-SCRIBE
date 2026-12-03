#!/usr/bin/env python3
"""Layer 3: Modular authentic renderer for Keratin_F1_Authentic (ONIOM interface architecture).

ZERO-COORDINATE-GUESSING POLICY:
- Accepts --raw-oniom-png (pre-rendered molecular snapshot) OR --xyz with
  EXPLICIT --qm-indices (0-based or 1-based via --index-base, default 1).
- Strictly raises ValueError if --xyz is provided without explicit --qm-indices.
- Never guesses ONIOM layer masks from z-coordinates, distances, or atom names.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Set, Tuple

import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import numpy as np

from .._common import BundleState, stamp_bundle_footer, write_figure_manifest


ELEMENT_COLORS = {
    "H": "#d9d9d9",
    "C": "#4d4d4d",
    "N": "#377eb8",
    "O": "#e41a1c",
    "S": "#ff7f00",
    "P": "#984ea3",
    "Ca": "#4daf4a",
}


def parse_index_spec(spec: str, index_base: int = 1) -> Set[int]:
    """Parse comma-separated indices and inclusive ranges like '1-12,18,22-25' into 0-based indices."""
    if not spec or not spec.strip():
        raise ValueError("Explicit --qm-indices must be non-empty; coordinate heuristics are forbidden.")
    indices: Set[int] = set()
    for token in spec.split(","):
        token = token.strip()
        if not token:
            continue
        if "-" in token:
            parts = token.split("-")
            if len(parts) != 2:
                raise ValueError(f"Invalid range token: {token!r}")
            lo, hi = int(parts[0]), int(parts[1])
            if hi < lo:
                raise ValueError(f"Descending range token: {token!r}")
            for v in range(lo, hi + 1):
                idx0 = v - index_base
                if idx0 < 0:
                    raise ValueError(f"Index {v} invalid for index_base={index_base}")
                indices.add(idx0)
        else:
            v = int(token)
            idx0 = v - index_base
            if idx0 < 0:
                raise ValueError(f"Index {v} invalid for index_base={index_base}")
            indices.add(idx0)
    if not indices:
        raise ValueError("Parsed empty QM index set.")
    return indices


def load_xyz(xyz_path: Path) -> Tuple[List[str], np.ndarray]:
    lines = xyz_path.read_text(encoding="utf-8").splitlines()
    if len(lines) < 3:
        raise ValueError(f"Malformed XYZ file: {xyz_path}")
    n_atoms = int(lines[0].strip())
    symbols: List[str] = []
    coords: List[List[float]] = []
    for line in lines[2 : 2 + n_atoms]:
        parts = line.split()
        if len(parts) < 4:
            raise ValueError(f"Malformed XYZ atom line: {line!r}")
        symbols.append(parts[0])
        coords.append([float(parts[1]), float(parts[2]), float(parts[3])])
    if len(symbols) != n_atoms:
        raise ValueError(f"Expected {n_atoms} atoms, found {len(symbols)} in {xyz_path}")
    return symbols, np.asarray(coords, dtype=float)


def render_f1(
    *,
    raw_oniom_png: Path | None = None,
    xyz_path: Path | None = None,
    qm_indices_spec: str | None = None,
    qm2_indices_spec: str | None = None,
    index_base: int = 1,
    out_png: Path = Path("Keratin_F1_Authentic.png"),
    out_pdf: Path = Path("Keratin_F1_Authentic.pdf"),
    title: str = "Keratin–Enamel–Saliva 3-Layer ONIOM Interface (Explicit Layer Partition)",
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
) -> Tuple[Path, Path]:
    if raw_oniom_png is None and xyz_path is None:
        raise ValueError("Must supply either --raw-oniom-png or --xyz with explicit --qm-indices.")

    plt.rcParams.update({"font.family": "DejaVu Sans", "savefig.facecolor": "white"})
    fig, ax = plt.subplots(figsize=(9.5, 6.2), constrained_layout=True)

    if raw_oniom_png is not None:
        img = mpimg.imread(str(raw_oniom_png))
        ax.imshow(img)
        ax.axis("off")
        ax.set_title(title, fontsize=11, fontweight="bold", pad=8)
    else:
        assert xyz_path is not None
        if not qm_indices_spec:
            raise ValueError(
                "GATE-NO-COORDINATE-GUESSING: --xyz requires explicit --qm-indices; "
                "heuristic ONIOM layer assignment is strictly forbidden."
            )
        symbols, coords = load_xyz(xyz_path)
        qm1 = parse_index_spec(qm_indices_spec, index_base=index_base)
        qm2 = parse_index_spec(qm2_indices_spec, index_base=index_base) if qm2_indices_spec else set()
        if max(qm1 | qm2) >= len(symbols):
            raise ValueError(f"QM index exceeds atom count ({len(symbols)}) in {xyz_path}")

        low_idx = [i for i in range(len(symbols)) if i not in qm1 and i not in qm2]
        qm2_only = [i for i in sorted(qm2) if i not in qm1]
        qm1_list = sorted(qm1)

        if low_idx:
            ax.scatter(
                coords[low_idx, 0], coords[low_idx, 2],
                s=18, c="#bdbdbd", alpha=0.45, edgecolors="none",
                label=f"Low / MLFF-xTB Layer (N={len(low_idx)})",
            )
        if qm2_only:
            ax.scatter(
                coords[qm2_only, 0], coords[qm2_only, 2],
                s=42, c="#4292c6", alpha=0.80, edgecolors="#08519c", linewidths=0.5,
                label=f"QM2 Intermediate Layer (N={len(qm2_only)})",
            )
        qm1_colors = [ELEMENT_COLORS.get(symbols[i], "#e7298a") for i in qm1_list]
        ax.scatter(
            coords[qm1_list, 0], coords[qm1_list, 2],
            s=85, c=qm1_colors, alpha=0.98, edgecolors="#111111", linewidths=0.9,
            label=f"QM1 High Layer (explicit indices, N={len(qm1_list)})",
        )
        ax.set_xlabel(r"$x$ ($\mathrm{\AA}$)", fontsize=10)
        ax.set_ylabel(r"$z$ ($\mathrm{\AA}$)", fontsize=10)
        ax.set_aspect("equal", adjustable="datalim")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(True, linestyle=":", alpha=0.35)
        ax.set_title(title, fontsize=11, fontweight="bold", loc="left", pad=8)
        ax.legend(frameon=True, facecolor="white", framealpha=0.92, fontsize=8.5, loc="upper right")

    stamp_bundle_footer(fig, bundle_state, "KER_F1")
    out_png = Path(out_png)
    out_pdf = Path(out_pdf)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    fig.savefig(out_pdf, bbox_inches="tight")
    plt.close(fig)
    write_figure_manifest(
        out_png.parent,
        archetype_id="KER_F1",
        pathway_id="keratin_cure",
        companion_table_id="TK_ATR_5Region",
        png_path=out_png,
        pdf_path=out_pdf,
        datasource_path=xyz_path or raw_oniom_png,
        bundle_state=bundle_state,
        extra={"gate": "GATE-NO-COORDINATE-GUESSING"},
    )
    return out_png, out_pdf


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Keratin_F1_Authentic with explicit ONIOM indices.")
    parser.add_argument("--raw-oniom-png", type=Path, default=None, help="Pre-rendered ONIOM snapshot PNG.")
    parser.add_argument("--xyz", type=Path, default=None, help="Real XYZ geometry file.")
    parser.add_argument("--qm-indices", type=str, default=None, help="Explicit QM1 atom indices (e.g. '1-24,30').")
    parser.add_argument("--qm2-indices", type=str, default=None, help="Optional explicit QM2 atom indices.")
    parser.add_argument("--index-base", type=int, default=1, choices=(0, 1), help="Index base for --qm-indices (default 1).")
    parser.add_argument("--out-png", type=Path, default=Path("Keratin_F1_Authentic.png"))
    parser.add_argument("--out-pdf", type=Path, default=Path("Keratin_F1_Authentic.pdf"))
    args = parser.parse_args()

    p_png, p_pdf = render_f1(
        raw_oniom_png=args.raw_oniom_png,
        xyz_path=args.xyz,
        qm_indices_spec=args.qm_indices,
        qm2_indices_spec=args.qm2_indices,
        index_base=args.index_base,
        out_png=args.out_png,
        out_pdf=args.out_pdf,
    )
    print(f"Wrote {p_png} and {p_pdf}")


if __name__ == "__main__":
    main()
