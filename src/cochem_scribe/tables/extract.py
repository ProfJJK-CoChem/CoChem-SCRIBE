"""Layer-1 verification & datasource extraction for vdW (`T1A`/`T2A`/`T3`) and `L1-L7` tables."""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
from pathlib import Path
from typing import Any

from cochem_scribe.ledger.cochem_scribe_verifier import (
    FileVerificationResult,
    GateResult,
    atomic_write_json,
    build_verification_report,
    discover_csv_path,
    sha256_file,
    verify_canonical_csv,
)

EXPECTED_L1L7_SCHEMA = "cochem-ftmw-l1-l7-pure-abinitio-benchmark/v2"
L1L7_DATASOURCE_SCHEMA = "cochem-scribe-l1-l7-datasource/1.0"
L1L7_LEVELS: tuple[str, ...] = ("L1", "L2", "L3", "L4", "L5", "L6", "L7")
TIER_RELATIVE_COST: dict[str, float] = {
    "L1": 1.0,
    "L2": 4.0,
    "L3": 6.0,
    "L4": 25.0,
    "L5": 30.0,
    "L6": 180.0,
    "L7": 200.0,
}
COMPLEX_DISPLAY_ORDER: tuple[str, ...] = (
    "fm_co2_iso1",
    "fm_co2_iso2",
    "hcooh_dme",
    "dcooh_dme",
    "hcooh_cbu",
    "hcooh_nh3",
)
COMPLEX_SHORT_NAMES: dict[str, str] = {
    "fm_co2_iso1": "Formamide\u2013CO$_2$\nIso I (418)",
    "fm_co2_iso2": "Formamide\u2013CO$_2$\nIso II (312)",
    "hcooh_dme": "HCOOH\u2013DME\n(22)",
    "dcooh_dme": "DCOOH\u2013DME\n(35)",
    "hcooh_cbu": "HCOOH\u2013C$_4$H$_6$O\n(84)",
    "hcooh_nh3": "HCOOH\u2013NH$_3$\n(PENDING)",
}
COMPLEX_PLAIN_NAMES: dict[str, str] = {
    "fm_co2_iso1": "Formamide-CO2 Iso I",
    "fm_co2_iso2": "Formamide-CO2 Iso II",
    "hcooh_dme": "HCOOH-O(CH3)2",
    "dcooh_dme": "DCOOH-O(CH3)2",
    "hcooh_cbu": "HCOOH-C4H6O",
    "hcooh_nh3": "HCOOH-NH3",
}


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _float_or_none(val: str | None) -> float | None:
    if val is None:
        return None
    s = val.strip()
    if s == "" or s.upper() in {"PENDING", "NAN", "NONE"}:
        return None
    return float(s)


