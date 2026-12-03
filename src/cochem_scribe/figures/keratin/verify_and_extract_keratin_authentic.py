#!/usr/bin/env python3
"""Layer 1: Provenance verification and authentic data extraction for Keratin-Enamel ATR-FTIR.

Zero-tolerance integrity (GATE-NO-CIRCULAR-SYNTHESIS):
- Every experimental and QM curve is loaded verbatim from real Drive CSVs.
- Exact SHA-256 digests and Google Drive file IDs are recorded for every source file.
- Zero synthetic mixtures, zero random noise, zero fabricated curves.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy.optimize import nnls


DRIVE_PROVENANCE: Dict[str, str] = {
    "20261015_keratin_Farid_32-1pack.csv": "1ZrAg_AJtH2VE1mEE-g7wuxYv-m8s9CG1",
    "20261015_keratin_Farid_32-2pack.csv": "1jIOenQrv25KVOlpO3oEdgrA1uWPzIhzU",
    "20261015_keratin_Farid_32-3pack.csv": "14nVRSHdfNF6agDFlaTkA8PtumYLKCIny",
    "20261015_keratin_Farid_32-4pack.csv": "1PpnvpDd36cxbfcivBlfLrj2EMKCilXNH",
    "20261015_keratin_Farid_32-5pack.csv": "1GQuqzsUcjNbSNFrspOnlOlrsBA_5Zdt0",
    "20261015_keratin_Farid_32-6pack.csv": "1q7nsLLZjXV4vJ0Y_9J1ySWVbujVptg4j",
    "20261015_keratin_Farid_32-7pack.csv": "1RcRPfQw7iskcqA8tQyDrGEnI0E2T1us0",
    "2026-10-09-Marv-HA-64-10pack-01.csv": "192EQF_BViXwcxykjUzz7GRCHV61JVb9b",
    "2026-10-09-Marv-HA-64-10pack-02.csv": "15KAwDF3aFNeS0oOnIT54KB-IdHasCtUJ",
    "2026-10-09-Marv-HA-64-10pack-03.csv": "1o3u71BBw7AnlHe_S9P8WcBWGpuEWWcvF",
    "2026-10-09-Marv-HA-64-10pack-04.csv": "1b_BYzG5TuLL-K8GAaPapjBup37WHzQDs",
    "2026-10-09-Marv-HA-64-10pack-05.csv": "195n4MiFLFgglC6k5dXB8R3IzTSpjywr_",
    "2026-10-09-Marv-HA-64-10pack-06.csv": "1iHyKJVFxue5IXRsH2WBVW1q9kikl1l_0",
    "2026-10-09-Marv-HA-64-10pack-07.csv": "1FLxl2yiJDT8nsb96IKZrhqcMw_9H6PzD",
    "2026-10-09-Marv-HA-64-10pack-08.csv": "1V7BHnSY52jHk3Trv7I8e0xU-j-auEAcg",
    "2026-10-09-Marv-HA-64-10pack-09.csv": "11V7RzC6YZuOFu1hJfyg2ZG2HmvF3ltZN",
    "2026-10-09-Marv-HA-64-10pack-10.csv": "1nvx0qF-oG9vgR2R8WHA5P_dfF0ciTG-h",
    "20261016-99HA-01Ker-Marv-64scans-10pack.csv": "14rfhDTYNCF6ER4Bz8Ecruw55hz2VIUSi",
    "20261016-95HA-05Ker-Marv-64scans-10pack.csv": "1Uf7UkRwPINKeS_FyvAFg1U4YhnkosgTi",
    "20261029-90HA-10Ker-Marv-64scans-10pack.csv": "1lOJ_Y9vQ4Ar35ZAAne1HeJaL47OKQC1P",
    "20261029-80HA-20Kar-Marv-64scans-10pack.csv": "1GHBtfVdYu1LmPQQxfJpZbWAXKAMHvH69",
    "20261029-50HA-50Kar-Marv-64scans-10pack.csv": "1zWMAMCjqvpYGxPLWuw4srnUy_u9vS83-",
    "kimmel_enamel.csv": "1KNM6VkvjTidnPSJUFqDfEeQSkruZnOBH",
    "S1E_extracted_keratin.csv": "12Tf1Fce7GK1jrtBHFt0TyAe0i82cOm94",
    "atr.py": "1E0RX38fWs2JNjbph4stuA-3bEf873aKQ",
    "harmonic_sp1_alpha_amide_disulfide_saliva.csv": "1Gl5uQDzaaI1lQy6WL7Nu8yy_0hr8n9VR",
    "harmonic_sp3_anionic_cysteic_saliva.csv": "1CmxcV6K-yrAlhiX4XJ__yW1VmZQAPMBP",
    "harmonic_sp3b_ca_cysteic_phosphate_interface.csv": "1PK1csOr01lHWgaseDmqDIwV9FDwgjcXC",
    "harmonic_sp4b_enamel_ca_o_p_apatite.csv": "1eNRkZ7MqSjs7bG-Bfvn4_Q4odWTxZbhd",
    "harmonic_sp4c_enamel_btype_carbonate_apatite.csv": "1yH58XY5H0mIr7Gf9Xty4xasiDAeAzxjf",
}

HAIR_PACK_FILES: List[Tuple[int, str]] = [
    (i, f"20261015_keratin_Farid_32-{i}pack.csv") for i in range(1, 8)
]

HAP_PACK_FILES: List[Tuple[int, str]] = [
    (i, f"2026-10-09-Marv-HA-64-10pack-{i:02d}.csv") for i in range(1, 11)
]

MIXTURE_FILES: List[Tuple[float, str, str]] = [
    (1.0, "1 wt% Ker / 99 wt% HAp", "20261016-99HA-01Ker-Marv-64scans-10pack.csv"),
    (5.0, "5 wt% Ker / 95 wt% HAp", "20261016-95HA-05Ker-Marv-64scans-10pack.csv"),
    (10.0, "10 wt% Ker / 90 wt% HAp", "20261029-90HA-10Ker-Marv-64scans-10pack.csv"),
    (20.0, "20 wt% Ker / 80 wt% HAp", "20261029-80HA-20Kar-Marv-64scans-10pack.csv"),
    (50.0, "50 wt% Ker / 50 wt% HAp", "20261029-50HA-50Kar-Marv-64scans-10pack.csv"),
]

QM_SPECIES: List[Dict[str, object]] = [
    {
        "key": "sp1_alpha_amide",
        "label": "QM sp1: alpha-Amide / Disulfide (saliva)",
        "filename": "harmonic_sp1_alpha_amide_disulfide_saliva.csv",
        "epsilon_infinity": 2.34,
        "oscillator_scale_cm2_per_kmmol": 80.0,
        "damping_cm": 25.0,
    },
    {
        "key": "sp3_cysteic",
        "label": "QM sp3: Anionic Cysteic Acid (saliva)",
        "filename": "harmonic_sp3_anionic_cysteic_saliva.csv",
        "epsilon_infinity": 2.34,
        "oscillator_scale_cm2_per_kmmol": 80.0,
        "damping_cm": 25.0,
    },
    {
        "key": "sp3b_interface",
        "label": "QM sp3b: Ca-Cysteic-PO4 Interface",
        "filename": "harmonic_sp3b_ca_cysteic_phosphate_interface.csv",
        "epsilon_infinity": 2.50,
        "oscillator_scale_cm2_per_kmmol": 80.0,
        "damping_cm": 25.0,
    },
    {
        "key": "sp4b_apatite",
        "label": "QM sp4b: Enamel Ca-O-P Apatite",
        "filename": "harmonic_sp4b_enamel_ca_o_p_apatite.csv",
        "epsilon_infinity": 2.69,
        "oscillator_scale_cm2_per_kmmol": 80.0,
        "damping_cm": 25.0,
    },
    {
        "key": "sp4c_carbonate_apatite",
        "label": "QM sp4c: Enamel B-type CO3 Apatite",
        "filename": "harmonic_sp4c_enamel_btype_carbonate_apatite.csv",
        "epsilon_infinity": 2.69,
        "oscillator_scale_cm2_per_kmmol": 80.0,
        "damping_cm": 25.0,
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_ftir_csv(path: Path) -> Tuple[np.ndarray, np.ndarray]:
    df = pd.read_csv(path, comment="#")
    wn = df["wavenumber_cm1"].to_numpy(dtype=float)
    ab = df["absorbance"].to_numpy(dtype=float)
    order = np.argsort(wn)
    return wn[order], ab[order]


def load_kimmel_enamel(path: Path) -> Tuple[np.ndarray, np.ndarray]:
    df = pd.read_csv(path)
    wn = df["x_cm1"].to_numpy(dtype=float)
    ab = df["y"].to_numpy(dtype=float)
    order = np.argsort(wn)
    return wn[order], ab[order]


def load_s1e_keratin(path: Path) -> Tuple[np.ndarray, np.ndarray]:
    df = pd.read_csv(path)
    wn = df["wavenumber_cm1"].to_numpy(dtype=float)
    ab = df["derived_pseudo_absorbance_logT"].to_numpy(dtype=float)
    order = np.argsort(wn)
    return wn[order], ab[order]


def load_qm_harmonics(path: Path) -> Tuple[np.ndarray, np.ndarray]:
    df = pd.read_csv(path)
    freq = df["frequency_cm_inverse"].to_numpy(dtype=float)
    inten = df["intensity_km_mol"].to_numpy(dtype=float)
    mask = (freq > 100.0) & np.isfinite(freq) & np.isfinite(inten) & (inten >= 0.0)
    return freq[mask], inten[mask]


def forward_model_atr_from_qm(
    data_dir: Path,
    wn_grid: np.ndarray,
    spec: Dict[str, object],
) -> Dict[str, object]:
    if str(data_dir) not in sys.path:
        sys.path.insert(0, str(data_dir))
    import atr

    csv_path = data_dir / str(spec["filename"])
    freq, inten = load_qm_harmonics(csv_path)
    eps = atr.lorentz_dielectric(
        wn_grid,
        epsilon_infinity=float(spec["epsilon_infinity"]),
        resonance_cm=freq,
        oscillator_strength_cm2=inten * float(spec["oscillator_scale_cm2_per_kmmol"]),
        damping_cm=np.full_like(freq, float(spec["damping_cm"])),
    )
    res = atr.atr_absorbance(
        wn_grid,
        eps,
        reference_epsilon=1.0,
        prism_index=2.417,
        angle_deg=45.0,
        polarization="unpolarized",
        reflections=1,
    )
    atr_ab = np.asarray(res["absorbance"], dtype=float)
    in_win = (freq >= 900.0) & (freq <= 1800.0)
    top_qm_idx = int(np.argmax(inten[in_win]))
    top_qm_freq = float(freq[in_win][top_qm_idx])
    top_qm_int = float(inten[in_win][top_qm_idx])

    pk_idx = int(np.argmax(atr_ab))
    atr_pk_wn = float(wn_grid[pk_idx])
    atr_pk_val = float(atr_ab[pk_idx])

    # Nearest local ATR maximum to strongest QM harmonic band
    near_mask = np.abs(wn_grid - top_qm_freq) <= 45.0
    near_idx = int(np.argmax(atr_ab[near_mask]))
    near_atr_wn = float(wn_grid[near_mask][near_idx])
    dispersion_shift = near_atr_wn - top_qm_freq

    return {
        "key": spec["key"],
        "label": spec["label"],
        "filename": spec["filename"],
        "sha256": sha256_file(csv_path),
        "drive_file_id": DRIVE_PROVENANCE[str(spec["filename"])],
        "n_modes_total": int(len(freq)),
        "n_modes_900_1800": int(np.sum(in_win)),
        "strongest_qm_freq_cm1": round(top_qm_freq, 2),
        "strongest_qm_intensity_kmmol": round(top_qm_int, 2),
        "atr_peak_near_strongest_cm1": round(near_atr_wn, 2),
        "dispersion_shift_cm1": round(dispersion_shift, 2),
        "global_atr_peak_cm1": round(atr_pk_wn, 2),
        "global_atr_max_au": round(atr_pk_val, 5),
        "optical_model": {
            "prism": "Diamond",
            "prism_index": 2.417,
            "angle_deg": 45.0,
            "polarization": "unpolarized",
            "reflections": 1,
            "reference_epsilon": 1.0,
            "epsilon_infinity": float(spec["epsilon_infinity"]),
            "damping_cm": float(spec["damping_cm"]),
            "oscillator_scale_cm2_per_kmmol": float(spec["oscillator_scale_cm2_per_kmmol"]),
        },
        "wn_grid": wn_grid,
        "atr_absorbance": atr_ab,
        "harmonic_freq": freq[in_win],
        "harmonic_intensity": inten[in_win],
    }


def run_real_nncls(data_dir: Path, wn_min: float = 900.0, wn_max: float = 1800.0) -> Dict[str, object]:
    """Run NN-CLS strictly on REAL measured keratin-in-HAp mixture CSVs."""
    x_ref, y_ha10 = load_ftir_csv(data_dir / "2026-10-09-Marv-HA-64-10pack-10.csv")
    _, y_ker7 = load_ftir_csv(data_dir / "20261015_keratin_Farid_32-7pack.csv")
    x_s1e, y_s1e_raw = load_s1e_keratin(data_dir / "S1E_extracted_keratin.csv")

    mask = (x_ref >= wn_min) & (x_ref <= wn_max)
    xg = x_ref[mask]
    ha_ref = y_ha10[mask]
    ker7_ref = y_ker7[mask]
    s1e_ref = np.interp(xg, x_s1e, y_s1e_raw)
    s1e_bl = np.maximum(0.0, s1e_ref - np.percentile(s1e_ref, 5))
    ha_bl = np.maximum(0.0, ha_ref - np.percentile(ha_ref, 5))

    basis_raw = np.column_stack([ha_ref, ker7_ref])
    basis_s1e = np.column_stack([ha_bl / np.max(ha_bl), s1e_bl / np.max(s1e_bl), np.ones_like(xg)])

    results = []
    for nominal_wt, label, fname in MIXTURE_FILES:
        fpath = data_dir / fname
        xm, ym = load_ftir_csv(fpath)
        ym_w = np.interp(xg, xm, ym)

        # Model A: Raw measured Nicolet iS50 endmembers [HA-10pack-10, Farid-7pack]
        c_raw, _ = nnls(basis_raw, ym_w)
        pred_raw = basis_raw @ c_raw
        ss_tot = float(np.sum((ym_w - np.mean(ym_w)) ** 2))
        r2_raw = float(1.0 - np.sum((ym_w - pred_raw) ** 2) / ss_tot)
        frac_ker_raw = float(c_raw[1] / (c_raw[0] + c_raw[1])) if (c_raw[0] + c_raw[1]) > 0 else 0.0
        rmsd_raw = float(np.sqrt(np.mean((ym_w - pred_raw) ** 2)))

        # Model B: Normalized [HA-10pack-10, S1E_extracted_keratin, offset]
        c_s1e, _ = nnls(basis_s1e, ym_w)
        pred_s1e = basis_s1e @ c_s1e
        r2_s1e = float(1.0 - np.sum((ym_w - pred_s1e) ** 2) / ss_tot)
        frac_ker_s1e = float(c_s1e[1] / (c_s1e[0] + c_s1e[1])) if (c_s1e[0] + c_s1e[1]) > 0 else 0.0

        m_am1 = (xg >= 1580.0) & (xg <= 1680.0)
        m_po4 = (xg >= 980.0) & (xg <= 1080.0)

        results.append({
            "nominal_keratin_wt_pct": nominal_wt,
            "label": label,
            "filename": fname,
            "sha256": sha256_file(fpath),
            "drive_file_id": DRIVE_PROVENANCE[fname],
            "po4_peak_au": round(float(np.max(ym_w[m_po4])), 5),
            "amide_i_peak_au": round(float(np.max(ym_w[m_am1])), 5),
            "nnls_raw_c_ha": round(float(c_raw[0]), 5),
            "nnls_raw_c_ker": round(float(c_raw[1]), 5),
            "nnls_raw_ker_fraction_pct": round(frac_ker_raw * 100.0, 2),
            "nnls_raw_r2": round(r2_raw, 4),
            "nnls_raw_rmsd_au": round(rmsd_raw, 5),
            "nnls_s1e_ker_fraction_pct": round(frac_ker_s1e * 100.0, 2),
            "nnls_s1e_r2": round(r2_s1e, 4),
        })

    return {
        "window_cm1": [wn_min, wn_max],
        "n_points": int(len(xg)),
        "endmembers": {
            "hap_primary": "2026-10-09-Marv-HA-64-10pack-10.csv",
            "keratin_primary": "20261015_keratin_Farid_32-7pack.csv",
            "keratin_literature": "S1E_extracted_keratin.csv",
        },
        "mixtures": results,
    }


def extract_all(data_dir: Path, out_dir: Path) -> Dict[str, object]:
    out_dir.mkdir(parents=True, exist_ok=True)
    provenance: Dict[str, Dict[str, object]] = {}
    for fname, fid in DRIVE_PROVENANCE.items():
        p = data_dir / fname
        if not p.exists():
            raise FileNotFoundError(f"Required real source file missing: {p}")
        provenance[fname] = {
            "drive_file_id": fid,
            "bytes": int(p.stat().st_size),
            "sha256": sha256_file(p),
        }

    # Hair packing metrics
    hair_packs = []
    for idx, fname in HAIR_PACK_FILES:
        wn, ab = load_ftir_csv(data_dir / fname)
        m_win = (wn >= 900.0) & (wn <= 1800.0)
        m_am1 = (wn >= 1600.0) & (wn <= 1700.0)
        am1_i = int(np.argmax(ab[m_am1]))
        hair_packs.append({
            "pack": idx,
            "filename": fname,
            "sha256": provenance[fname]["sha256"],
            "max_900_1800_au": round(float(np.max(ab[m_win])), 5),
            "amide_i_peak_au": round(float(ab[m_am1][am1_i]), 5),
            "amide_i_wn_cm1": round(float(wn[m_am1][am1_i]), 2),
        })

    # HAp packing metrics
    hap_packs = []
    for idx, fname in HAP_PACK_FILES:
        wn, ab = load_ftir_csv(data_dir / fname)
        m_win = (wn >= 900.0) & (wn <= 1800.0)
        m_po4 = (wn >= 980.0) & (wn <= 1080.0)
        po4_i = int(np.argmax(ab[m_po4]))
        hap_packs.append({
            "pack": idx,
            "filename": fname,
            "sha256": provenance[fname]["sha256"],
            "max_900_1800_au": round(float(np.max(ab[m_win])), 5),
            "po4_nu3_peak_au": round(float(ab[m_po4][po4_i]), 5),
            "po4_nu3_wn_cm1": round(float(wn[m_po4][po4_i]), 2),
        })

    # QM -> Snell-Fresnel diamond ATR forward models
    wn_qm = np.linspace(900.0, 1800.0, 1801)
    qm_summary = []
    for spec in QM_SPECIES:
        res = forward_model_atr_from_qm(data_dir, wn_qm, spec)
        qm_summary.append({k: v for k, v in res.items() if not isinstance(v, np.ndarray)})

    # NN-CLS on real measured mixtures
    nncls_summary = run_real_nncls(data_dir)

    datasource = {
        "schema": "cochem-scribe-keratin-authentic-datasource/1.0",
        "gate_no_circular_synthesis": True,
        "synthetic_mixtures_used": False,
        "random_noise_used": False,
        "source_files_verified": provenance,
        "hair_packing_series": hair_packs,
        "hap_packing_series": hap_packs,
        "qm_atr_forward_models": qm_summary,
        "pending_qm_campaigns": [
            "hap792_oniom_hessian (792-atom HAp slab ONIOM Hessian; set-aside 2026-11-12, awaiting 80 GB A100 High-RAM)",
            "hair26616_oniom_hessian (26,616-atom alpha-keratin assembly; set-aside 2026-11-12, awaiting 80 GB A100 High-RAM)",
        ],
        "nncls_real_mixtures": nncls_summary,
    }

    ds_path = out_dir / "keratin_authentic_datasource.json"
    ds_path.write_text(json.dumps(datasource, indent=2) + "\n", encoding="utf-8")
    return datasource


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Verify & extract authentic Keratin-Enamel datasource.")
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    ds = extract_all(args.data_dir, args.out_dir)
    print(f"Verified {len(ds['source_files_verified'])} real source files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
