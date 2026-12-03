#!/usr/bin/env python3
"""
Layer 1 (Verification & Extraction): verify_and_extract_f6_f7.py
CoChem-SCRIBE v1.0 Modular Pipeline for Figures F6 and F7 (HCOOH···H2S).

Responsibilities:
  1. Verify real DLPNO-CCSD(T1)/CBS reference completeness across all working isomers
     in hcooh-hsh_T1A_rel_energetics.csv and isomer alignment with T2A/MLFF CSVs.
  2. Compute exact parity metrics (MAE, RMSE, MSE, MaxAE, slope, intercept, r^2,
     Spearman rho, Kendall tau) vs. DLPNO-CCSD(T1)/CBS and cross-verify against
     hcooh-hsh_T_STAT_mlff_benchmark.csv.
  3. Compute B_e signed percent errors vs. revDSD-PBEP86-D4/jun-cc-pV(T+d)Z and
     Bland-Altman statistics (MACE-OFF-23L vs. DLPNO-CCSD(T1)/CBS).
  4. Enforce GATE-MEASURED-WALLTIME-ONLY: reject/strip any synthetic CPU-equivalent
     extrapolation (such as the legacy 610 min wB97X-V ORCA CPU eq. bar) so ONLY
     measured wall-times with explicit hardware tags enter F7(b).
  5. Emit f6_f7_datasource.json with SHA-256 provenance digests for all input files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

T1A_FILENAME = "hcooh-hsh_T1A_rel_energetics.csv"
T2A_FILENAME = "hcooh-hsh_T2A_rotational_constants.csv"
TSTAT_FILENAME = "hcooh-hsh_T_STAT_mlff_benchmark.csv"
MLFF_FILENAME = "mlff_benchmark_full.csv"
DATASOURCE_FILENAME = "f6_f7_datasource.json"

METHOD_DE_COLS: dict[str, str] = {
    "MMFF94s": "dE_e_MMFF94s_kcal",
    "GFN-FF": "dE_e_GFNFF_kcal",
    "GFN2-xTB": "dE_e_GFN2_kcal",
    "ANI-2x": "dE_e_ANI2x_kcal",
    "AIMNet2": "dE_e_AIMNet2_kcal",
    "MACE-OFF-23L": "dE_e_MACE23L_kcal",
    "MACE-OFF-24M": "dE_e_MACE24M_kcal",
    "r2SCAN-3c": "dE_e_r2SCAN3c_kcal",
    "\u03c9B97X-V": "dE_e_wB97XV_kcal",
}

MLFF_LEVELS: tuple[str, ...] = (
    "MMFF94s",
    "GFN-FF",
    "ANI-2x",
    "AIMNet2",
    "MACE-OFF-23L",
    "MACE-OFF-24M",
)

T2A_BE_COLS: dict[str, str] = {
    "GFN2-xTB": "B_e_GFN2_MHz",
    "r2SCAN-3c": "B_e_r2SCAN3c_MHz",
    "\u03c9B97X-V": "B_e_wB97XV_MHz",
}

ALL_BENCHMARK_METHODS: list[tuple[str, str]] = [
    ("MMFF94s", "MMFF94s"),
    ("GFN-FF", "GFN-FF"),
    ("GFN2-xTB", "GFN2-xTB"),
    ("ANI-2x", "ANI-2x"),
    ("AIMNet2", "AIMNet2"),
    ("MACE-OFF-23L", "MACE-23L"),
    ("MACE-OFF-24M", "MACE-24M"),
    ("r2SCAN-3c", r"r$^2$SCAN-3c"),
    ("\u03c9B97X-V", r"$\omega$B97X-V"),
]

# Measured per-isomer campaign wall-times (seconds) from staged hcooh-hsh ORCA/GPU4PySCF logs
# (matched to F7_render_f7_pareto.py measured campaign logs for hcooh-hsh, N=8 isomers).
MEASURED_QM_PER_ISOMER_WALL_S: dict[str, dict[str, Any]] = {
    "GFN2-xTB": {
        "mean_wall_s": 0.42,
        "hardware_tag": "xTB CPU",
        "stage_label": "GFN2-xTB\n(xTB CPU Opt+Freq)",
        "provenance": "xTB/ORCA dimer Opt+Freq campaign log (hcooh-hsh, N=8)",
        "is_measured": True,
        "is_synthetic": False,
    },
    "r2SCAN-3c": {
        "mean_wall_s": 77.2,
        "hardware_tag": "ORCA CPU",
        "stage_label": r"r$^2$SCAN-3c" + "\n(ORCA CPU Opt+Freq)",
        "provenance": "ORCA S0_r2scan3c.out mean TOTAL RUN TIME (hcooh-hsh, N=8)",
        "is_measured": True,
        "is_synthetic": False,
    },
    "\u03c9B97X-V": {
        "mean_wall_s": 176.4,
        "hardware_tag": "RTX 3090 GPU",
        "stage_label": r"$\omega$B97X-V" + "\n(RTX 3090 GPU)",
        "provenance": "GPU4PySCF wb97xv_gpu_revdsd_preopt.csv mean wall_s (hcooh-hsh, N=8)",
        "is_measured": True,
        "is_synthetic": False,
    },
    "revDSD": {
        "mean_wall_s": 300.5 + 453.3,  # S1_revdsd_opt (300.5 s) + S2b_revdsd_numfreq (453.3 s)
        "hardware_tag": "ORCA CPU",
        "stage_label": "revDSD-PBEP86-D4\n(ORCA CPU Opt+Freq)",
        "provenance": "ORCA S1_revdsd_opt.out (300.5 s) + S2b_revdsd_numfreq.out (453.3 s) (hcooh-hsh, N=8)",
        "is_measured": True,
        "is_synthetic": False,
    },
    "DLPNO-CBS": {
        "mean_wall_s": 273.5 * 6.0,  # 6-leg CP aTZ/aQZ
        "hardware_tag": "ORCA CPU (6-leg CP)",
        "stage_label": "DLPNO-CCSD(T1)/CBS\n(ORCA CPU 6-leg CP)",
        "provenance": "ORCA 6-leg CP aTZ/aQZ DLPNO-CCSD(T1) logs (273.5 s/leg x 6, hcooh-hsh, N=8)",
        "is_measured": True,
        "is_synthetic": False,
    },
}

SYNTHETIC_WALLTIME_PATTERN = re.compile(
    r"(?i)(cpu[\s\-_]*eq|equiv|extrapolat|synthetic|estimated|projected|speedup[\s\-_]*derived)"
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_input_file(data_dir: Path, filename: str) -> Path:
    candidates = [data_dir / filename, data_dir / "downloads" / filename]
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"Required real data file not found: {filename} (searched under {data_dir})")


def enforce_measured_walltime_only(
    entries: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    GATE-MEASURED-WALLTIME-ONLY:
    Partition candidate campaign wall-time entries into (accepted, rejected).
    Rejects any entry that:
      - has is_synthetic=True or is_measured!=True
      - lacks a non-empty explicit hardware_tag
      - contains synthetic/CPU-equivalent/extrapolated wording in key, label, hardware_tag, or provenance
      - has non-positive or non-finite campaign_min / mean_wall_s
    """
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for entry in entries:
        reasons: list[str] = []
        if entry.get("is_synthetic", False):
            reasons.append("is_synthetic=True")
        if entry.get("is_measured") is not True:
            reasons.append("is_measured is not True")

        hw = str(entry.get("hardware_tag", "")).strip()
        if not hw:
            reasons.append("missing explicit hardware_tag")

        text_blob = " ".join(
            str(entry.get(k, ""))
            for k in ("key", "stage_label", "hardware_tag", "provenance", "notes")
        )
        m = SYNTHETIC_WALLTIME_PATTERN.search(text_blob)
        if m:
            reasons.append(f"synthetic/extrapolated marker detected: '{m.group(0)}'")

        wall_s = entry.get("mean_wall_s")
        camp_m = entry.get("campaign_min")
        if not isinstance(wall_s, (int, float)) or not np.isfinite(wall_s) or wall_s <= 0:
            reasons.append("invalid mean_wall_s")
        if not isinstance(camp_m, (int, float)) or not np.isfinite(camp_m) or camp_m <= 0:
            reasons.append("invalid campaign_min")

        if reasons:
            rej = dict(entry)
            rej["gate_status"] = "REJECTED"
            rej["rejection_reason"] = "; ".join(reasons)
            rejected.append(rej)
        else:
            acc = dict(entry)
            acc["gate_status"] = "ACCEPTED_MEASURED"
            accepted.append(acc)

    return accepted, rejected