def extract_tables_datasource(
    data_dir: str | Path,
    out_dir: str | Path,
    campaign_slug: str,
) -> dict[str, Any]:
    """Verify canonical T1A/T2A/T3 CSVs and emit `tables_datasource.json` + `verification_report.json`."""
    data_root = Path(data_dir)
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    csv_paths = {tid: discover_csv_path(data_root, campaign_slug, tid) for tid in ("T1A", "T2A", "T3")}
    verifications = [verify_canonical_csv(csv_paths[tid], tid) for tid in ("T1A", "T2A", "T3")]

    report = build_verification_report(campaign_slug, verifications)
    atomic_write_json(out_root / "verification_report.json", report)
    if not report["overall_passed"]:
        raise RuntimeError(f"Canonical CSV verification failed: {report['summary']}")

    t1a_rows = _read_csv_rows(csv_paths["T1A"])
    t2a_rows = _read_csv_rows(csv_paths["T2A"])
    t3_rows = _read_csv_rows(csv_paths["T3"])

    # Normalize typed payloads (strictly stripping raw ORACLE provenance columns from display records)
    t1a_records = [
        {
            "isomer_label": r["isomer_label"].strip(),
            "motif_family": r["motif_family"].strip(),
            "hcooh_form": r["hcooh_form"].strip(),
            "dE_e_MMFF94s_kcal": float(r["dE_e_MMFF94s_kcal"]),
            "dE_e_GFNFF_kcal": float(r["dE_e_GFNFF_kcal"]),
            "dE_e_GFN2_kcal": float(r["dE_e_GFN2_kcal"]),
            "dE_e_ANI2x_kcal": float(r["dE_e_ANI2x_kcal"]),
            "dE_e_AIMNet2_kcal": float(r["dE_e_AIMNet2_kcal"]),
            "dE_e_MACE23L_kcal": float(r["dE_e_MACE23L_kcal"]),
            "dE_e_MACE24M_kcal": float(r["dE_e_MACE24M_kcal"]),
            "dE_e_r2SCAN3c_kcal": float(r["dE_e_r2SCAN3c_kcal"]),
            "dE_e_wB97XV_kcal": float(r["dE_e_wB97XV_kcal"]),
            "dE_e_revDSD_kcal": float(r["dE_e_revDSD_kcal"]),
            "dE_0_revDSD_kcal": float(r["dE_0_revDSD_kcal"]),
            "dE_e_DLPNO_kcal": float(r["dE_e_DLPNO_kcal"]),
            "dE_0_DLPNO_kcal": float(r["dE_0_DLPNO_kcal"]),
            "uncertainty_label": r["uncertainty_label"].strip(),
        }
        for r in t1a_rows
    ]

    t2a_records = [
        {
            "isomer_label": r["isomer_label"].strip(),
            "motif_family": r["motif_family"].strip(),
            "A_e_revDSD_MHz": float(r["A_e_revDSD_MHz"]),
            "B_e_revDSD_MHz": float(r["B_e_revDSD_MHz"]),
            "C_e_revDSD_MHz": float(r["C_e_revDSD_MHz"]),
            "A_0_revDSD_MHz": float(r["A_0_revDSD_MHz"]),
            "B_0_revDSD_MHz": float(r["B_0_revDSD_MHz"]),
            "C_0_revDSD_MHz": float(r["C_0_revDSD_MHz"]),
            "Ray_kappa": float(r["Ray_kappa"]),
            "Inertial_Defect_Delta0_uA2": float(r["Inertial_Defect_Delta0_uA2"]),
            "Planar_Moment_Pcc_uA2": float(r["Planar_Moment_Pcc_uA2"]),
            "Percent_Error_Be_GFN2": float(r["Percent_Error_Be_GFN2"]),
            "Percent_Error_Be_MACE24M": float(r["Percent_Error_Be_MACE24M"]),
            "Percent_Error_Be_r2SCAN3c": float(r["Percent_Error_Be_r2SCAN3c"]),
            "Percent_Error_Be_wB97XV": float(r["Percent_Error_Be_wB97XV"]),
            "uncertainty_label": r["uncertainty_label"].strip(),
        }
        for r in t2a_rows
    ]

    t3_records = [
        {
            "isomer_label": r["isomer_label"].strip(),
            "primary_nbo": r["primary_nbo"].strip(),
            "E2_primary_kcal": float(r["E2_primary_kcal"]),
            "secondary_nbo": r["secondary_nbo"].strip(),
            "E2_secondary_kcal": float(r["E2_secondary_kcal"]),
            "Delta_q_NPA_me": float(r["Delta_q_NPA_me"]),
            "QTAIM_rho_BCP_au": float(r["QTAIM_rho_BCP_au"]),
            "QTAIM_laplacian_BCP_au": float(r["QTAIM_laplacian_BCP_au"]),
            "QTAIM_H_BCP_au": float(r["QTAIM_H_BCP_au"]),
            "QTAIM_ellipticity": float(r["QTAIM_ellipticity"]),
            "LED_E_elstat_kcal": _float_or_none(r.get("LED_E_elstat_kcal")),
            "LED_E_exch_kcal": _float_or_none(r.get("LED_E_exch_kcal")),
            "LED_E_disp_total_kcal": _float_or_none(r.get("LED_E_disp_total_kcal")),
            "LED_E_CT_total_kcal": _float_or_none(r.get("LED_E_CT_total_kcal")),
            "LED_dE_triples_kcal": _float_or_none(r.get("LED_dE_triples_kcal")),
            "LED_Sum_Rule_Residual_Eh": _float_or_none(r.get("LED_Sum_Rule_Residual_Eh")),
            "mandatory_caveat": r["mandatory_caveat"].strip(),
        }
        for r in t3_rows
    ]

    datasource = {
        "schema_version": "cochem-scribe-tables-datasource/1.0",
        "campaign_slug": campaign_slug,
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "provenance_sha256": {
            tid: {
                "filename": csv_paths[tid].name,
                "sha256": sha256_file(csv_paths[tid]),
                "row_count": len(rows),
            }
            for tid, rows in (("T1A", t1a_records), ("T2A", t2a_records), ("T3", t3_records))
        },
        "tables": {
            "T1A": t1a_records,
            "T2A": t2a_records,
            "T3": t3_records,
        },
    }
    atomic_write_json(out_root / "tables_datasource.json", datasource)
    return datasource


