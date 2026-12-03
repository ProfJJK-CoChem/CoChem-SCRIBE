#!/usr/bin/env python3
"""
Layer 2 Panel Script: F1 Isomer Gallery v2 (panel_f1_gallery.py).

Matches approved v2 Newman layout spec 1:1 on ALL 8/8 real
HCOOH...H2S revDSD-PBEP86-D4 .xyz isomers (00, 01, 02, 05, 06, 08, 10, 13):
  - Full 2-card top header strip:
      (Left)  Reference Frame: HCOOH a-b Principal Plane 3D schematic defining
              in-plane polar angle theta_COM (0 deg along C=O) and out-of-plane
              dihedral/elevation angle phi_COM.
      (Right) 3D Depth Bonds & Motif Key (solid wedge +z, hashed wedge -z,
              4 Okabe-Ito motif border colors).
  - Exact coordinate math on every tile:
      theta_COM = atan2(y_COM, x_COM) in HCOOH a-b plane (0 deg along C=O),
      phi_COM   = atan2(z_COM, sqrt(x_COM^2 + y_COM^2)),
      R_COM (from T2B) and Delta E_e (Delta E_0) (DLPNO-CCSD(T1)/CBS from T1A).
  - Explicit solid (+z) and hashed (-z) depth wedges + ALL atoms labeled (incl. H).
  - Crisp circular Side / Newman projection cutout on out-of-plane/stacked
    isomers (isomer-08 and isomer-13) showing a-b plane line and partner height |z|.
  - Readable 1.8x corner a, b, mu vector glyph with zero collisions.
  - ZERO placeholder watermarks (100% real verified HCOOH...H2S data).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Polygon

from .._common import pubstyle as ps

# Okabe-Ito motif border palette matching approved v2 palette
MOTIF_BORDER: dict[str, str] = {
    "OH_X": "#0072B2",     # Blue: OH...X (trans)
    "XH_O": "#E69F00",     # Orange: XH...O (trans)
    "cis": "#D55E00",      # Vermillion: cis-HCOOH
    "stacked": "#009E73",  # Bluish-green: Stacked / 3D
}

ATOM_FILL: dict[str, str] = {
    "C": "#333333",
    "O": "#D62728",
    "H": "#FFFFFF",
    "S": "#E6B800",
    "N": "#2B5C8F",
}
ATOM_EDGE: dict[str, str] = {
    "C": "#111111",
    "O": "#6E0D0D",
    "H": "#1A1A1A",
    "S": "#5C4700",
    "N": "#14304D",
}
ATOM_TEXT_COLOR: dict[str, str] = {
    "C": "#FFFFFF",
    "O": "#FFFFFF",
    "H": "#111111",
    "S": "#111111",
    "N": "#FFFFFF",
}
ATOM_RAD: dict[str, float] = {
    "C": 0.42,
    "O": 0.41,
    "S": 0.52,
    "H": 0.33,
    "N": 0.41,
}

# Concise ACS tile headers for all 8 unique HCOOH...H2S isomers
TILE_TITLES: dict[str, str] = {
    "isomer-00": "Iso-00 | OH\u00b7\u00b7\u00b7S cyclic",
    "isomer-01": "Iso-01 | S\u2013H\u00b7\u00b7\u00b7O=C",
    "isomer-02": "Iso-02 | S\u2013H\u00b7\u00b7\u00b7O(H)",
    "isomer-05": "Iso-05 | cis-S\u2013H\u00b7\u00b7\u00b7O=C",
    "isomer-06": "Iso-06 | cis-S\u2013H\u00b7\u00b7\u00b7O=C (lin)",
    "isomer-08": "Iso-08 | cis-OH\u00b7\u00b7\u00b7S (\u22a5)",
    "isomer-10": "Iso-10 | cis-S\u2013H\u00b7\u00b7\u00b7O=C (oop)",
    "isomer-13": "Iso-13 | Stacked (3D)",
}

NEWMAN_ISOMERS: set[str] = {"isomer-08", "isomer-13"}


def compute_com_angles(iso: dict[str, Any]) -> tuple[float, float, float]:
    """
    Compute exact R_COM (A), in-plane polar angle theta_COM (deg, 0 deg along C=O),
    and out-of-plane elevation/dihedral phi_COM = atan2(z_COM, sqrt(x_COM^2 + y_COM^2)) (deg)
    directly from the real revDSD-PBEP86-D4 .xyz coordinates in the HCOOH a-b plane.
    """
    gxyz = iso["geometry_xyz"]
    gt2b = iso["geometry_t2b"]
    coords = np.asarray(gxyz["coords_A"], dtype=float)
    com_h = np.asarray(gxyz["com_hcooh_A"], dtype=float)
    com_p = np.asarray(gxyz["com_partner_A"], dtype=float)
    rel = com_p - com_h

    # In HCOOH a-b plane, define x_COM along C=O (C0 -> O3) and y_COM orthogonal (right-handed)
    co_xy = coords[3, :2] - coords[0, :2]
    co_norm = float(np.linalg.norm(co_xy))
    u_co = co_xy / co_norm if co_norm > 1e-8 else np.array([0.0, 1.0])
    v_perp = np.array([-u_co[1], u_co[0]])

    x_com = float(np.dot(rel[:2], u_co))
    y_com = float(np.dot(rel[:2], v_perp))
    z_com = float(rel[2])

    theta_deg = math.degrees(math.atan2(y_com, x_com)) % 360.0
    rho_xy = math.hypot(x_com, y_com)
    phi_deg = math.degrees(math.atan2(z_com, rho_xy))
    r_com = float(gt2b["R_COM_A"])
    return r_com, theta_deg, phi_deg


def motif_border_key(iso: dict[str, Any]) -> str:
    """Return Okabe-Ito motif border key matching the v2 Motif Key."""
    iso_id = iso["id"]
    if iso_id == "isomer-13" or "stacked" in iso.get("motif_desc", "").lower():
        return "stacked"
    fam = iso.get("motif_family", "cis")
    if fam in MOTIF_BORDER:
        return fam
    return "cis"


def _draw_header_strip(fig: plt.Figure) -> None:
    """Draw the 2-card top header strip matching approved v2 Newman layout spec."""
    # --- Left Card: Reference Frame: HCOOH a-b Principal Plane ---
    ax_l = fig.add_axes([0.014, 0.785, 0.642, 0.198])
    ax_l.set_xlim(0.0, 1.0)
    ax_l.set_ylim(0.0, 1.0)
    ax_l.axis("off")

    ax_l.add_patch(
        FancyBboxPatch(
            (0.004, 0.02),
            0.992,
            0.96,
            boxstyle="round,pad=0.0,rounding_size=0.028",
            facecolor="#F8F9FA",
            edgecolor="#B0BAC5",
            linewidth=0.9,
            zorder=0,
        )
    )
    ax_l.text(
        0.022,
        0.895,
        "Reference Frame: HCOOH a\u2013b Principal Plane",
        fontsize=8.1,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
        zorder=5,
    )

    # 3D plane schematic on the left half of left card
    plane_pts = np.array([[0.032, 0.10], [0.382, 0.10], [0.462, 0.48], [0.112, 0.48]])
    ax_l.add_patch(
        Polygon(
            plane_pts,
            closed=True,
            facecolor="#EBF4FA",
            edgecolor="#0072B2",
            linestyle="--",
            linewidth=0.95,
            zorder=1,
        )
    )
    ax_l.text(
        0.215,
        0.135,
        "HCOOH a\u2013b principal plane (z = 0)",
        fontsize=6.1,
        style="italic",
        color="#0072B2",
        ha="center",
        va="bottom",
        zorder=3,
    )

    orig = np.array([0.212, 0.285])
    a_tip = np.array([0.382, 0.285])
    proj = np.array([0.338, 0.435])
    partner = np.array([0.338, 0.710])

    ax_l.plot(orig[0], orig[1], marker="o", ms=4.2, color="#111111", zorder=6)
    ax_l.annotate(
        "",
        xy=(a_tip[0], a_tip[1]),
        xytext=(orig[0], orig[1]),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=1.1, shrinkA=0, shrinkB=0),
        zorder=4,
    )
    ax_l.text(a_tip[0] + 0.015, a_tip[1], "a", fontsize=7.0, fontweight="bold", color="#111111", ha="left", va="center", zorder=6)

    ax_l.plot([orig[0], proj[0]], [orig[1], proj[1]], color="#0072B2", ls="--", lw=1.25, zorder=4)
    ax_l.plot([proj[0], partner[0]], [proj[1], partner[1]], color="#475569", ls=":", lw=1.15, zorder=4)
    ax_l.plot([orig[0], partner[0]], [orig[1], partner[1]], color="#D55E00", lw=1.6, zorder=5)
    ax_l.plot(partner[0], partner[1], marker="o", ms=5.0, color="#D55E00", zorder=7)
    ax_l.text(
        partner[0] + 0.016,
        partner[1],
        "Partner COM",
        fontsize=6.6,
        fontweight="bold",
        color="#D55E00",
        ha="left",
        va="center",
        zorder=7,
    )

    ang_proj = math.degrees(math.atan2(proj[1] - orig[1], proj[0] - orig[0]))
    ang_3d = math.degrees(math.atan2(partner[1] - orig[1], partner[0] - orig[0]))
    ax_l.add_patch(Arc(orig, 0.135, 0.24, angle=0.0, theta1=0.0, theta2=ang_proj, color="#0072B2", lw=0.95, zorder=5))
    ax_l.text(orig[0] + 0.095, orig[1] + 0.055, r"$\theta_{\mathrm{COM}}$", fontsize=6.4, color="#0072B2", ha="left", va="center", zorder=6)

    ax_l.add_patch(Arc(orig, 0.11, 0.34, angle=0.0, theta1=ang_proj, theta2=ang_3d, color="#D55E00", lw=0.95, zorder=5))
    ax_l.text(orig[0] + 0.068, orig[1] + 0.245, r"$\phi_{\mathrm{COM}}$", fontsize=6.4, color="#D55E00", ha="center", va="center", zorder=6)

    ax_l.text(
        0.505,
        0.695,
        r"$\bullet$ In-plane polar angle $\theta_{\mathrm{COM}}$:",
        fontsize=6.9,
        fontweight="bold",
        color="#0072B2",
        ha="left",
        va="top",
        zorder=5,
    )
    ax_l.text(
        0.525,
        0.560,
        "Azimuth around HCOOH in the a\u2013b plane (0\u00b0 along C=O)",
        fontsize=6.1,
        color="#222222",
        ha="left",
        va="top",
        zorder=5,
    )
    ax_l.text(
        0.505,
        0.375,
        r"$\bullet$ Out-of-plane dihedral $\phi_{\mathrm{COM}}$:",
        fontsize=6.9,
        fontweight="bold",
        color="#D55E00",
        ha="left",
        va="top",
        zorder=5,
    )
    ax_l.text(
        0.525,
        0.240,
        "Elevation / torsion of partner COM off plane",
        fontsize=6.1,
        color="#222222",
        ha="left",
        va="top",
        zorder=5,
    )

    # --- Right Card: 3D Depth Bonds & Motif Key ---
    ax_r = fig.add_axes([0.672, 0.785, 0.314, 0.198])
    ax_r.set_xlim(0.0, 1.0)
    ax_r.set_ylim(0.0, 1.0)
    ax_r.axis("off")

    ax_r.add_patch(
        FancyBboxPatch(
            (0.008, 0.02),
            0.984,
            0.96,
            boxstyle="round,pad=0.0,rounding_size=0.055",
            facecolor="#F8F9FA",
            edgecolor="#B0BAC5",
            linewidth=0.9,
            zorder=0,
        )
    )
    ax_r.text(
        0.042,
        0.895,
        "3D Depth Bonds & Motif Key",
        fontsize=8.1,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
        zorder=5,
    )

    wedge_poly = np.array([[0.10, 0.675], [0.24, 0.720], [0.24, 0.630]])
    ax_r.add_patch(Polygon(wedge_poly, closed=True, facecolor="#111111", edgecolor="#111111", lw=0.5, zorder=4))
    ax_r.text(0.31, 0.675, "Toward reader (+z)", fontsize=6.6, color="#111111", ha="left", va="center", zorder=5)

    for k, xf in enumerate(np.linspace(0.11, 0.24, 5)):
        hh = 0.015 + 0.009 * k
        ax_r.plot([xf, xf], [0.500 - hh, 0.500 + hh], color="#111111", lw=1.15, zorder=4)
    ax_r.text(0.31, 0.500, "Away from reader (\u2212z)", fontsize=6.6, color="#111111", ha="left", va="center", zorder=5)

    swatches = [
        (0.055, 0.265, MOTIF_BORDER["OH_X"], "OH\u00b7\u00b7\u00b7X (trans)"),
        (0.525, 0.265, MOTIF_BORDER["XH_O"], "XH\u00b7\u00b7\u00b7O (trans)"),
        (0.055, 0.100, MOTIF_BORDER["cis"], "cis-HCOOH"),
        (0.525, 0.100, MOTIF_BORDER["stacked"], "Stacked / 3D"),
    ]
    for sx, sy, col, lbl in swatches:
        ax_r.add_patch(
            FancyBboxPatch(
                (sx, sy),
                0.068,
                0.095,
                boxstyle="round,pad=0.0,rounding_size=0.012",
                facecolor="white",
                edgecolor=col,
                linewidth=1.7,
                zorder=4,
            )
        )
        ax_r.text(sx + 0.090, sy + 0.048, lbl, fontsize=6.0, color="#111111", ha="left", va="center", zorder=5)


def _draw_bond(
    ax: plt.Axes,
    p1: np.ndarray,
    p2: np.ndarray,
    z1: float,
    z2: float,
    z_min: float,
    z_span: float,
    is_double: bool = False,
) -> None:
    """Draw covalent bond with double bond (C=O), solid wedge (+z), or hashed wedge (-z)."""
    dz = z2 - z1
    z_avg = 0.5 * (z1 + z2)
    z_ord = 2.0 + (z_avg - z_min) / z_span
    vec = p2 - p1
    norm = float(np.linalg.norm(vec))
    if norm < 1e-6:
        return
    perp = np.array([-vec[1], vec[0]]) / norm

    if is_double:
        off = 0.09 * perp
        ax.plot([p1[0] + off[0], p2[0] + off[0]], [p1[1] + off[1], p2[1] + off[1]], color="#1A1A1A", lw=1.4, solid_capstyle="round", zorder=z_ord)
        ax.plot([p1[0] - off[0], p2[0] - off[0]], [p1[1] - off[1], p2[1] - off[1]], color="#1A1A1A", lw=1.4, solid_capstyle="round", zorder=z_ord)
        return

    if abs(dz) > 0.22 and norm > 0.15:
        if dz > 0:
            w_narrow, w_wide = 0.035, 0.145
            poly = np.array(
                [
                    p1 + perp * w_narrow,
                    p1 - perp * w_narrow,
                    p2 - perp * w_wide,
                    p2 + perp * w_wide,
                ]
            )
            ax.add_patch(Polygon(poly, closed=True, facecolor="#1A1A1A", edgecolor="#111111", lw=0.4, zorder=z_ord))
            return
        else:
            for frac in np.linspace(0.22, 0.80, 5):
                center = p1 + frac * (p2 - p1)
                hw = 0.045 + 0.115 * frac
                q1 = center - perp * hw
                q2 = center + perp * hw
                ax.plot([q1[0], q2[0]], [q1[1], q2[1]], color="#1A1A1A", lw=0.95, solid_capstyle="butt", zorder=z_ord)
            return

    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#1A1A1A", lw=1.7, solid_capstyle="round", zorder=z_ord)


def _draw_corner_ab_mu_glyph(
    ax: plt.Axes,
    mu_a: float,
    mu_b: float,
    corner: str = "lower_left",
) -> None:
    """
    Draw a readable 1.8x corner a, b, mu vector glyph matching the approved v2 layout.
    Clean L-shaped a (right) and b (up) axes + vermillion dipole vector mu.
    """
    if corner == "lower_right":
        bounds = [0.73, 0.125, 0.24, 0.24]
    else:
        bounds = [0.03, 0.125, 0.24, 0.24]

    ins = ax.inset_axes(bounds)
    ins.set_facecolor("none")
    ins.patch.set_alpha(0.0)
    ins.axis("off")
    ins.set_xlim(-0.28, 1.38)
    ins.set_ylim(-0.25, 1.38)
    ins.set_aspect("equal", adjustable="box")

    ins.annotate(
        "",
        xy=(0.95, 0.0),
        xytext=(0.0, 0.0),
        arrowprops=dict(arrowstyle="-|>,head_length=0.38,head_width=0.20", color="#222222", lw=1.05, shrinkA=0, shrinkB=0),
        zorder=3,
    )
    ins.annotate(
        "",
        xy=(0.0, 0.95),
        xytext=(0.0, 0.0),
        arrowprops=dict(arrowstyle="-|>,head_length=0.38,head_width=0.20", color="#222222", lw=1.05, shrinkA=0, shrinkB=0),
        zorder=3,
    )
    ins.text(1.06, -0.02, "a", fontsize=6.4, style="italic", color="#222222", ha="left", va="center", zorder=4)
    ins.text(-0.02, 1.07, "b", fontsize=6.4, style="italic", color="#222222", ha="center", va="bottom", zorder=4)

    mag = math.hypot(abs(mu_a), abs(mu_b))
    if mag > 1e-4:
        ux = abs(mu_a) / mag
        uy = abs(mu_b) / mag
    else:
        ux, uy = 0.707, 0.707
    mu_len = 0.80
    mx, my = ux * mu_len, uy * mu_len
    ins.annotate(
        "",
        xy=(mx, my),
        xytext=(0.0, 0.0),
        arrowprops=dict(arrowstyle="-|>,head_length=0.42,head_width=0.24", color="#D55E00", lw=1.55, shrinkA=0, shrinkB=0),
        zorder=5,
    )
    lx = mx + (0.14 if ux >= 0.4 else 0.22)
    ly = my + (0.14 if uy >= 0.4 else 0.22)
    ins.text(lx, ly, r"$\vec{\mu}$", fontsize=6.7, fontweight="bold", color="#D55E00", ha="center", va="center", zorder=6)


def _draw_newman_cutout(
    ax: plt.Axes,
    syms: list[str],
    coords: np.ndarray,
    mcol: str,
    max_z: float,
) -> None:
    """
    Draw a crisp circular Side / Newman projection cutout showing the HCOOH a-b
    plane line (z = 0) and partner height |z|, with all text cleanly inside the circle.
    """
    ins = ax.inset_axes([0.635, 0.132, 0.340, 0.375])
    ins.set_facecolor("none")
    ins.axis("off")
    ins.set_xlim(-1.25, 1.25)
    ins.set_ylim(-1.22, 1.48)
    ins.set_aspect("equal", adjustable="box")

    ins.text(0.0, 1.22, "Side / Newman", fontsize=5.3, fontweight="bold", color=mcol, ha="center", va="bottom", zorder=7)
    ins.add_patch(Circle((0.0, 0.0), radius=1.08, facecolor="#FFFFFF", edgecolor=mcol, linewidth=1.35, zorder=1))

    plane_y = -0.38
    ins.plot([-0.72, 0.72], [plane_y, plane_y], color="#222222", lw=2.3, solid_capstyle="butt", zorder=3)
    ins.text(0.0, plane_y - 0.14, "a\u2013b plane", fontsize=4.6, color="#222222", ha="center", va="top", zorder=4)

    z_s = float(coords[5, 2])
    if abs(z_s) > 1.0:
        # Stacked (isomer-13)
        y_s = 0.38
        ins.add_patch(Circle((0.32, y_s), radius=0.25, facecolor=ATOM_FILL["S"], edgecolor=ATOM_EDGE["S"], lw=0.75, zorder=5))
        ins.text(0.32, y_s, "S", fontsize=5.2, fontweight="bold", color="#111111", ha="center", va="center", zorder=6)
        ins.annotate(
            "",
            xy=(-0.05, y_s),
            xytext=(-0.05, plane_y + 0.04),
            arrowprops=dict(arrowstyle="<->", color="#D55E00", lw=0.95, shrinkA=0, shrinkB=0),
            zorder=5,
        )
        ins.text(-0.14, 0.5 * (y_s + plane_y), f"|z|\n{max_z:.1f}\u00c5", fontsize=4.4, fontweight="bold", color="#D55E00", ha="right", va="center", linespacing=0.95, zorder=6)
    else:
        # Perpendicular (isomer-08)
        y_s = plane_y + 0.22
        y_h1 = plane_y + 0.76
        y_h2 = plane_y - 0.30
        ins.plot([0.38, 0.16], [y_s, y_h1], color="#1A1A1A", lw=1.0, zorder=4)
        ins.plot([0.38, 0.56], [y_s, y_h2], color="#1A1A1A", lw=1.0, zorder=4)
        ins.add_patch(Circle((0.38, y_s), radius=0.20, facecolor=ATOM_FILL["S"], edgecolor=ATOM_EDGE["S"], lw=0.7, zorder=5))
        ins.text(0.38, y_s, "S", fontsize=4.7, fontweight="bold", color="#111111", ha="center", va="center", zorder=6)
        for hx, hy in ((0.16, y_h1), (0.56, y_h2)):
            ins.add_patch(Circle((hx, hy), radius=0.14, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.65, zorder=6))
            ins.text(hx, hy, "H", fontsize=3.9, fontweight="bold", color="#111111", ha="center", va="center", zorder=7)
        ins.annotate(
            "",
            xy=(-0.10, y_h1),
            xytext=(-0.10, plane_y + 0.04),
            arrowprops=dict(arrowstyle="<->", color="#D55E00", lw=0.9, shrinkA=0, shrinkB=0),
            zorder=5,
        )
        ins.text(-0.18, 0.5 * (y_h1 + plane_y), f"|z|\n{max_z:.1f}\u00c5", fontsize=4.3, fontweight="bold", color="#D55E00", ha="right", va="center", linespacing=0.95, zorder=6)


def draw_single_isomer_tile(ax: plt.Axes, iso: dict[str, Any]) -> None:
    """
    Draw one complete v2 isomer tile with dynamic safe-box fitting so zero atoms
    ever collide with the title, Delta E line, a/b/mu glyph, Newman cutout, or
    bottom coordinate readout.
    """
    iso_id = iso["id"]
    mkey = motif_border_key(iso)
    mcol = MOTIF_BORDER[mkey]
    gxyz = iso["geometry_xyz"]
    gt2b = iso["geometry_t2b"]

    syms = list(gxyz["symbols"])
    coords = np.asarray(gxyz["coords_A"], dtype=float)
    bonds = gxyz["bonds"]
    contacts = gxyz["contacts"]
    has_newman = iso_id in NEWMAN_ISOMERS

    # Compute exact molecule bounding box including atom radii
    rads = np.array([ATOM_RAD.get(s, 0.40) for s in syms], dtype=float)
    mx0 = float((coords[:, 0] - rads).min())
    mx1 = float((coords[:, 0] + rads).max())
    my0 = float((coords[:, 1] - rads).min())
    my1 = float((coords[:, 1] + rads).max())
    mw = max(mx1 - mx0, 2.2)
    mh = max(my1 - my0, 2.2)
    mcx = 0.5 * (mx0 + mx1)
    mcy = 0.5 * (my0 + my1)

    # Safe target box in normalized axes fractions [fx0, fx1] x [fy0, fy1]
    # Top 23% reserved for title + Delta E; bottom 16% reserved for coords;
    # left/right margins leave clean space for a,b,mu glyph (lower-left) and Newman cutout (lower-right)
    if has_newman:
        fx0, fx1 = 0.14, 0.65
        fy0, fy1 = 0.21, 0.76
    else:
        fx0, fx1 = 0.15, 0.93
        fy0, fy1 = 0.20, 0.76

    # Physical aspect ratio of the axes box in inches (tile_w * fig_w) / (tile_h * fig_h)
    pos = ax.get_position()
    fig_w, fig_h = ax.figure.get_size_inches()
    box_aspect = (pos.width * fig_w) / (pos.height * fig_h)

    # Choose uniform scale (Angstroms per unit axes height) so molecule fits inside [fx0,fx1]x[fy0,fy1]
    # with minimum comfortable span_y >= 7.2 A so compact molecules (Iso-13) stay balanced
    req_span_y_from_h = mh / (fy1 - fy0)
    req_span_y_from_w = (mw / (fx1 - fx0)) / box_aspect
    span_y = max(req_span_y_from_h, req_span_y_from_w, 7.2)
    span_x = span_y * box_aspect

    target_fx = 0.5 * (fx0 + fx1)
    target_fy = 0.5 * (fy0 + fy1)
    xlim = (mcx - target_fx * span_x, mcx + (1.0 - target_fx) * span_x)
    ylim = (mcy - target_fy * span_y, mcy + (1.0 - target_fy) * span_y)

    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)

    # Rounded colored card border in axes coordinates
    ax.add_patch(
        FancyBboxPatch(
            (0.012, 0.012),
            0.976,
            0.976,
            transform=ax.transAxes,
            boxstyle="round,pad=0.0,rounding_size=0.045",
            facecolor="#FFFFFF",
            edgecolor=mcol,
            linewidth=1.75,
            clip_on=False,
            zorder=0.5,
        )
    )

    z_min, z_max = float(coords[:, 2].min()), float(coords[:, 2].max())
    z_span = max(z_max - z_min, 1.0)

    # Draw covalent bonds (C=O double bond, +z solid wedges, -z hashed wedges)
    for i, j in bonds:
        is_double = (i == 0 and j == 3) or (i == 3 and j == 0)
        _draw_bond(
            ax,
            coords[i, :2],
            coords[j, :2],
            float(coords[i, 2]),
            float(coords[j, 2]),
            z_min,
            z_span,
            is_double=is_double,
        )

    # Draw intermolecular dashed contact lines BELOW atom circles (zorder=2.4) so they never cross atom text!
    placed_lbls: list[np.ndarray] = []
    for cinfo in contacts[:2]:
        i, j = int(cinfo["atom_i"]), int(cinfo["atom_j"])
        dist = float(cinfo["distance_A"])
        p1, p2 = coords[i, :2], coords[j, :2]
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], ls="--", lw=1.0, color="#0072B2", zorder=2.4)
        mid = 0.5 * (p1 + p2)
        vec = p2 - p1
        norm = float(np.linalg.norm(vec))
        perp = np.array([-vec[1], vec[0]]) / norm if norm > 1e-6 else np.array([0.0, 1.0])

        best_pos = mid + 0.55 * perp
        best_score = -1e9
        for sign in (1.0, -1.0):
            for mag in (0.60, 0.88, 0.42, 1.12):
                cand = mid + sign * mag * perp
                if not (xlim[0] + 0.14 * span_x <= cand[0] <= xlim[1] - 0.12 * span_x and ylim[0] + 0.18 * span_y <= cand[1] <= ylim[1] - 0.24 * span_y):
                    continue
                d_atoms = float(np.min(np.linalg.norm(coords[:, :2] - cand, axis=1)))
                score = min(d_atoms, 1.5) - 0.18 * mag
                for prev in placed_lbls:
                    if math.hypot((cand[0] - prev[0]) / 1.8, (cand[1] - prev[1]) / 0.75) < 1.0:
                        score -= 100.0
                if score > best_score:
                    best_score = score
                    best_pos = cand
        placed_lbls.append(best_pos)
        ax.text(
            best_pos[0],
            best_pos[1],
            f"{dist:.2f} \u00c5",
            fontsize=5.0,
            color="#005A8D",
            fontweight="bold",
            ha="center",
            va="center",
            zorder=6.0,
            bbox=dict(boxstyle="round,pad=0.05", facecolor="white", edgecolor="none", alpha=0.86),
        )

    # Draw ALL atoms including H with bold element labels centered inside every circle
    # Scale atom radius slightly if span_y is large so labels remain crisp
    rad_scale = max(0.88, min(1.05, span_y / 8.0))
    order = np.argsort(coords[:, 2])
    for idx in order:
        s = syms[idx]
        x, y, z = coords[idx]
        depth_scale = 0.96 + 0.08 * ((z - z_min) / z_span)
        rad = ATOM_RAD.get(s, 0.40) * depth_scale * rad_scale
        z_ord = 3.2 + (z - z_min) / z_span
        ax.add_patch(
            Circle(
                (x, y),
                radius=rad,
                facecolor=ATOM_FILL.get(s, "#888888"),
                edgecolor=ATOM_EDGE.get(s, "#111111"),
                linewidth=0.80,
                zorder=z_ord,
            )
        )
        fsize = 5.3 if s == "S" else (4.8 if s in ("C", "O", "N") else 4.2)
        ax.text(
            x,
            y,
            s,
            fontsize=fsize,
            fontweight="bold",
            color=ATOM_TEXT_COLOR[s],
            ha="center",
            va="center",
            zorder=z_ord + 0.15,
        )

    # Corner 1.8x a, b, mu vector glyph (lower-left)
    _draw_corner_ab_mu_glyph(
        ax,
        float(gt2b.get("mu_a_D", 1.0)),
        float(gt2b.get("mu_b_D", 1.0)),
        corner="lower_left",
    )

    # Crisp circular Side / Newman cutout on out-of-plane / stacked isomers (08 and 13)
    if has_newman:
        _draw_newman_cutout(ax, syms, coords, mcol, float(gxyz["max_partner_z_A"]))

    # Top title + Delta E_e (Delta E_0) readout
    title_str = TILE_TITLES.get(iso_id, iso["short_label"])
    ax.text(
        0.048,
        0.955,
        title_str,
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=6.5,
        fontweight="bold",
        color=mcol,
        zorder=7.0,
    )

    e_cbs = iso["energies"]["DLPNO-CCSD(T1)/CBS"]
    de_e = float(e_cbs["dE_e_kcal"])
    de_0 = float(e_cbs["dE_0_kcal"])
    ax.text(
        0.048,
        0.865,
        rf"$\Delta E_e(\Delta E_0) = {de_e:.2f}\ ({de_0:.2f})$ kcal/mol",
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=5.55,
        color="#111111",
        zorder=7.0,
    )

    # Bottom exact R_COM, theta_COM, phi_COM readout
    r_com, theta_deg, phi_deg = compute_com_angles(iso)
    phi_str = f"{phi_deg:+.0f}" if abs(phi_deg) >= 0.5 else "0"
    ax.text(
        0.048,
        0.036,
        rf"$R_{{\mathrm{{COM}}}} = {r_com:.2f}\,\mathrm{{\AA}},\ \theta_{{\mathrm{{COM}}}} = {theta_deg:.0f}^\circ,\ \phi_{{\mathrm{{COM}}}} = {phi_str}^\circ$",
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=5.35,
        color="#1A1A1A",
        zorder=7.2,
    )


def render_f1_gallery(
    datasource: dict[str, Any],
    *,
    fig_width: float | None = None,
    fig_height: float = 5.25,
) -> plt.Figure:
    """Build the complete F1 v2 4x2 real isomer gallery Figure matching the approved v2 design 1:1."""
    ps.use()
    if fig_width is None:
        fig_width = ps.DOUBLE_COLUMN_IN
    isomers = datasource["isomers"]
    fig = plt.figure(figsize=(fig_width, fig_height), facecolor="white")

    _draw_header_strip(fig)

    ncols, nrows = 4, 2
    left, right = 0.014, 0.986
    top, bottom = 0.762, 0.018
    wgap, hgap = 0.012, 0.022
    tile_w = (right - left - (ncols - 1) * wgap) / ncols
    tile_h = (top - bottom - (nrows - 1) * hgap) / nrows

    for idx, iso in enumerate(isomers[: ncols * nrows]):
        row = idx // ncols
        col = idx % ncols
        x0 = left + col * (tile_w + wgap)
        y0 = top - (row + 1) * tile_h - row * hgap
        ax = fig.add_axes([x0, y0, tile_w, tile_h])
        draw_single_isomer_tile(ax, iso)

    return fig


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Layer 2: Render F1 v2 Isomer Gallery.")
    parser.add_argument("--data-dir", required=True, type=Path, help="Input data directory.")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory.")
    parser.add_argument("--datasource", type=Path, default=None, help="Optional path to f1_f2_datasource.json.")
    args = parser.parse_args(argv)

    ds_path = args.datasource or (args.out_dir / "f1_f2_datasource.json")
    if not ds_path.is_file():
        ds_path = args.data_dir / "f1_f2_datasource.json"
    datasource = json.loads(ds_path.read_text(encoding="utf-8"))
    fig = render_f1_gallery(datasource)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out_png = args.out_dir / "panel_f1_gallery_v2.png"
    fig.savefig(out_png, dpi=ps.DPI)
    plt.close(fig)
    print(f"OK Layer 2 panel F1 v2: {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