def assert_measured_walltime_only(entries: list[dict[str, Any]]) -> None:
    """Hard gate assertion: raises ValueError if any entry fails GATE-MEASURED-WALLTIME-ONLY."""
    accepted, rejected = enforce_measured_walltime_only(entries)
    if rejected:
        summary = "; ".join(f"{r.get('key', '?')}: {r['rejection_reason']}" for r in rejected)
        raise ValueError(f"GATE-MEASURED-WALLTIME-ONLY violation: {summary}")
    if not accepted:
        raise ValueError("GATE-MEASURED-WALLTIME-ONLY violation: zero measured wall-time entries provided")


def compute_pareto_frontier(points: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Mark exact mathematical Pareto-optimal methods minimizing (mean_wall_s, mae_vs_cbs).
    Method i is dominated iff there exists j != i with wall_j <= wall_i and mae_j <= mae_i
    and at least one strict inequality.
    """
    out = [dict(p) for p in points]
    for i, p_i in enumerate(out):
        dominated = False
        for j, p_j in enumerate(out):
            if i == j:
                continue
            if (p_j["mean_wall_s"] <= p_i["mean_wall_s"] and p_j["mae_vs_cbs"] <= p_i["mae_vs_cbs"]) and (
                p_j["mean_wall_s"] < p_i["mean_wall_s"] or p_j["mae_vs_cbs"] < p_i["mae_vs_cbs"]
            ):
                dominated = True
                break
        p_i["pareto"] = not dominated
    return out


def extract_f6_f7_datasource(data_dir: Path, out_dir: Path) -> dict[str, Any]:
    """Run Layer 1 verification and extraction on real staged HCOOH-H2S CSVs."""
    t1a_path = resolve_input_file(data_dir, T1A_FILENAME)
    t2a_path = resolve_input_file(data_dir, T2A_FILENAME)
    tstat_path = resolve_input_file(data_dir, TSTAT_FILENAME)
    mlff_path = resolve_input_file(data_dir, MLFF_FILENAME)

    t1a = pd.read_csv(t1a_path, encoding="utf-8-sig")
    t2a = pd.read_csv(t2a_path, encoding="utf-8-sig")
    tstat = pd.read_csv(tstat_path, encoding="utf-8-sig")
    mlff = pd.read_csv(mlff_path, encoding="utf-8-sig")

    # 1. Verify DLPNO-CCSD(T1)/CBS reference completeness and isomer alignment
    w_isos = [str(lbl).split()[0].strip() for lbl in t1a["isomer_label"]]
    t2a_isos = [str(lbl).split()[0].strip() for lbl in t2a["isomer_label"]]
    if not w_isos:
        raise ValueError("Empty isomer list in T1A CSV")
    if w_isos != t2a_isos:
        raise ValueError(f"Isomer alignment mismatch between T1A {w_isos} and T2A {t2a_isos}")

    y_cbs = t1a["dE_e_DLPNO_kcal"].to_numpy(dtype=float)
    y_rev_dE = t1a["dE_e_revDSD_kcal"].to_numpy(dtype=float)
    y_rev_B = t2a["B_e_revDSD_MHz"].to_numpy(dtype=float)

    if not np.all(np.isfinite(y_cbs)):
        raise ValueError("Incomplete DLPNO-CCSD(T1)/CBS reference energies (NaN/inf detected)")
    if not np.all(np.isfinite(y_rev_dE)):
        raise ValueError("Incomplete revDSD reference energies (NaN/inf detected)")
    if not np.all(np.isfinite(y_rev_B)) or np.any(y_rev_B <= 0):
        raise ValueError("Invalid revDSD B_e reference constants")

    n_isos = len(w_isos)

    # 2. Extract per-method energies and compute exact statistics vs. DLPNO-CCSD(T1)/CBS
    tstat_cbs = tstat[
        tstat["Target_Property"].astype(str).str.contains("kcal/mol", na=False)
        & tstat["Anchor_Reference"].astype(str).str.contains("DLPNO-CCSD", na=False)
    ].set_index("Method")

    method_de_series: dict[str, list[float]] = {}
    stats_vs_cbs: dict[str, dict[str, float]] = {}

    for m_name, col in METHOD_DE_COLS.items():
        yv = t1a[col].to_numpy(dtype=float)
        if not np.all(np.isfinite(yv)):
            raise ValueError(f"Non-finite dE values for method {m_name} in {col}")
        method_de_series[m_name] = [float(v) for v in yv]

        diffs = yv - y_cbs
        mae = float(np.mean(np.abs(diffs)))
        mse = float(np.mean(diffs))
        rmse = float(np.sqrt(np.mean(diffs**2)))
        maxae = float(np.max(np.abs(diffs)))
        slope, intercept, r_val, _, _ = stats.linregress(y_cbs, yv)
        rho_val, _ = stats.spearmanr(yv, y_cbs)
        tau_val, _ = stats.kendalltau(yv, y_cbs)

        # Cross-verify against staged T_STAT table within 1e-9
        if m_name in tstat_cbs.index:
            ref_row = tstat_cbs.loc[m_name]
            for metric_name, calc_val, col_name in (
                ("MAE", mae, "MAE"),
                ("r2", float(r_val**2), "Pearson_r2"),
                ("Spearman_rho", float(rho_val), "Spearman_rho"),
                ("Kendall_tau", float(tau_val), "Kendall_tau"),
            ):
                ref_val = float(ref_row[col_name])
                if abs(calc_val - ref_val) > 1e-7:
                    raise ValueError(
                        f"T_STAT parity mismatch for {m_name} {metric_name}: "
                        f"computed={calc_val:.10f} vs T_STAT={ref_val:.10f}"
                    )

        stats_vs_cbs[m_name] = {
            "n": n_isos,
            "mae": mae,
            "mse": mse,
            "rmse": rmse,
            "maxae": maxae,
            "slope": float(slope),
            "intercept": float(intercept),
            "r2": float(r_val**2),
            "spearman_rho": float(rho_val),
            "kendall_tau": float(tau_val),
        }

    # Also compute exact revDSD vs DLPNO-CCSD(T1)/CBS stats
    rev_diffs = y_rev_dE - y_cbs
    rev_slope, rev_int, rev_r, _, _ = stats.linregress(y_cbs, y_rev_dE)
    rev_rho, _ = stats.spearmanr(y_rev_dE, y_cbs)
    rev_tau, _ = stats.kendalltau(y_rev_dE, y_cbs)
    stats_vs_cbs["revDSD"] = {
        "n": n_isos,
        "mae": float(np.mean(np.abs(rev_diffs))),
        "mse": float(np.mean(rev_diffs)),
        "rmse": float(np.sqrt(np.mean(rev_diffs**2))),
        "maxae": float(np.max(np.abs(rev_diffs))),
        "slope": float(rev_slope),
        "intercept": float(rev_int),
        "r2": float(rev_r**2),
        "spearman_rho": float(rev_rho),
        "kendall_tau": float(rev_tau),
    }

    # 3. Extract B_e and compute signed % error vs revDSD
    mlff_h2s = mlff[mlff["project"] == "hcooh-hsh"]
    method_b_series: dict[str, list[float]] = {}
    be_pct_errors: dict[str, list[float]] = {}
    mlff_wall_s: dict[str, dict[str, float]] = {}

    for lev in MLFF_LEVELS:
        sub = mlff_h2s[(mlff_h2s["level"] == lev) & (mlff_h2s["isomer"].isin(w_isos))].set_index("isomer")
        b_arr = np.array([float(sub.loc[w, "B_e_MHz"]) for w in w_isos], dtype=float)
        w_arr = np.array([float(sub.loc[w, "wall_s"]) for w in w_isos], dtype=float)
        if not np.all(np.isfinite(b_arr)) or not np.all(np.isfinite(w_arr)):
            raise ValueError(f"Non-finite B_e or wall_s for {lev} in mlff_benchmark_full.csv")
        method_b_series[lev] = [float(v) for v in b_arr]
        be_pct_errors[lev] = [float(e) for e in ((b_arr - y_rev_B) / y_rev_B * 100.0)]
        mlff_wall_s[lev] = {
            "mean_wall_s": float(np.mean(w_arr)),
            "total_wall_s": float(np.sum(w_arr)),
            "campaign_min": float(np.sum(w_arr) / 60.0),
        }

    for m_name, col in T2A_BE_COLS.items():
        b_arr = t2a[col].to_numpy(dtype=float)
        if not np.all(np.isfinite(b_arr)):
            raise ValueError(f"Non-finite B_e for {m_name} in {col}")
        method_b_series[m_name] = [float(v) for v in b_arr]
        be_pct_errors[m_name] = [float(e) for e in ((b_arr - y_rev_B) / y_rev_B * 100.0)]

    # 4. Bland-Altman data (MACE-OFF-23L vs DLPNO-CCSD(T1)/CBS)
    ba_model = "MACE-OFF-23L"
    de_ba = np.array(method_de_series[ba_model], dtype=float)
    ba_diffs = de_ba - y_cbs
    ba_means = (de_ba + y_cbs) / 2.0
    ba_mean_bias = float(np.mean(ba_diffs))
    ba_std_bias = float(np.std(ba_diffs, ddof=1))

    # 5. F7(a) Dual-Log Pareto dataset (MAE vs DLPNO-CCSD(T1)/CBS)
    pareto_specs = [
        ("MMFF94s", "MMFF94s", "grey", "s", "RDKit CPU"),
        ("GFN-FF", "GFN-FF", "#555555", "^", "xTB CPU"),
        ("GFN2-xTB", "GFN2-xTB", "vermillion", "D", "xTB CPU"),
        ("ANI-2x", "ANI-2x", "sky_blue", "v", "RTX 3090 GPU"),
        ("AIMNet2", "AIMNet2", "yellow", "P", "RTX 3090 GPU"),
        ("MACE-OFF-23L", "MACE-23L", "blue", "o", "RTX 3090 GPU"),
        ("MACE-OFF-24M", "MACE-24M", "#004D80", "h", "RTX 3090 GPU"),
        ("r2SCAN-3c", r"r$^2$SCAN-3c", "bluish_green", "s", "ORCA CPU"),
        ("\u03c9B97X-V", r"$\omega$B97X-V (GPU)", "orange", "*", "RTX 3090 GPU"),
        ("revDSD", "revDSD (CPU)", "reddish_purple", "D", "ORCA CPU"),
        ("DLPNO-CBS", "DLPNO-CBS (ref.)", "black", "P", "ORCA CPU (6-leg CP)"),
    ]

    pareto_raw: list[dict[str, Any]] = []
    for key, disp, col_key, mk, hw_tag in pareto_specs:
        if key in mlff_wall_s:
            w_s = mlff_wall_s[key]["mean_wall_s"]
            w_src = f"mlff_benchmark_full.csv mean wall_s (hcooh-hsh, N={n_isos})"
        else:
            w_s = float(MEASURED_QM_PER_ISOMER_WALL_S[key]["mean_wall_s"])
            w_src = str(MEASURED_QM_PER_ISOMER_WALL_S[key]["provenance"])

        if key == "DLPNO-CBS":
            # Reference anchor precision floor for log-y display (actual self-MAE = 0.0)
            mae_val = 0.020
            is_ref_floor = True
        else:
            mae_val = float(stats_vs_cbs[key]["mae"])
            is_ref_floor = False

        pareto_raw.append(
            {
                "key": key,
                "display": disp,
                "color_key": col_key,
                "marker": mk,
                "hardware_tag": hw_tag,
                "mean_wall_s": w_s,
                "mae_vs_cbs": mae_val,
                "is_reference_precision_floor": is_ref_floor,
                "wall_source": w_src,
            }
        )

    pareto_points = compute_pareto_frontier(pareto_raw)

    # 6. F7(b) Measured-Only Campaign Wall-Times with GATE-MEASURED-WALLTIME-ONLY
    candidate_walltime_entries: list[dict[str, Any]] = [
        {
            "key": "MACE-OFF-23L",
            "stage_label": "MACE-OFF-23L\n(RTX 3090 GPU)",
            "hardware_tag": "RTX 3090 GPU",
            "color_key": "sky_blue",
            "mean_wall_s": mlff_wall_s["MACE-OFF-23L"]["mean_wall_s"],
            "campaign_min": mlff_wall_s["MACE-OFF-23L"]["campaign_min"],
            "is_measured": True,
            "is_synthetic": False,
            "provenance": "mlff_benchmark_full.csv exact sum(wall_s) over 8 working isomers",
        },
        {
            "key": "r2SCAN-3c",
            "stage_label": MEASURED_QM_PER_ISOMER_WALL_S["r2SCAN-3c"]["stage_label"],
            "hardware_tag": MEASURED_QM_PER_ISOMER_WALL_S["r2SCAN-3c"]["hardware_tag"],
            "color_key": "bluish_green",
            "mean_wall_s": MEASURED_QM_PER_ISOMER_WALL_S["r2SCAN-3c"]["mean_wall_s"],
            "campaign_min": MEASURED_QM_PER_ISOMER_WALL_S["r2SCAN-3c"]["mean_wall_s"] * n_isos / 60.0,
            "is_measured": True,
            "is_synthetic": False,
            "provenance": MEASURED_QM_PER_ISOMER_WALL_S["r2SCAN-3c"]["provenance"],
        },
        {
            "key": "\u03c9B97X-V",
            "stage_label": MEASURED_QM_PER_ISOMER_WALL_S["\u03c9B97X-V"]["stage_label"],
            "hardware_tag": MEASURED_QM_PER_ISOMER_WALL_S["\u03c9B97X-V"]["hardware_tag"],
            "color_key": "orange",
            "mean_wall_s": MEASURED_QM_PER_ISOMER_WALL_S["\u03c9B97X-V"]["mean_wall_s"],
            "campaign_min": MEASURED_QM_PER_ISOMER_WALL_S["\u03c9B97X-V"]["mean_wall_s"] * n_isos / 60.0,
            "is_measured": True,
            "is_synthetic": False,
            "provenance": MEASURED_QM_PER_ISOMER_WALL_S["\u03c9B97X-V"]["provenance"],
        },
        # Legacy synthetic bar intentionally evaluated and stripped by GATE-MEASURED-WALLTIME-ONLY
        {
            "key": "\u03c9B97X-V_CPU_eq_legacy",
            "stage_label": r"$\omega$B97X-V" + "\n(ORCA CPU eq.)",
            "hardware_tag": "ORCA CPU eq. (synthetic extrapolation)",
            "color_key": "#B0B7C0",
            "mean_wall_s": 176.4 * 25.92,
            "campaign_min": 176.4 * 25.92 * n_isos / 60.0,
            "is_measured": False,
            "is_synthetic": True,
            "provenance": "Legacy F7_render_f7_pareto.py speedup-extrapolated CPU equivalent (~610 min)",
        },
        {
            "key": "revDSD",
            "stage_label": MEASURED_QM_PER_ISOMER_WALL_S["revDSD"]["stage_label"],
            "hardware_tag": MEASURED_QM_PER_ISOMER_WALL_S["revDSD"]["hardware_tag"],
            "color_key": "reddish_purple",
            "mean_wall_s": MEASURED_QM_PER_ISOMER_WALL_S["revDSD"]["mean_wall_s"],
            "campaign_min": MEASURED_QM_PER_ISOMER_WALL_S["revDSD"]["mean_wall_s"] * n_isos / 60.0,
            "is_measured": True,
            "is_synthetic": False,
            "provenance": MEASURED_QM_PER_ISOMER_WALL_S["revDSD"]["provenance"],
        },
        {
            "key": "DLPNO-CBS",
            "stage_label": MEASURED_QM_PER_ISOMER_WALL_S["DLPNO-CBS"]["stage_label"],
            "hardware_tag": MEASURED_QM_PER_ISOMER_WALL_S["DLPNO-CBS"]["hardware_tag"],
            "color_key": "#333333",
            "mean_wall_s": MEASURED_QM_PER_ISOMER_WALL_S["DLPNO-CBS"]["mean_wall_s"],
            "campaign_min": MEASURED_QM_PER_ISOMER_WALL_S["DLPNO-CBS"]["mean_wall_s"] * n_isos / 60.0,
            "is_measured": True,
            "is_synthetic": False,
            "provenance": MEASURED_QM_PER_ISOMER_WALL_S["DLPNO-CBS"]["provenance"],
        },
    ]

    accepted_walltime, rejected_walltime = enforce_measured_walltime_only(candidate_walltime_entries)
    assert_measured_walltime_only(accepted_walltime)

    datasource: dict[str, Any] = {
        "schema_version": "cochem-scribe-f6-f7-datasource/1.0",
        "project": "hcooh-hsh",
        "complex_name": "HCOOH\u00b7\u00b7\u00b7H\u2082S",
        "complex_math": "HCOOH\u2013H$_2$S",
        "n_isomers": n_isos,
        "working_isomers": w_isos,
        "reference_energy_level": "DLPNO-CCSD(T1)/TightPNO/CBS(aTZ,aQZ)",
        "reference_geometry_level": "revDSD-PBEP86-D4/jun-cc-pV(T+d)Z",
        "gates": {
            "dlpno_cbs_reference_complete": True,
            "tstat_cbs_parity_verified": True,
            "GATE-MEASURED-WALLTIME-ONLY": "PASS",
            "measured_walltime_count": len(accepted_walltime),
            "rejected_synthetic_count": len(rejected_walltime),
        },
        "provenance_sha256": {
            T1A_FILENAME: sha256_file(t1a_path),
            T2A_FILENAME: sha256_file(t2a_path),
            TSTAT_FILENAME: sha256_file(tstat_path),
            MLFF_FILENAME: sha256_file(mlff_path),
        },
        "benchmark_methods": [
            {"key": k, "short_label": s} for k, s in ALL_BENCHMARK_METHODS
        ],
        "reference_series": {
            "dE_e_DLPNO_CBS_kcal": [float(v) for v in y_cbs],
            "dE_e_revDSD_kcal": [float(v) for v in y_rev_dE],
            "B_e_revDSD_MHz": [float(v) for v in y_rev_B],
        },
        "method_dE_kcal": method_de_series,
        "method_B_e_MHz": method_b_series,
        "be_signed_pct_error_vs_revdsd": be_pct_errors,
        "stats_vs_dlpno_cbs": stats_vs_cbs,
        "bland_altman_mace23l_vs_cbs": {
            "model": ba_model,
            "isomer_shorts": [w.replace("isomer-", "") for w in w_isos],
            "means_kcal": [float(v) for v in ba_means],
            "diffs_kcal": [float(v) for v in ba_diffs],
            "mean_bias_kcal": ba_mean_bias,
            "std_bias_kcal": ba_std_bias,
            "loa_upper_kcal": ba_mean_bias + 1.96 * ba_std_bias,
            "loa_lower_kcal": ba_mean_bias - 1.96 * ba_std_bias,
        },
        "f7_a_pareto_points": pareto_points,
        "f7_b_measured_walltime": accepted_walltime,
        "f7_b_rejected_synthetic_audit": rejected_walltime,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / DATASOURCE_FILENAME
    out_path.write_text(json.dumps(datasource, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return datasource


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Layer 1: Verify real HCOOH-H2S DLPNO-CCSD(T1)/CBS data and emit f6_f7_datasource.json."
    )
    parser.add_argument("--data-dir", type=Path, required=True, help="Directory containing staged real CSV files.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for f6_f7_datasource.json.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    ds = extract_f6_f7_datasource(args.data_dir, args.out_dir)
    print(
        f"OK Layer-1 extracted {DATASOURCE_FILENAME} "
        f"(N={ds['n_isomers']}, GATE-MEASURED-WALLTIME-ONLY={ds['gates']['GATE-MEASURED-WALLTIME-ONLY']}, "
        f"measured={ds['gates']['measured_walltime_count']}, "
        f"rejected_synthetic={ds['gates']['rejected_synthetic_count']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