def evaluate_l1_l7_oracle_gates(raw: dict[str, Any]) -> dict[str, Any]:
    """Run deterministic CoChem-ORACLE v1.0 audit gates (`GATE-TIER-REGRESSION`, `GATE-HFS-CENTROID-MASKING`)."""
    tier_regression_flags: list[dict[str, Any]] = []
    hfs_masking_flags: list[dict[str, Any]] = []

    for cid in COMPLEX_DISPLAY_ORDER:
        comp = raw["complexes"].get(cid, {})
        levels = comp.get("levels", {})
        l2 = levels.get("L2", {})
        l2_ct = l2.get("constants", {})
        l2_ov = l2.get("overall", {})
        l2_db = l2_ct.get("dB_pct")
        l2_rmsd = l2_ov.get("rmsd_MHz")

        for tier in ("L4", "L5", "L6", "L7"):
            lv = levels.get(tier, {})
            if lv.get("status") and "PENDING" in str(lv.get("status")).upper():
                continue
            ct = lv.get("constants", {})
            ov = lv.get("overall", {})
            db = ct.get("dB_pct")
            dc = ct.get("dC_pct")
            rmsd = ov.get("rmsd_MHz")
            if db is None and rmsd is None:
                continue

            reasons: list[str] = []
            if l2_db is not None and db is not None and abs(db) > 2.0 * max(abs(l2_db), 0.01):
                reasons.append(f"|dB%|={abs(db):.2f}% > 2x L2 ({abs(l2_db):.2f}%)")
            if db is not None and db < -0.5:
                reasons.append(f"signed dB%={db:.2f}% < -0.5%")
            if dc is not None and dc < -0.5:
                reasons.append(f"signed dC%={dc:.2f}% < -0.5%")
            if l2_rmsd is not None and rmsd is not None and rmsd > 2.0 * l2_rmsd:
                reasons.append(f"RMSD={rmsd:.1f} MHz > 2x L2 ({l2_rmsd:.1f} MHz)")

            if reasons:
                tier_regression_flags.append(
                    {
                        "gate_id": "GATE-TIER-REGRESSION",
                        "status": "AUDIT_FAIL",
                        "complex_id": cid,
                        "tier": tier,
                        "dB_pct": db,
                        "dC_pct": dc,
                        "rmsd_MHz": rmsd,
                        "l2_dB_pct": l2_db,
                        "l2_rmsd_MHz": l2_rmsd,
                        "root_cause": comp.get("provenance", {}).get("l4_vpt2_source", "mismatched VPT2 composite"),
                        "reasons": reasons,
                    }
                )

        if comp.get("spin_2i", 0) > 0:
            for tier in ("L3", "L5", "L7"):
                lv = levels.get(tier, {})
                if lv.get("status") and "PENDING" in str(lv.get("status")).upper():
                    continue
                ct = lv.get("constants", {})
                ov = lv.get("overall", {})
                if ct.get("chi_aa_pred_MHz") is not None and ov.get("rmsd_MHz") is not None:
                    hfs_masking_flags.append(
                        {
                            "gate_id": "GATE-HFS-CENTROID-MASKING",
                            "status": "ADVISORY_REQUIRED",
                            "complex_id": cid,
                            "tier": tier,
                            "total_rmsd_MHz": ov.get("rmsd_MHz"),
                            "d_chi_aa_MHz": ct.get("d_chi_aa_MHz"),
                            "d_chi_bb_minus_cc_MHz": ct.get("d_chi_bb_minus_cc_MHz"),
                            "note": "Report centroid-subtracted HFS splitting RMSD (kHz) alongside total transition RMSD.",
                        }
                    )

    return {
        "tier_regression_flags": tier_regression_flags,
        "hfs_masking_flags": hfs_masking_flags,
        "flagged_complex_tiers": sorted({f"{f['complex_id']}:{f['tier']}" for f in tier_regression_flags}),
    }


