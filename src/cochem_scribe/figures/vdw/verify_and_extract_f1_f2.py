"""
Layer 1: Data Verification & Provenance Extraction for CoChem-SCRIBE v1.0 (F1 & F2).

Reads real staged relative energetics (T1A), geometries/dipoles/vibrations (T2B),
and optional Kabsch-aligned XYZ geometries, validates schemas, finiteness, method-ladder
completeness, and normal-mode convergence status (PENDING/NaN-honest), and writes
f1_f2_datasource.json with SHA-256 provenance digests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ATOMIC_MASSES: dict[str, float] = {
    "H": 1.007825,
    "C": 12.000000,
    "N": 14.003074,
    "O": 15.994915,
    "F": 18.998403,
    "S": 31.972071,
    "Cl": 34.968853,
}

COV_RAD: dict[str, float] = {
    "H": 0.31,
    "C": 0.76,
    "N": 0.71,
    "O": 0.66,
    "F": 0.57,
    "S": 1.05,
    "Cl": 1.02,
}

REQUIRED_T1A_COLS: tuple[str, ...] = (
    "isomer_label",
    "motif_family",
    "hcooh_form",
    "dE_e_GFN2_kcal",
    "dE_e_MACE24M_kcal",
    "dE_e_r2SCAN3c_kcal",
    "dE_e_wB97XV_kcal",
    "dE_e_revDSD_kcal",
    "dE_0_revDSD_kcal",
    "dE_e_DLPNO_kcal",
    "dE_0_DLPNO_kcal",
)

REQUIRED_T2B_COLS: tuple[str, ...] = (
    "isomer_label",
    "primary_contact",
    "r_primary_A",
    "secondary_contact",
    "r_secondary_A",
    "R_COM_A",
    "Kabsch_RMSD_A",
    "mu_a_D",
    "mu_b_D",
    "mu_c_D",
    "mu_tot_D",
    "softest_mode_cm1",
)

LADDER_LEVEL_SPECS: list[dict[str, str | None]] = [
    {"key": "GFN2-xTB", "label": "GFN2-xTB", "dE_e_col": "dE_e_GFN2_kcal", "dE_0_col": None},
    {"key": "MACE-OFF-24M", "label": "MACE-OFF-24M", "dE_e_col": "dE_e_MACE24M_kcal", "dE_0_col": None},
    {"key": "r2SCAN-3c", "label": r"r$^2$SCAN-3c", "dE_e_col": "dE_e_r2SCAN3c_kcal", "dE_0_col": None},
    {"key": "wB97X-V", "label": r"$\omega$B97X-V", "dE_e_col": "dE_e_wB97XV_kcal", "dE_0_col": None},
    {"key": "revDSD-PBEP86-D4", "label": "revDSD-PBEP86-D4", "dE_e_col": "dE_e_revDSD_kcal", "dE_0_col": "dE_0_revDSD_kcal"},
    {"key": "DLPNO-CCSD(T1)/CBS", "label": "DLPNO-CCSD(T1)/CBS", "dE_e_col": "dE_e_DLPNO_kcal", "dE_0_col": "dE_0_DLPNO_kcal"},
]

AUX_LEVEL_COLS: dict[str, str] = {
    "MMFF94s": "dE_e_MMFF94s_kcal",
    "GFN-FF": "dE_e_GFNFF_kcal",
    "ANI-2x": "dE_e_ANI2x_kcal",
    "AIMNet2": "dE_e_AIMNet2_kcal",
    "MACE-OFF-23L": "dE_e_MACE23L_kcal",
}

ISOMER_METADATA: dict[str, dict[str, str]] = {
    "isomer-00": {
        "short_label": "Iso-00 (0t)",
        "motif_desc": "trans cyclic O\u2013H\u00b7\u00b7\u00b7S + S\u2013H\u00b7\u00b7\u00b7O=C ring",
        "key_desc": "Iso-00 (0t): trans cyclic O\u2013H\u00b7\u00b7\u00b7S + S\u2013H\u00b7\u00b7\u00b7O=C ring (planar, Global Min) [unique]",
    },
    "isomer-01": {
        "short_label": "Iso-01 (1t)",
        "motif_desc": "trans S\u2013H\u00b7\u00b7\u00b7O=C carbonyl H-bond",
        "key_desc": "Iso-01 (1t): trans S\u2013H\u00b7\u00b7\u00b7O=C carbonyl H-bond (planar) [unique]",
    },
    "isomer-02": {
        "short_label": "Iso-02 (02\u201304)",
        "motif_desc": "trans S\u2013H\u00b7\u00b7\u00b7O(H) hydroxyl H-bond",
        "key_desc": "Iso-02 (02\u201304): trans S\u2013H\u00b7\u00b7\u00b7O(H) hydroxyl H-bond [unique; 02\u201304 merged]",
    },
    "isomer-05": {
        "short_label": "Iso-05 (1c)",
        "motif_desc": "cis S\u2013H\u00b7\u00b7\u00b7O=C + C\u2013H\u00b7\u00b7\u00b7S ring",
        "key_desc": "Iso-05 (1c): cis S\u2013H\u00b7\u00b7\u00b7O=C + C\u2013H\u00b7\u00b7\u00b7S ring (planar) [unique]",
    },
    "isomer-06": {
        "short_label": "Iso-06 (06\u201307)",
        "motif_desc": "cis S\u2013H\u00b7\u00b7\u00b7O=C near-linear",
        "key_desc": "Iso-06 (06\u201307): cis S\u2013H\u00b7\u00b7\u00b7O=C near-linear (planar) [unique; 06\u201307 merged]",
    },
    "isomer-08": {
        "short_label": "Iso-08 (08\u201309)",
        "motif_desc": "cis O\u2013H\u00b7\u00b7\u00b7S perpendicular (\u22a5)",
        "key_desc": "Iso-08 (08\u201309): cis O\u2013H\u00b7\u00b7\u00b7S perpendicular (\u22a5 plane) [unique; 08\u201309 merged]",
    },
    "isomer-10": {
        "short_label": "Iso-10 (10\u201312)",
        "motif_desc": "cis S\u2013H\u00b7\u00b7\u00b7O=C compact",
        "key_desc": "Iso-10 (10\u201312): cis S\u2013H\u00b7\u00b7\u00b7O=C compact out-of-plane [unique; 10\u201312 merged]",
    },
    "isomer-13": {
        "short_label": "Iso-13 (stack)",
        "motif_desc": r"cis H$_2$S stacked above plane",
        "key_desc": r"Iso-13 (stack): cis H$_2$S stacked above HCOOH plane (vdW) [unique]",
    },
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_float(val: Any) -> float | None:
    if val is None:
        return None
    if isinstance(val, str):
        s = val.strip()
        if not s or s.upper() in ("NAN", "NA", "NONE", "PENDING", "N/A"):
            return None
        try:
            f = float(s)
        except ValueError:
            return None
        return f if math.isfinite(f) else None
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def canonical_iso_id(label: str) -> str:
    m = re.match(r"^(isomer-\d+)", str(label).strip())
    return m.group(1) if m else str(label).strip()


def read_xyz(path: Path) -> tuple[list[str], np.ndarray]:
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
    idx = 0
    last_syms: list[str] = []
    last_coords: np.ndarray | None = None
    while idx < len(lines):
        try:
            n = int(lines[idx].split()[0])
        except (ValueError, IndexError):
            break
        block = lines[idx + 2 : idx + 2 + n]
        if len(block) < n:
            break
        syms: list[str] = []
        pts: list[list[float]] = []
        for b in block:
            parts = b.split()
            syms.append(re.sub(r"\(\d+\)$", "", parts[0]))
            pts.append([float(parts[1]), float(parts[2]), float(parts[3])])
        last_syms = syms
        last_coords = np.array(pts, dtype=float)
        idx += 2 + n
    if last_coords is None:
        raise ValueError(f"Could not parse XYZ coordinates from {path}")
    return last_syms, last_coords


def identify_hcooh_roles(syms: list[str], coords: np.ndarray) -> dict[str, int]:
    fa_syms = syms[:5]
    fa_x = coords[:5]
    c_idxs = [i for i, s in enumerate(fa_syms) if s == "C"]
    o_idxs = [i for i, s in enumerate(fa_syms) if s == "O"]
    h_idxs = [i for i, s in enumerate(fa_syms) if s == "H"]
    if len(c_idxs) != 1 or len(o_idxs) != 2 or len(h_idxs) != 2:
        raise ValueError(f"Unexpected first-5 HCOOH composition: {fa_syms}")
    c_idx = c_idxs[0]
    h_dists_to_c = sorted((float(np.linalg.norm(fa_x[h] - fa_x[c_idx])), h) for h in h_idxs)
    h_formyl = h_dists_to_c[0][1]
    h_hydroxyl = h_dists_to_c[1][1]
    o_dists_to_oh = sorted((float(np.linalg.norm(fa_x[o] - fa_x[h_hydroxyl])), o) for o in o_idxs)
    o_hydroxyl = o_dists_to_oh[0][1]
    o_carbonyl = o_dists_to_oh[1][1]
    return {
        "C": c_idx,
        "O_hyd": o_hydroxyl,
        "O_carb": o_carbonyl,
        "H_form": h_formyl,
        "H_hyd": h_hydroxyl,
    }


def align_to_hcooh_ab_plane(coords: np.ndarray, roles: dict[str, int]) -> np.ndarray:
    """
    Place HCOOH C at origin, C=O along +y, O(hydroxyl) on -x side (z=0),
    formyl H on +x side (HCOOH a-b reference plane at z=0).
    If partner centroid has z < 0, reflect z -> -z (preserving x-handedness).
    """
    shifted = coords - coords[roles["C"]]
    v_co = shifted[roles["O_carb"]]
    ey = v_co / np.linalg.norm(v_co)
    v_oh = shifted[roles["O_hyd"]]
    u = v_oh - np.dot(v_oh, ey) * ey
    ex = -u / np.linalg.norm(u)
    ez = np.cross(ex, ey)
    ez /= np.linalg.norm(ez)
    rot = np.vstack([ex, ey, ez])
    aligned = shifted @ rot.T
    if aligned[roles["H_form"], 0] <= 0:
        raise ValueError("Alignment placed formyl H on -x side")
    if float(aligned[5:, 2].mean()) < -1e-6:
        aligned[:, 2] *= -1.0
    return aligned


def compute_geometry_metrics(syms: list[str], aligned: np.ndarray) -> dict[str, Any]:
    masses = np.array([ATOMIC_MASSES.get(s, 12.0) for s in syms], dtype=float)
    m_fa = masses[:5]
    m_pt = masses[5:]
    com_fa = np.sum(aligned[:5] * m_fa[:, None], axis=0) / float(m_fa.sum())
    com_pt = np.sum(aligned[5:] * m_pt[:, None], axis=0) / float(m_pt.sum())
    com_all = np.sum(aligned * masses[:, None], axis=0) / float(masses.sum())

    r_vec = com_pt - com_fa
    r_com = float(np.linalg.norm(r_vec))
    theta_com = float(np.degrees(np.arccos(np.clip(r_vec[2] / max(r_com, 1e-12), -1.0, 1.0))))
    phi_com = float(np.degrees(np.arctan2(r_vec[1], r_vec[0])))

    r_rel = aligned - com_all
    inertia = np.zeros((3, 3), dtype=float)
    for mi, ri in zip(masses, r_rel):
        inertia[0, 0] += mi * (ri[1] ** 2 + ri[2] ** 2)
        inertia[1, 1] += mi * (ri[0] ** 2 + ri[2] ** 2)
        inertia[2, 2] += mi * (ri[0] ** 2 + ri[1] ** 2)
        inertia[0, 1] -= mi * ri[0] * ri[1]
        inertia[0, 2] -= mi * ri[0] * ri[2]
        inertia[1, 2] -= mi * ri[1] * ri[2]
    inertia[1, 0] = inertia[0, 1]
    inertia[2, 0] = inertia[0, 2]
    inertia[2, 1] = inertia[1, 2]
    _, evecs = np.linalg.eigh(inertia)

    bonds: list[list[int]] = []
    for group in (range(0, 5), range(5, len(syms))):
        g_list = list(group)
        for idx_a, i in enumerate(g_list):
            for j in g_list[idx_a + 1 :]:
                d = float(np.linalg.norm(aligned[i] - aligned[j]))
                cutoff = 1.25 * (COV_RAD.get(syms[i], 0.75) + COV_RAD.get(syms[j], 0.75))
                if 0.4 < d <= cutoff:
                    bonds.append([i, j])

    all_pairs: list[tuple[float, int, int]] = []
    for i in range(5):
        for j in range(5, len(syms)):
            d = float(np.linalg.norm(aligned[i] - aligned[j]))
            all_pairs.append((d, i, j))
    all_pairs.sort(key=lambda t: t[0])
    under = [(i, j, d) for d, i, j in all_pairs if d < 3.0]
    if not under:
        d0, i0, j0 = all_pairs[0]
        chosen_contacts = [(i0, j0, d0)]
    else:
        chosen_contacts = [under[0]]
        for i, j, d in under[1:]:
            i0, j0, d0 = chosen_contacts[0]
            if i == i0 and syms[j] == "H" and syms[j0] == "H" and abs(d - d0) < 0.05:
                continue
            mid_new = 0.5 * (aligned[i, :2] + aligned[j, :2])
            mid_old = 0.5 * (aligned[i0, :2] + aligned[j0, :2])
            if float(np.linalg.norm(mid_new - mid_old)) < 0.35 and (i == i0 or j == j0):
                continue
            chosen_contacts.append((i, j, d))
            if len(chosen_contacts) == 2:
                break

    contacts_out: list[dict[str, Any]] = []
    for i, j, dist in chosen_contacts:
        neighs = [b[0] if b[1] == i else b[1] for b in bonds if i in b]
        angle_deg: float | None = None
        if neighs:
            k = neighs[0]
            u = aligned[k] - aligned[i]
            v = aligned[j] - aligned[i]
            cos_a = float(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-12))
            angle_deg = float(np.degrees(np.arccos(np.clip(cos_a, -1.0, 1.0))))
        contacts_out.append(
            {
                "atom_i": i,
                "atom_j": j,
                "label": f"{syms[i]}{i}\u00b7\u00b7\u00b7{syms[j]}{j}",
                "distance_A": round(dist, 4),
                "angle_deg": round(angle_deg, 1) if angle_deg is not None else None,
            }
        )

    max_partner_z = float(np.max(np.abs(aligned[5:, 2])))
    heavy_partner_z = float(
        np.max([abs(aligned[idx, 2]) for idx in range(5, len(syms)) if syms[idx] != "H"] or [0.0])
    )
    return {
        "symbols": syms,
        "coords_A": [[round(float(v), 6) for v in row] for row in aligned],
        "bonds": bonds,
        "contacts": contacts_out,
        "com_complex_A": [round(float(v), 5) for v in com_all],
        "com_hcooh_A": [round(float(v), 5) for v in com_fa],
        "com_partner_A": [round(float(v), 5) for v in com_pt],
        "R_COM_xyz_A": round(r_com, 4),
        "theta_COM_deg": round(theta_com, 2),
        "phi_COM_deg": round(phi_com, 2),
        "max_partner_z_A": round(max_partner_z, 4),
        "heavy_partner_z_A": round(heavy_partner_z, 4),
        "principal_axes": {
            "a": [round(float(v), 6) for v in evecs[:, 0]],
            "b": [round(float(v), 6) for v in evecs[:, 1]],
            "c": [round(float(v), 6) for v in evecs[:, 2]],
        },
    }


def find_input_file(data_dir: Path, patterns: tuple[str, ...]) -> Path:
    for pat in patterns:
        hits = sorted(data_dir.glob(pat))
        if hits:
            return hits[0]
    raise FileNotFoundError(f"Could not locate any of {patterns} in {data_dir}")


def extract_f1_f2_datasource(
    data_dir: Path,
    out_dir: Path,
    complex_name: str = r"HCOOH$\cdots$H$_2$S",
) -> Path:
    data_dir = Path(data_dir).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    t1a_path = find_input_file(data_dir, ("*T1A_rel_energetics.csv", "*T1A*.csv"))
    t2b_path = find_input_file(data_dir, ("*T2B_geometries_dipoles_vib.csv", "*T2B*.csv"))

    df_t1a = pd.read_csv(t1a_path, encoding="utf-8-sig")
    df_t2b = pd.read_csv(t2b_path, encoding="utf-8-sig")

    missing_t1a = [c for c in REQUIRED_T1A_COLS if c not in df_t1a.columns]
    if missing_t1a:
        raise ValueError(f"{t1a_path.name} missing required columns: {missing_t1a}")
    missing_t2b = [c for c in REQUIRED_T2B_COLS if c not in df_t2b.columns]
    if missing_t2b:
        raise ValueError(f"{t2b_path.name} missing required columns: {missing_t2b}")

    t2b_by_id = {canonical_iso_id(r["isomer_label"]): r for _, r in df_t2b.iterrows()}

    provenance_files: list[dict[str, Any]] = [
        {
            "role": "T1A_rel_energetics",
            "filename": t1a_path.name,
            "sha256": sha256_file(t1a_path),
            "bytes": t1a_path.stat().st_size,
        },
        {
            "role": "T2B_geometries_dipoles_vib",
            "filename": t2b_path.name,
            "sha256": sha256_file(t2b_path),
            "bytes": t2b_path.stat().st_size,
        },
    ]

    xyz_search_dirs = [data_dir / "xyz", data_dir]
    isomers_out: list[dict[str, Any]] = []
    xyz_found_count = 0
    level_counts: dict[str, int] = {spec["key"]: 0 for spec in LADDER_LEVEL_SPECS}
    convergence_summary = {"CONVERGED_TRUE_MINIMUM": 0, "IMAGINARY_MODE": 0, "PENDING": 0}

    for _, row in df_t1a.iterrows():
        raw_label = str(row["isomer_label"]).strip()
        iso_id = canonical_iso_id(raw_label)
        t2b_row = t2b_by_id.get(iso_id)
        if t2b_row is None:
            raise ValueError(f"Isomer {iso_id} present in T1A but missing from T2B")

        energies: dict[str, dict[str, float | None]] = {}
        for spec in LADDER_LEVEL_SPECS:
            de_e = safe_float(row.get(spec["dE_e_col"]))
            de_0 = safe_float(row.get(spec["dE_0_col"])) if spec["dE_0_col"] else None
            dzpe = (de_0 - de_e) if (de_e is not None and de_0 is not None) else None
            if de_e is not None:
                level_counts[spec["key"]] += 1
            energies[spec["key"]] = {
                "dE_e_kcal": de_e,
                "dE_0_kcal": de_0,
                "dZPE_kcal": dzpe,
            }

        aux_energies: dict[str, float | None] = {}
        for k, col in AUX_LEVEL_COLS.items():
            if col in df_t1a.columns:
                aux_energies[k] = safe_float(row.get(col))

        softest_mode = safe_float(t2b_row.get("softest_mode_cm1"))
        if softest_mode is None:
            conv_status = "PENDING"
        elif softest_mode <= 0.0:
            conv_status = "IMAGINARY_MODE"
        else:
            conv_status = "CONVERGED_TRUE_MINIMUM"
        convergence_summary[conv_status] += 1

        r_com_t2b = safe_float(t2b_row.get("R_COM_A"))
        mu_a = safe_float(t2b_row.get("mu_a_D"))
        mu_b = safe_float(t2b_row.get("mu_b_D"))
        mu_c = safe_float(t2b_row.get("mu_c_D"))
        mu_tot = safe_float(t2b_row.get("mu_tot_D"))
        if r_com_t2b is None or r_com_t2b <= 0.0:
            raise ValueError(f"Non-finite or non-positive R_COM_A for {iso_id}")

        xyz_path: Path | None = None
        for d in xyz_search_dirs:
            cand = d / f"{iso_id}.xyz"
            if cand.is_file():
                xyz_path = cand
                break

        geom_xyz: dict[str, Any] | None = None
        if xyz_path is not None:
            xyz_found_count += 1
            syms, raw_coords = read_xyz(xyz_path)
            roles = identify_hcooh_roles(syms, raw_coords)
            aligned = align_to_hcooh_ab_plane(raw_coords, roles)
            geom_xyz = compute_geometry_metrics(syms, aligned)
            geom_xyz["xyz_file"] = xyz_path.name
            provenance_files.append(
                {
                    "role": f"xyz_{iso_id}",
                    "filename": xyz_path.name,
                    "sha256": sha256_file(xyz_path),
                    "bytes": xyz_path.stat().st_size,
                }
            )

        meta = ISOMER_METADATA.get(
            iso_id,
            {
                "short_label": raw_label,
                "motif_desc": f"{row['hcooh_form']} {row['motif_family']}",
                "key_desc": f"{raw_label}: {row['hcooh_form']} {row['motif_family']}",
            },
        )

        isomers_out.append(
            {
                "id": iso_id,
                "isomer_label": raw_label,
                "short_label": meta["short_label"],
                "motif_family": str(row["motif_family"]).strip(),
                "hcooh_form": str(row["hcooh_form"]).strip(),
                "motif_desc": meta["motif_desc"],
                "key_desc": meta["key_desc"],
                "uncertainty_label": str(row.get("uncertainty_label", "\u00b10.2\u20130.5 kcal/mol [E]")).strip(),
                "convergence_status": conv_status,
                "energies": energies,
                "aux_energies_dE_e_kcal": aux_energies,
                "geometry_t2b": {
                    "primary_contact": str(t2b_row["primary_contact"]).strip(),
                    "r_primary_A": safe_float(t2b_row["r_primary_A"]),
                    "secondary_contact": str(t2b_row["secondary_contact"]).strip(),
                    "r_secondary_A": safe_float(t2b_row["r_secondary_A"]),
                    "R_COM_A": r_com_t2b,
                    "Kabsch_RMSD_A": safe_float(t2b_row["Kabsch_RMSD_A"]),
                    "mu_a_D": mu_a,
                    "mu_b_D": mu_b,
                    "mu_c_D": mu_c,
                    "mu_tot_D": mu_tot,
                    "nu_OH_shift_cm1": safe_float(t2b_row.get("nu_OH_shift_cm1")),
                    "nu_secondary_shift_cm1": safe_float(t2b_row.get("nu_secondary_shift_cm1")),
                    "softest_mode_cm1": softest_mode,
                },
                "geometry_xyz": geom_xyz,
            }
        )

    n_iso = len(isomers_out)
    ladder_completeness = {
        spec["key"]: {
            "count": level_counts[spec["key"]],
            "total": n_iso,
            "complete": level_counts[spec["key"]] == n_iso,
        }
        for spec in LADDER_LEVEL_SPECS
    }

    datasource: dict[str, Any] = {
        "schema_version": "cochem-scribe-f1-f2-datasource/1.0",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "complex_name": complex_name,
        "n_isomers": n_iso,
        "geometry_mode": "xyz_kabsch_aligned" if xyz_found_count == n_iso else "t2b_schematic",
        "xyz_coverage": f"{xyz_found_count}/{n_iso}",
        "ladder_levels": LADDER_LEVEL_SPECS,
        "validation": {
            "t1a_required_columns_ok": True,
            "t2b_required_columns_ok": True,
            "method_ladder_completeness": ladder_completeness,
            "all_ladder_levels_complete": all(v["complete"] for v in ladder_completeness.values()),
            "convergence_summary": convergence_summary,
            "all_true_minima": convergence_summary["CONVERGED_TRUE_MINIMUM"] == n_iso,
        },
        "provenance_files": provenance_files,
        "isomers": isomers_out,
    }

    out_path = out_dir / "f1_f2_datasource.json"
    out_path.write_text(json.dumps(datasource, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Layer 1: Verify and extract F1/F2 datasource JSON.")
    parser.add_argument("--data-dir", required=True, type=Path, help="Directory with T1A, T2B CSVs and optional xyz/.")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory for f1_f2_datasource.json.")
    parser.add_argument("--complex-name", default=r"HCOOH$\cdots$H$_2$S", help="Display name of the complex.")
    args = parser.parse_args(argv)
    out_path = extract_f1_f2_datasource(args.data_dir, args.out_dir, complex_name=args.complex_name)
    print(f"OK Layer 1 extracted: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
