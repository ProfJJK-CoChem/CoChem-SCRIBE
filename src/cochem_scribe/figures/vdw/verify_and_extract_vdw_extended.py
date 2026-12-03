#!/usr/bin/env python3
"""
Layer 1: Verify and extract real staged HCOOH...H2S data into a provenance-locked
JSON datasource (`vdw_extended_datasource.json`) for CoChem-SCRIBE v1.0 Figures
F9 (F_VIB), F_S1, F_S2, F_S3 and standalone booktabs tables T3_vib, T1B, TS3_jet_iso.

Strict Zero-Fabrication Policy:
- Any uncomputed quantity (SAPT2+(3)dMP2, NEB isomerization barriers, individual
  aTZ/aQZ single-basis BSSE points, uncomputed LED/CP isomers, separate C=O vs S-H
  mode-projected shifts) is recorded honestly as `None` (JSON `null`) with an
  explicit `PENDING` flag.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

# Exact molar gas constant in kcal mol^-1 K^-1 (CODATA 2018: 8.314462618 / 4184.0)
R_KCAL_MOL_K: float = 8.314462618 / 4184.0

# IUPAC standard terrestrial isotopic abundances (mole fractions)
NATURAL_ABUNDANCES: dict[str, float] = {
    "12C": 0.9893,
    "13C": 0.0107,
    "16O": 0.99757,
    "18O": 0.00205,
    "32S": 0.9499,
    "34S": 0.0425,
    "1H": 0.999885,
    "2H": 0.000115,
}

# Parent isotopologue fraction for CH2O2...H2S (1 C, 2 O, 1 S, 4 H)
PARENT_FRACTION: float = (
    NATURAL_ABUNDANCES["12C"]
    * (NATURAL_ABUNDANCES["16O"] ** 2)
    * NATURAL_ABUNDANCES["32S"]
    * (NATURAL_ABUNDANCES["1H"] ** 4)
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _opt_float(val: Any) -> float | None:
    if val is None:
        return None
    if isinstance(val, (float, np.floating)) and math.isnan(float(val)):
        return None
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "pending"):
        return None
    return float(s)


def _opt_str(val: Any) -> str | None:
    if val is None:
        return None
    if isinstance(val, (float, np.floating)) and math.isnan(float(val)):
        return None
    s = str(val).strip()
    return s if s and s.lower() not in ("nan", "none") else None


def short_isomer_id(label: str) -> str:
    """'isomer-02 (02/03/04)' -> 'Iso-02'."""
    tok = label.split()[0]
    if tok.startswith("isomer-"):
        return "Iso-" + tok.split("-", 1)[1]
    return tok


def boltzmann_weights(dE_kcal: dict[str, float], temperature_K: float) -> dict[str, float]:
    """Compute normalized Boltzmann weights at temperature_K from relative energies (kcal/mol)."""
    kT = R_KCAL_MOL_K * temperature_K
    e_min = min(dE_kcal.values())
    raw = {k: math.exp(-(v - e_min) / kT) for k, v in dE_kcal.items()}
    z = sum(raw.values())
    return {k: v / z for k, v in raw.items()}


def extract_datasource(data_dir: Path, out_dir: Path) -> dict[str, Any]:
    data_dir = Path(data_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    f_t1a = data_dir / "hcooh-hsh_T1A_rel_energetics.csv"
    f_t1b = data_dir / "hcooh-hsh_T1B_complexation_bsse.csv"
    f_t2b = data_dir / "hcooh-hsh_T2B_geometries_dipoles_vib.csv"
    f_t3 = data_dir / "hcooh-hsh_T3_nbo_qtaim_led.csv"

    for req in (f_t1a, f_t2b, f_t3):
        if not req.exists():
            raise FileNotFoundError(f"Required input CSV missing: {req}")

    df_t1a = pd.read_csv(f_t1a, encoding="utf-8-sig")
    df_t2b = pd.read_csv(f_t2b, encoding="utf-8-sig")
    df_t3 = pd.read_csv(f_t3, encoding="utf-8-sig")
    t1b_present = f_t1b.exists()
    df_t1b = pd.read_csv(f_t1b, encoding="utf-8-sig") if t1b_present else None

    provenance: dict[str, dict[str, Any]] = {}
    for p in (f_t1a, f_t1b, f_t2b, f_t3):
        if p.exists():
            provenance[p.name] = {
                "path": str(p.resolve()),
                "sha256": sha256_file(p),
                "bytes": p.stat().st_size,
                "present": True,
            }
        else:
            provenance[p.name] = {"path": None, "sha256": None, "bytes": 0, "present": False}

    # Verify isomer alignment across required tables
    labels_t1a = df_t1a["isomer_label"].astype(str).tolist()
    labels_t2b = df_t2b["isomer_label"].astype(str).tolist()
    labels_t3 = df_t3["isomer_label"].astype(str).tolist()
    if labels_t1a != labels_t2b or labels_t1a != labels_t3:
        raise ValueError("Isomer label mismatch across T1A, T2B, and T3 CSVs.")
    if df_t1b is not None and df_t1b["isomer_label"].astype(str).tolist() != labels_t1a:
        raise ValueError("Isomer label mismatch in T1B CSV.")

    t2b_by = {str(r["isomer_label"]): r for _, r in df_t2b.iterrows()}
    t3_by = {str(r["isomer_label"]): r for _, r in df_t3.iterrows()}
    t1b_by = {str(r["isomer_label"]): r for _, r in df_t1b.iterrows()} if df_t1b is not None else {}

    isomers: list[dict[str, Any]] = []
    checks: dict[str, Any] = {
        "n_isomers": len(labels_t1a),
        "t1b_present": t1b_present,
        "led_completed_count": 0,
        "led_pending_count": 0,
        "led_max_sum_rule_residual_Eh": 0.0,
        "bsse_cp_completed_count": 0,
        "bsse_cp_pending_count": 0,
        "sapt_completed_count": 0,
        "neb_barriers_completed_count": 0,
        "t1b_identity_max_err_kcal": 0.0,
    }

    for _, r1a in df_t1a.iterrows():
        lbl = str(r1a["isomer_label"])
        r2b = t2b_by[lbl]
        r3 = t3_by[lbl]
        r1b = t1b_by.get(lbl)

        led_elstat = _opt_float(r3["LED_E_elstat_kcal"])
        led_exch = _opt_float(r3["LED_E_exch_kcal"])
        led_disp = _opt_float(r3["LED_E_disp_total_kcal"])
        led_ct = _opt_float(r3["LED_E_CT_total_kcal"])
        led_triples = _opt_float(r3["LED_dE_triples_kcal"])
        led_res = _opt_float(r3["LED_Sum_Rule_Residual_Eh"])
        led_complete = all(x is not None for x in (led_elstat, led_exch, led_disp, led_ct, led_triples))
        if led_complete:
            checks["led_completed_count"] += 1
            if led_res is not None:
                checks["led_max_sum_rule_residual_Eh"] = max(
                    checks["led_max_sum_rule_residual_Eh"], abs(led_res)
                )
        else:
            checks["led_pending_count"] += 1

        # T1B complexation & BSSE fields
        if r1b is not None:
            anchor_level = _opt_str(r1b["anchor_level"])
            de_raw = _opt_float(r1b["D_e_raw_kcal"])
            e_int_cp = _opt_float(r1b["E_int_CP_kcal"])
            e_def = _opt_float(r1b["E_def_kcal"])
            de_cp = _opt_float(r1b["D_e_CP_kcal"])
            bsse = _opt_float(r1b["BSSE_kcal"])
            de_halfcp = _opt_float(r1b["D_e_halfCP_kcal"])
            dzpe = _opt_float(r1b["delta_ZPE_kcal"])
            d0 = _opt_float(r1b["D_0_kcal"])
            lit_bench = _opt_str(r1b["literature_benchmark"])
            t1b_unc = _opt_str(r1b["uncertainty_label"])
        else:
            anchor_level = None
            de_raw = e_int_cp = e_def = de_cp = bsse = de_halfcp = dzpe = d0 = None
            lit_bench = t1b_unc = None

        cp_complete = all(x is not None for x in (de_raw, e_int_cp, e_def, de_cp, bsse, de_halfcp))
        if cp_complete:
            checks["bsse_cp_completed_count"] += 1
            # Verify thermodynamic identities:
            # 1) D_e_CP = -E_int_CP - E_def
            # 2) D_e_halfCP = 0.5 * (D_e_raw + D_e_CP)
            # 3) BSSE = D_e_raw - D_e_CP
            err1 = abs(de_cp - (-e_int_cp - e_def))
            err2 = abs(de_halfcp - 0.5 * (de_raw + de_cp))
            err3 = abs(bsse - (de_raw - de_cp))
            checks["t1b_identity_max_err_kcal"] = max(
                checks["t1b_identity_max_err_kcal"], err1, err2, err3
            )
        else:
            checks["bsse_cp_pending_count"] += 1

        rec: dict[str, Any] = {
            "isomer_label": lbl,
            "short_id": short_isomer_id(lbl),
            "motif_family": str(r1a["motif_family"]).strip(),
            "hcooh_form": str(r1a["hcooh_form"]).strip(),
            "energetics": {
                "dE_e_revDSD_kcal": _opt_float(r1a["dE_e_revDSD_kcal"]),
                "dE_0_revDSD_kcal": _opt_float(r1a["dE_0_revDSD_kcal"]),
                "dE_e_DLPNO_kcal": _opt_float(r1a["dE_e_DLPNO_kcal"]),
                "dE_0_DLPNO_kcal": _opt_float(r1a["dE_0_DLPNO_kcal"]),
                "uncertainty_label": _opt_str(r1a["uncertainty_label"]),
            },
            "geometry_dipole_vib": {
                "primary_contact": _opt_str(r2b["primary_contact"]),
                "r_primary_A": _opt_float(r2b["r_primary_A"]),
                "secondary_contact": _opt_str(r2b["secondary_contact"]),
                "r_secondary_A": _opt_float(r2b["r_secondary_A"]),
                "R_COM_A": _opt_float(r2b["R_COM_A"]),
                "mu_a_D": _opt_float(r2b["mu_a_D"]),
                "mu_b_D": _opt_float(r2b["mu_b_D"]),
                "mu_c_D": _opt_float(r2b["mu_c_D"]),
                "mu_tot_D": _opt_float(r2b["mu_tot_D"]),
                "nu_OH_shift_cm1": _opt_float(r2b["nu_OH_shift_cm1"]),
                "nu_secondary_shift_cm1": _opt_float(r2b["nu_secondary_shift_cm1"]),
                "nu_CO_shift_cm1": None,  # PENDING individual mode projection
                "nu_SH_shift_cm1": None,  # PENDING individual mode projection
                "softest_mode_cm1": _opt_float(r2b["softest_mode_cm1"]),
            },
            "nbo_qtaim_led": {
                "primary_nbo": _opt_str(r3["primary_nbo"]),
                "E2_primary_kcal": _opt_float(r3["E2_primary_kcal"]),
                "secondary_nbo": _opt_str(r3["secondary_nbo"]),
                "E2_secondary_kcal": _opt_float(r3["E2_secondary_kcal"]),
                "Delta_q_NPA_me": _opt_float(r3["Delta_q_NPA_me"]),
                "QTAIM_rho_BCP_au": _opt_float(r3["QTAIM_rho_BCP_au"]),
                "QTAIM_laplacian_BCP_au": _opt_float(r3["QTAIM_laplacian_BCP_au"]),
                "QTAIM_H_BCP_au": _opt_float(r3["QTAIM_H_BCP_au"]),
                "QTAIM_ellipticity": _opt_float(r3["QTAIM_ellipticity"]),
                "LED_complete": led_complete,
                "LED_E_elstat_kcal": led_elstat,
                "LED_E_exch_kcal": led_exch,
                "LED_E_disp_total_kcal": led_disp,
                "LED_E_CT_total_kcal": led_ct,
                "LED_dE_triples_kcal": led_triples,
                "LED_E_total_attr_kcal": (
                    round(led_elstat + led_exch + led_disp + led_ct + led_triples, 6)
                    if led_complete
                    else None
                ),
                "LED_Sum_Rule_Residual_Eh": led_res,
                "SAPT2p3_dMP2_status": "PENDING",
                "SAPT_E_elstat_kcal": None,
                "SAPT_E_exch_kcal": None,
                "SAPT_E_ind_kcal": None,
                "SAPT_E_disp_kcal": None,
                "SAPT_E_total_kcal": None,
            },
            "complexation_bsse": {
                "anchor_level": anchor_level,
                "cp_complete": cp_complete,
                "D_e_raw_kcal": de_raw,
                "E_int_CP_kcal": e_int_cp,
                "E_def_kcal": e_def,
                "D_e_CP_kcal": de_cp,
                "BSSE_kcal": bsse,
                "D_e_halfCP_kcal": de_halfcp,
                "delta_ZPE_kcal": dzpe,
                "D_0_kcal": d0,
                "literature_benchmark": lit_bench,
                "uncertainty_label": t1b_unc,
                # Individual basis-set single points before CBS extrapolation are PENDING
                "aTZ_D_e_CP_kcal": None,
                "aTZ_BSSE_kcal": None,
                "aQZ_D_e_CP_kcal": None,
                "aQZ_BSSE_kcal": None,
            },
        }
        isomers.append(rec)

    # Boltzmann populations at 298.15 K (pre-expansion) and 2.0 K (jet thermodynamic limit)
    dE0_all = {r["short_id"]: r["energetics"]["dE_0_DLPNO_kcal"] for r in isomers}
    w_298 = boltzmann_weights(dE0_all, 298.15)
    w_2 = boltzmann_weights(dE0_all, 2.0)

    # Manifold-separated 2 K relaxation (trans vs cis separated by high HCOOH torsional barrier)
    trans_ids = [r["short_id"] for r in isomers if r["hcooh_form"] == "trans"]
    cis_ids = [r["short_id"] for r in isomers if r["hcooh_form"] == "cis"]
    w_298_trans_sum = sum(w_298[k] for k in trans_ids)
    w_298_cis_sum = sum(w_298[k] for k in cis_ids)
    w_2_trans_cond = boltzmann_weights({k: dE0_all[k] for k in trans_ids}, 2.0)
    w_2_cis_cond = boltzmann_weights({k: dE0_all[k] for k in cis_ids}, 2.0)

    for rec in isomers:
        sid = rec["short_id"]
        trapped_2k = (
            w_298_trans_sum * w_2_trans_cond[sid]
            if rec["hcooh_form"] == "trans"
            else w_298_cis_sum * w_2_cis_cond[sid]
        )
        rec["jet_kinetics"] = {
            "w_298K": w_298[sid],
            "w_2K_thermodynamic": w_2[sid],
            "w_2K_cis_trans_trapped": trapped_2k,
            "NEB_barrier_to_global_min_kcal": None,  # PENDING NEB calculations
            "NEB_status": "PENDING",
        }

    # Vibrational-electronic correlations (real data)
    abs_oh = np.array([abs(r["geometry_dipole_vib"]["nu_OH_shift_cm1"]) for r in isomers], float)
    e2_pri = np.array([r["nbo_qtaim_led"]["E2_primary_kcal"] for r in isomers], float)
    rho_bcp = np.array([r["nbo_qtaim_led"]["QTAIM_rho_BCP_au"] for r in isomers], float)
    r_oh_e2 = float(np.corrcoef(abs_oh, e2_pri)[0, 1])
    r_oh_rho = float(np.corrcoef(abs_oh, rho_bcp)[0, 1])

    # Isotopologue visibility model (Panel F_S3b & Table TS3_jet_iso)
    # Reference parent signal: Iso-00 at 2 K jet (w_trapped ~ 0.99997, mu_tot = 1.059 D)
    # Also compute for Iso-01 (pre-expansion 298 K trapped if barrier > 2 kcal/mol) and
    # Iso-08 (cis global min, high dipole mu_tot = 5.178 D, trapped from 298 K cis manifold).
    # Relative FTMW intensity proxy: I_rel = (w * f_iso * mu_tot^2) / (w_ref * f_parent * mu_ref^2)
    iso_by_sid = {r["short_id"]: r for r in isomers}
    ref_mu2 = iso_by_sid["Iso-00"]["geometry_dipole_vib"]["mu_tot_D"] ** 2
    ref_norm = iso_by_sid["Iso-00"]["jet_kinetics"]["w_2K_cis_trans_trapped"] * PARENT_FRACTION * ref_mu2

    isotopologue_species = [
        ("Parent", PARENT_FRACTION, "Natural abundance (all major isotopes)"),
        ("34S", PARENT_FRACTION * (NATURAL_ABUNDANCES["34S"] / NATURAL_ABUNDANCES["32S"]), "Natural abundance (4.25% 34S)"),
        ("13C", PARENT_FRACTION * (NATURAL_ABUNDANCES["13C"] / NATURAL_ABUNDANCES["12C"]), "Natural abundance (1.07% 13C)"),
        ("18O (single site)", PARENT_FRACTION * (NATURAL_ABUNDANCES["18O"] / NATURAL_ABUNDANCES["16O"]), "Natural abundance (0.205% per O site)"),
        ("D-enriched (50%)", PARENT_FRACTION * 0.50, "50% D/H enriched sample (Kraitchman)"),
    ]

    # Evaluated conformer scenarios for F_S3(b):
    # 1) Iso-00 (2 K jet global minimum, w ~ 1.000)
    # 2) Iso-01 (298 K pre-expansion trapped upper bound, w_298 = 0.0340)
    # 3) Iso-02 (298 K pre-expansion trapped upper bound, w_298 = 0.0086)
    # 4) Iso-08 (cis-HCOOH trapped local minimum from 298 K cis manifold, w_cis_298 = 6.99e-4, mu = 5.18 D)
    conformer_scenarios = [
        ("Iso-00", "2 K global min", iso_by_sid["Iso-00"]["jet_kinetics"]["w_2K_cis_trans_trapped"]),
        ("Iso-01", "298 K trapped UB", iso_by_sid["Iso-01"]["jet_kinetics"]["w_298K"]),
        ("Iso-02", "298 K trapped UB", iso_by_sid["Iso-02"]["jet_kinetics"]["w_298K"]),
        ("Iso-08", "2 K cis-trapped", iso_by_sid["Iso-08"]["jet_kinetics"]["w_2K_cis_trans_trapped"]),
    ]

    ftmw_floor_rel = 1.0e-3  # 1000:1 parent S/N dynamic range -> 1e-3 detection floor
    isotopologue_rows: list[dict[str, Any]] = []
    for sid, regime, weight in conformer_scenarios:
        mu_tot = iso_by_sid[sid]["geometry_dipole_vib"]["mu_tot_D"]
        for sp_name, frac, note in isotopologue_species:
            pop_eff = weight * frac
            i_rel = (pop_eff * (mu_tot ** 2)) / ref_norm
            isotopologue_rows.append(
                {
                    "short_id": sid,
                    "isomer_label": iso_by_sid[sid]["isomer_label"],
                    "motif_family": iso_by_sid[sid]["motif_family"],
                    "regime": regime,
                    "conformer_weight": weight,
                    "mu_tot_D": mu_tot,
                    "isotopologue": sp_name,
                    "abundance_fraction": frac,
                    "effective_population": pop_eff,
                    "ftmw_rel_signal": i_rel,
                    "above_ftmw_floor": bool(i_rel >= ftmw_floor_rel),
                    "note": note,
                }
            )

    payload: dict[str, Any] = {
        "schema_version": "cochem-scribe-vdw-extended/1.0",
        "system": "HCOOH...H2S",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "constants": {
            "R_kcal_mol_K": R_KCAL_MOL_K,
            "T_nozzle_K": 298.15,
            "T_jet_K": 2.0,
            "ftmw_rel_sn_floor": ftmw_floor_rel,
            "parent_natural_abundance": PARENT_FRACTION,
            "natural_abundances": NATURAL_ABUNDANCES,
        },
        "input_provenance": provenance,
        "pending_flags": {
            "SAPT2p3_dMP2": "PENDING (0/8 isomers computed)",
            "NEB_isomerization_barriers": "PENDING (0/8 paths computed)",
            "BSSE_individual_aTZ_aQZ": "PENDING (CBS(aTZ,aQZ) staged for Iso-00, Iso-01, Iso-08; 5 isomers at revDSD)",
            "LED_remaining_4_isomers": "PENDING (Iso-06, Iso-08, Iso-10, Iso-13)",
            "separate_CO_SH_mode_projection": "PENDING (nu_OH and nu_secondary staged in T2B)",
        },
        "summary_stats": {
            "pearson_r_abs_dnuOH_vs_E2_primary": r_oh_e2,
            "pearson_r_abs_dnuOH_vs_QTAIM_rho": r_oh_rho,
            "w_298K_trans_manifold_sum": w_298_trans_sum,
            "w_298K_cis_manifold_sum": w_298_cis_sum,
        },
        "checks": checks,
        "isomers": isomers,
        "isotopologues": isotopologue_rows,
    }

    out_path = out_dir / "vdw_extended_datasource.json"
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Layer 1: Verify & extract HCOOH...H2S extended datasource.")
    parser.add_argument("--data-dir", type=Path, required=True, help="Directory with staged CSV files")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for JSON datasource")
    args = parser.parse_args(argv)
    payload = extract_datasource(args.data_dir, args.out_dir)
    c = payload["checks"]
    print(
        f"OK vdw_extended_datasource.json: n_isomers={c['n_isomers']}, "
        f"LED={c['led_completed_count']}/8, BSSE_CP={c['bsse_cp_completed_count']}/8, "
        f"SAPT=PENDING, NEB=PENDING, max_T1B_id_err={c['t1b_identity_max_err_kcal']:.2e} kcal/mol"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