def compute_non_dominated_pareto(points: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compute true 2D non-dominated Pareto front (minimize cost, minimize rmsd_MHz)."""
    eligible = [
        p for p in points
        if p.get("rmsd_MHz") is not None and not p.get("audit_flagged", False)
    ]
    pareto_tiers: set[str] = set()
    for p in eligible:
        dominated = False
        for q in eligible:
            if q["tier"] == p["tier"]:
                continue
            if (q["relative_cost"] <= p["relative_cost"] and q["rmsd_MHz"] <= p["rmsd_MHz"]) and (
                q["relative_cost"] < p["relative_cost"] or q["rmsd_MHz"] < p["rmsd_MHz"]
            ):
                dominated = True
                break
        if not dominated:
            pareto_tiers.add(p["tier"])

    out: list[dict[str, Any]] = []
    for p in points:
        rec = dict(p)
        if p.get("rmsd_MHz") is None:
            rec["pareto_status"] = "PENDING"
        elif p.get("audit_flagged", False):
            rec["pareto_status"] = "FLAGGED_DOMINATED"
        elif p["tier"] in pareto_tiers:
            rec["pareto_status"] = "PARETO_OPTIMAL"
        else:
            rec["pareto_status"] = "DOMINATED"
        out.append(rec)
    return out


def discover_l1_l7_input(data_dir: Path) -> tuple[Path, str]:
    """Discover either a pre-extracted `l1_l7_datasource.json` or raw `spcat_holdout_benchmark_l1_l7.json`."""
    direct_bench = data_dir / "spcat_holdout_benchmark_l1_l7.json"
    if direct_bench.is_file():
        return direct_bench, "raw_benchmark"
    matches_bench = sorted(data_dir.glob("*spcat_holdout_benchmark*l1_l7*.json"))
    if matches_bench:
        return matches_bench[0], "raw_benchmark"
    direct_ds = data_dir / "l1_l7_datasource.json"
    if direct_ds.is_file():
        return direct_ds, "extracted_datasource"
    raise FileNotFoundError(
        f"Could not locate spcat_holdout_benchmark_l1_l7.json or l1_l7_datasource.json in {data_dir}"
    )


def extract_l1_l7_datasource(
    data_dir: str | Path,
    out_dir: str | Path,
    campaign_slug: str = "l1_l7_pure_abinitio",
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Verify & load/extract canonical `l1_l7_datasource.json` + `l1_l7_verification_report.json`."""
    data_root = Path(data_dir)
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    input_path, kind = discover_l1_l7_input(data_root)
    raw = json.loads(input_path.read_text(encoding="utf-8"))
    digest = sha256_file(input_path)

    if kind == "extracted_datasource":
        schema_ok = raw.get("schema") == L1L7_DATASOURCE_SCHEMA
        complexes = raw.get("complexes", [])
        gates = [
            GateResult(
                gate_id="L1L7_DATASOURCE_SCHEMA",
                passed=schema_ok,
                detail=f"Schema='{raw.get('schema')}' (expected '{L1L7_DATASOURCE_SCHEMA}')",
                target=str(input_path),
            ),
            GateResult(
                gate_id="L1L7_COMPLEX_COUNT",
                passed=len(complexes) >= 1,
                detail=f"Loaded {len(complexes)} benchmark complexes from pre-verified datasource",
                target=str(input_path),
            ),
        ]
        file_res = FileVerificationResult(
            file_path=str(input_path),
            file_type="l1_l7_datasource_json",
            sha256=digest,
            passed=all(g.passed for g in gates),
            gates=gates,
            metadata={"schema": raw.get("schema"), "n_complexes": len(complexes)},
        )
        ver_report = build_verification_report(campaign_slug, [file_res])
        ver_report["oracle_audit"] = raw.get("oracle_audit", {})
        atomic_write_json(out_root / "l1_l7_verification_report.json", ver_report)
        if not ver_report["overall_passed"]:
            raise RuntimeError(f"L1-L7 datasource verification failed: {ver_report['summary']}")
        out_ds = out_root / "l1_l7_datasource.json"
        if input_path.resolve() != out_ds.resolve():
            atomic_write_json(out_ds, raw)
        return raw, ver_report

    # Raw benchmark extraction path
    gates = [
        GateResult(
            gate_id="L1L7_SCHEMA_MATCH",
            passed=raw.get("schema") == EXPECTED_L1L7_SCHEMA,
            detail=f"Schema='{raw.get('schema')}' (expected '{EXPECTED_L1L7_SCHEMA}')",
            target=str(input_path),
        ),
    ]
    present_complexes = [cid for cid in COMPLEX_DISPLAY_ORDER if cid in raw.get("complexes", {})]
    gates.append(
        GateResult(
            gate_id="L1L7_REQUIRED_COMPLEXES_PRESENT",
            passed=len(present_complexes) == len(COMPLEX_DISPLAY_ORDER),
            detail=f"Found {len(present_complexes)}/{len(COMPLEX_DISPLAY_ORDER)} benchmark complexes",
            target=str(input_path),
        )
    )

    cbu = raw["complexes"]["hcooh_cbu"]
    cbu_l1 = cbu["levels"]["L1"]["overall"]["rmsd_MHz"]
    cbu_l2 = cbu["levels"]["L2"]["overall"]["rmsd_MHz"]
    cbu_l3 = cbu["levels"]["L3"]["overall"]["rmsd_MHz"]
    cbu_ok = (
        all(isinstance(x, int | float) and math.isfinite(x) for x in (cbu_l1, cbu_l2, cbu_l3))
        and cbu_l2 > cbu_l1
        and cbu_l3 < cbu_l1
        and cbu.get("n_exp_lines") == 84
    )
    gates.append(
        GateResult(
            gate_id="L1L7_CHALLENGE2_PHYSICS_INTEGRITY",
            passed=cbu_ok,
            detail=f"HCOOH-C4H6O (n={cbu.get('n_exp_lines')}): L1={cbu_l1:.1f}, L2={cbu_l2:.1f}, L3={cbu_l3:.1f} MHz",
            target=str(input_path),
        )
    )

    oracle = evaluate_l1_l7_oracle_gates(raw)
    flagged_set = set(oracle["flagged_complex_tiers"])
    regression_detector_ok = all(
        k in flagged_set for k in ("fm_co2_iso1:L4", "fm_co2_iso1:L5", "fm_co2_iso2:L4", "fm_co2_iso2:L5")
    )
    gates.append(
        GateResult(
            gate_id="ORACLE_GATE_TIER_REGRESSION_ACTIVE",
            passed=regression_detector_ok,
            detail=f"Detected {len(oracle['tier_regression_flags'])} mismatched composite tier regressions",
            target=str(input_path),
        )
    )

    file_res = FileVerificationResult(
        file_path=str(input_path),
        file_type="spcat_holdout_benchmark_l1_l7_json",
        sha256=digest,
        passed=all(g.passed for g in gates),
        gates=gates,
        metadata={
            "schema": raw.get("schema"),
            "n_complexes": len(present_complexes),
            "total_exp_lines": sum(raw["complexes"][c].get("n_exp_lines", 0) for c in present_complexes),
        },
    )
    ver_report = build_verification_report(campaign_slug, [file_res])
    ver_report["oracle_audit"] = oracle
    atomic_write_json(out_root / "l1_l7_verification_report.json", ver_report)
    if not ver_report["overall_passed"]:
        raise RuntimeError(f"L1-L7 verification failed: {ver_report['summary']}")

    complex_records: list[dict[str, Any]] = []
    for cid in COMPLEX_DISPLAY_ORDER:
        c = raw["complexes"][cid]
        lv_summary: dict[str, Any] = {}
        for lv in L1L7_LEVELS:
            lv_data = c["levels"].get(lv, {})
            ov = lv_data.get("overall", {})
            ct = lv_data.get("constants", {})
            status_raw = lv_data.get("status") or ov.get("status")
            is_pending_rmsd = ov.get("rmsd_MHz") is None
            is_pending_const = ct.get("dB_pct") is None
            is_flagged = f"{cid}:{lv}" in flagged_set
            lv_summary[lv] = {
                "status": (
                    "FLAGGED"
                    if is_flagged
                    else (
                        "PENDING"
                        if (status_raw and "PENDING" in str(status_raw).upper())
                        else ("PENDING_LINES" if is_pending_rmsd and not is_pending_const else ("PENDING" if is_pending_rmsd else "DONE"))
                    )
                ),
                "audit_flagged": is_flagged,
                "n_lines": ov.get("n_lines", 0) or 0,
                "rmsd_MHz": ov.get("rmsd_MHz"),
                "mae_MHz": ov.get("mae_MHz"),
                "mean_signed_MHz": ov.get("mean_signed_MHz"),
                "mean_rel_pct": ov.get("mean_rel_pct"),
                "A_pred_MHz": ct.get("A_pred_MHz"),
                "B_pred_MHz": ct.get("B_pred_MHz"),
                "C_pred_MHz": ct.get("C_pred_MHz"),
                "dA_pct": ct.get("dA_pct"),
                "dB_pct": ct.get("dB_pct"),
                "dC_pct": ct.get("dC_pct"),
                "chi_aa_pred_MHz": ct.get("chi_aa_pred_MHz"),
                "chi_bb_minus_cc_pred_MHz": ct.get("chi_bb_minus_cc_pred_MHz"),
                "dE01_pred_MHz": ct.get("dE01_pred_MHz"),
                "F_bc_pred_MHz": ct.get("F_bc_pred_MHz"),
                "F_ac_pred_MHz": ct.get("F_ac_pred_MHz"),
                "by_sub_type": lv_data.get("by_sub_type", {}),
                "by_branch": lv_data.get("by_branch", {}),
            }

        complex_records.append(
            {
                "complex_id": cid,
                "title": c.get("title"),
                "plain_name": COMPLEX_PLAIN_NAMES[cid],
                "short_name": COMPLEX_SHORT_NAMES[cid],
                "challenge_type": c.get("challenge_type"),
                "n_exp_lines": c.get("n_exp_lines", 0),
                "experimental_reference": c.get("experimental_reference", {}),
                "levels": lv_summary,
            }
        )

    def _build_pareto(subset_ids: tuple[str, ...]) -> list[dict[str, Any]]:
        pts: list[dict[str, Any]] = []
        for lv in L1L7_LEVELS:
            vals = [raw["complexes"][cid]["levels"][lv]["overall"].get("rmsd_MHz") for cid in subset_ids]
            n_lines = sum(raw["complexes"][cid]["levels"][lv]["overall"].get("n_lines") or 0 for cid in subset_ids)
            all_present = all(v is not None for v in vals)
            flagged = any(f"{cid}:{lv}" in flagged_set for cid in subset_ids)
            pts.append(
                {
                    "tier": lv,
                    "relative_cost": TIER_RELATIVE_COST[lv],
                    "rmsd_MHz": round(sum(vals) / len(vals), 4) if all_present else None,
                    "n_complexes": len(subset_ids) if all_present else 0,
                    "n_lines": n_lines,
                    "audit_flagged": flagged,
                }
            )
        return compute_non_dominated_pareto(pts)

    pareto_common = _build_pareto(("fm_co2_iso1", "fm_co2_iso2"))
    pareto_full5 = _build_pareto(("fm_co2_iso1", "fm_co2_iso2", "hcooh_dme", "dcooh_dme", "hcooh_cbu"))

    cbu_rec = next(r for r in complex_records if r["complex_id"] == "hcooh_cbu")
    cbu_bands: dict[str, dict[str, Any]] = {}
    for lv in L1L7_LEVELS:
        lv_r = cbu_rec["levels"][lv]
        subs = lv_r.get("by_sub_type", {})
        if lv_r["rmsd_MHz"] is None:
            cbu_bands[lv] = {
                "status": "PENDING",
                "all_rmsd_MHz": None,
                "intrastate_rmsd_MHz": None,
                "intrastate_plus_rmsd_MHz": None,
                "intrastate_minus_rmsd_MHz": None,
                "interstate_rmsd_MHz": None,
            }
        else:
            sp = subs.get("intrastate (0+->0+)", {})
            sm = subs.get("intrastate (0-->0-)", {})
            si = subs.get("interstate (0+<->0-)", {})
            n_p, r_p = sp.get("n_lines", 39), sp.get("rmsd_MHz", 0.0)
            n_m, r_m = sm.get("n_lines", 39), sm.get("rmsd_MHz", 0.0)
            intra_rmsd = math.sqrt((n_p * r_p**2 + n_m * r_m**2) / max(n_p + n_m, 1))
            cbu_bands[lv] = {
                "status": "DONE",
                "all_rmsd_MHz": lv_r["rmsd_MHz"],
                "intrastate_rmsd_MHz": round(intra_rmsd, 4),
                "intrastate_plus_rmsd_MHz": r_p,
                "intrastate_minus_rmsd_MHz": r_m,
                "interstate_rmsd_MHz": si.get("rmsd_MHz"),
            }

    datasource = {
        "schema": L1L7_DATASOURCE_SCHEMA,
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_file": input_path.name,
        "source_sha256": digest,
        "source_schema": raw.get("schema"),
        "methodology": raw.get("methodology"),
        "level_labels": raw.get("level_labels", {}),
        "complexes": complex_records,
        "reserved_slots": [
            {"slot_id": "reserved_1", "label": "Reserved 1\n(Blind Target)", "plain_name": "Reserved Target 1 (Blind Campaign)", "status": "PENDING"},
            {"slot_id": "reserved_2", "label": "Reserved 2\n(Blind Target)", "plain_name": "Reserved Target 2 (Blind Campaign)", "status": "PENDING"},
        ],
        "oracle_audit": oracle,
        "pareto_common_fm_co2": pareto_common,
        "pareto_full5": pareto_full5,
        "challenge2_hcooh_cbu_bands": cbu_bands,
    }
    atomic_write_json(out_root / "l1_l7_datasource.json", datasource)
    return datasource, ver_report


__all__ = [
    "COMPLEX_DISPLAY_ORDER",
    "COMPLEX_PLAIN_NAMES",
    "COMPLEX_SHORT_NAMES",
    "EXPECTED_L1L7_SCHEMA",
    "L1L7_DATASOURCE_SCHEMA",
    "L1L7_LEVELS",
    "TIER_RELATIVE_COST",
    "compute_non_dominated_pareto",
    "discover_l1_l7_input",
    "evaluate_l1_l7_oracle_gates",
    "extract_l1_l7_datasource",
    "extract_tables_datasource",
]
