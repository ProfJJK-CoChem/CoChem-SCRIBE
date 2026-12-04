#!/usr/bin/env python3
"""Layer 1: Verify and extract canonical L1-L7 pure ab initio benchmark datasource.

Reads real `spcat_holdout_benchmark_l1_l7.json`, enforces CoChem-ORACLE v1.0
deterministic audit gates (`GATE-TIER-REGRESSION`, `GATE-HFS-CENTROID-MASKING`),
computes true non-dominated Pareto front metrics, and writes atomic
`l1_l7_datasource.json` and `l1_l7_verification_report.json`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .._common import (
    FileVerificationResult,
    GateResult,
    atomic_write_json,
    build_verification_report,
    sha256_file,
)

EXPECTED_SCHEMA = "cochem-ftmw-l1-l7-pure-abinitio-benchmark/v2"
LEVELS = ("L1", "L2", "L3", "L4", "L5", "L6", "L7")

# Relative wall-time / computational cost index per theory tier (dimensionless, L1 = 1.0)
TIER_RELATIVE_COST: dict[str, float] = {
    "L1": 1.0,
    "L2": 4.0,
    "L3": 6.0,
    "L4": 25.0,
    "L5": 30.0,
    "L6": 180.0,
    "L7": 200.0,
}

COMPLEX_DISPLAY_ORDER = (
    "fm_co2_iso1",
    "fm_co2_iso2",
    "hcooh_dme",
    "dcooh_dme",
    "hcooh_cbu",
    "hcooh_nh3",
)

COMPLEX_SHORT_NAMES = {
    "fm_co2_iso1": "Formamide–CO$_2$\nIso I (418)",
    "fm_co2_iso2": "Formamide–CO$_2$\nIso II (312)",
    "hcooh_dme": "HCOOH–DME\n(22)",
    "dcooh_dme": "DCOOH–DME\n(35)",
    "hcooh_cbu": "HCOOH–C$_4$H$_6$O\n(84)",
    "hcooh_nh3": "HCOOH–NH$_3$\n(PENDING)",
}

COMPLEX_PLAIN_NAMES = {
    "fm_co2_iso1": "Formamide-CO2 Iso I",
    "fm_co2_iso2": "Formamide-CO2 Iso II",
    "hcooh_dme": "HCOOH-O(CH3)2",
    "dcooh_dme": "DCOOH-O(CH3)2",
    "hcooh_cbu": "HCOOH-C4H6O",
    "hcooh_nh3": "HCOOH-NH3",
}


def discover_benchmark_json(data_dir: Path) -> Path:
    direct = data_dir / "spcat_holdout_benchmark_l1_l7.json"
    if direct.exists():
        return direct
    matches = sorted(data_dir.glob("*spcat_holdout_benchmark*l1_l7*.json"))
    if matches:
        return matches[0]
    raise FileNotFoundError(f"Could not locate spcat_holdout_benchmark_l1_l7.json in {data_dir}")


def evaluate_oracle_gates(raw: dict[str, Any]) -> dict[str, Any]:
    """Run CoChem-ORACLE v1.0 deterministic zero-LLM audit gates on L1-L7 data."""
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

        # GATE-TIER-REGRESSION: higher composite tier (L4/L5/L6/L7) degrades |dB/B| > 2x vs L2,
        # flips signed error past -0.5%, or degrades holdout RMSD > 2x vs L2
        for tier in ("L4", "L5", "L6", "L7"):
            lv = levels.get(tier, {})
            if lv.get("status") and "PENDING" in str(lv.get("status")).upper():
                continue
            ct = lv.get("constants", {})
            ov = lv.get("overall", {})
            db_val = ct.get("dB_pct")
            dc_val = ct.get("dC_pct")
            rmsd = ov.get("rmsd_MHz")
            if db_val is None and rmsd is None:
                continue

            reasons: list[str] = []
            if l2_db is not None and db_val is not None and abs(db_val) > 2.0 * max(abs(l2_db), 0.01):
                reasons.append(f"|dB%|={abs(db_val):.2f}% > 2x L2 ({abs(l2_db):.2f}%)")
            if db_val is not None and db_val < -0.5:
                reasons.append(f"signed dB%={db_val:.2f}% < -0.5%")
            if dc_val is not None and dc_val < -0.5:
                reasons.append(f"signed dC%={dc_val:.2f}% < -0.5%")
            if l2_rmsd is not None and rmsd is not None and rmsd > 2.0 * l2_rmsd:
                reasons.append(f"RMSD={rmsd:.1f} MHz > 2x L2 ({l2_rmsd:.1f} MHz)")

            if reasons:
                tier_regression_flags.append(
                    {
                        "gate_id": "GATE-TIER-REGRESSION",
                        "status": "AUDIT_FAIL",
                        "complex_id": cid,
                        "tier": tier,
                        "dB_pct": db_val,
                        "dC_pct": dc_val,
                        "rmsd_MHz": rmsd,
                        "l2_dB_pct": l2_db,
                        "l2_rmsd_MHz": l2_rmsd,
                        "root_cause": comp.get("provenance", {}).get("l4_vpt2_source", "mismatched VPT2 composite"),
                        "reasons": reasons,
                    }
                )

        # GATE-HFS-CENTROID-MASKING: HFS tiers (L3/L5/L7) with quadrupole constants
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
    """Compute true 2D non-dominated Pareto front (minimize cost, minimize rmsd_MHz).

    Audit-flagged (GATE-TIER-REGRESSION) or pending points are excluded from
    the Pareto-optimal set and explicitly tagged.
    """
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


def extract_l1_l7_datasource(
    data_dir: Path,
    out_dir: Path,
    campaign_slug: str = "l1_l7_pure_abinitio",
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Verify real spcat_holdout_benchmark_l1_l7.json and write canonical datasource + report."""
    out_dir.mkdir(parents=True, exist_ok=True)
    bench_path = discover_benchmark_json(data_dir)
    import json

    raw = json.loads(bench_path.read_text(encoding="utf-8"))
    digest = sha256_file(bench_path)

    gates: list[GateResult] = []
    schema_ok = raw.get("schema") == EXPECTED_SCHEMA
    gates.append(
        GateResult(
            gate_id="L1L7_SCHEMA_MATCH",
            passed=schema_ok,
            detail=f"Schema='{raw.get('schema')}' (expected '{EXPECTED_SCHEMA}')",
            target=str(bench_path),
        )
    )

    present_complexes = [cid for cid in COMPLEX_DISPLAY_ORDER if cid in raw.get("complexes", {})]
    complexes_ok = len(present_complexes) == len(COMPLEX_DISPLAY_ORDER)
    gates.append(
        GateResult(
            gate_id="L1L7_REQUIRED_COMPLEXES_PRESENT",
            passed=complexes_ok,
            detail=f"Found {len(present_complexes)}/{len(COMPLEX_DISPLAY_ORDER)} benchmark complexes",
            target=str(bench_path),
        )
    )

    # Verify Challenge 2 (hcooh_cbu) key physics numbers are finite and present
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
            target=str(bench_path),
        )
    )

    oracle = evaluate_oracle_gates(raw)
    flagged_set = set(oracle["flagged_complex_tiers"])
    # Confirm GATE-TIER-REGRESSION properly detects the known mismatched L4/L5 tiers
    regression_detector_ok = (
        "fm_co2_iso1:L4" in flagged_set
        and "fm_co2_iso1:L5" in flagged_set
        and "fm_co2_iso2:L4" in flagged_set
        and "fm_co2_iso2:L5" in flagged_set
    )
    gates.append(
        GateResult(
            gate_id="ORACLE_GATE_TIER_REGRESSION_ACTIVE",
            passed=regression_detector_ok,
            detail=f"Detected {len(oracle['tier_regression_flags'])} mismatched composite tier regressions: {oracle['flagged_complex_tiers']}",
            target=str(bench_path),
        )
    )

    file_res = FileVerificationResult(
        file_path=str(bench_path),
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
    atomic_write_json(out_dir / "l1_l7_verification_report.json", ver_report)
    if not ver_report["overall_passed"]:
        raise RuntimeError(f"L1-L7 verification failed: {ver_report['summary']}")

    # Build canonical complex summaries
    complex_records: list[dict[str, Any]] = []
    for cid in COMPLEX_DISPLAY_ORDER:
        c = raw["complexes"][cid]
        lv_summary: dict[str, Any] = {}
        for lv in LEVELS:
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
                    else ("PENDING" if (status_raw and "PENDING" in str(status_raw).upper()) else ("PENDING_LINES" if is_pending_rmsd and not is_pending_const else ("PENDING" if is_pending_rmsd else "DONE")))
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

    # Pareto Dataset A: Common completed L1-L5 subset (fm_co2_iso1 + fm_co2_iso2, 730 lines)
    common_ids = ("fm_co2_iso1", "fm_co2_iso2")
    pareto_common_raw: list[dict[str, Any]] = []
    for lv in LEVELS:
        vals = [
            raw["complexes"][cid]["levels"][lv]["overall"].get("rmsd_MHz")
            for cid in common_ids
        ]
        n_lines = sum(
            raw["complexes"][cid]["levels"][lv]["overall"].get("n_lines") or 0
            for cid in common_ids
        )
        all_present = all(v is not None for v in vals)
        flagged = any(f"{cid}:{lv}" in flagged_set for cid in common_ids)
        pareto_common_raw.append(
            {
                "tier": lv,
                "relative_cost": TIER_RELATIVE_COST[lv],
                "rmsd_MHz": round(sum(vals) / len(vals), 4) if all_present else None,
                "n_complexes": len(common_ids) if all_present else 0,
                "n_lines": n_lines,
                "audit_flagged": flagged,
            }
        )
    pareto_common = compute_non_dominated_pareto(pareto_common_raw)

    # Pareto Dataset B: Full 5-complex hold-out suite (871 lines; L1-L3 complete)
    full5_ids = ("fm_co2_iso1", "fm_co2_iso2", "hcooh_dme", "dcooh_dme", "hcooh_cbu")
    pareto_full5_raw: list[dict[str, Any]] = []
    for lv in LEVELS:
        vals = [
            raw["complexes"][cid]["levels"][lv]["overall"].get("rmsd_MHz")
            for cid in full5_ids
        ]
        n_lines = sum(
            raw["complexes"][cid]["levels"][lv]["overall"].get("n_lines") or 0
            for cid in full5_ids
        )
        all_present = all(v is not None for v in vals)
        flagged = any(f"{cid}:{lv}" in flagged_set for cid in full5_ids)
        pareto_full5_raw.append(
            {
                "tier": lv,
                "relative_cost": TIER_RELATIVE_COST[lv],
                "rmsd_MHz": round(sum(vals) / len(vals), 4) if all_present else None,
                "n_complexes": len(full5_ids) if all_present else 0,
                "n_lines": n_lines,
                "audit_flagged": flagged,
            }
        )
    pareto_full5 = compute_non_dominated_pareto(pareto_full5_raw)

    # Challenge 2 (HCOOH-C4H6O) band-resolved summary
    cbu_rec = next(r for r in complex_records if r["complex_id"] == "hcooh_cbu")
    cbu_bands: dict[str, dict[str, Any]] = {}
    for lv in LEVELS:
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
            # Exact RMS combination of the two 39-line intrastate sub-bands (78 lines total)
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
        "schema": "cochem-scribe-l1-l7-datasource/1.0",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_file": bench_path.name,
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
    atomic_write_json(out_dir / "l1_l7_datasource.json", datasource)
    return datasource, ver_report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify & extract canonical L1-L7 datasource")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--campaign-slug", type=str, default="l1_l7_pure_abinitio")
    args = parser.parse_args(argv)

    ds, rep = extract_l1_l7_datasource(args.data_dir, args.out_dir, args.campaign_slug)
    print(
        f"[verify_and_extract_l1_l7] {rep['overall_status']} "
        f"({rep['summary']['gates_passed']}/{rep['summary']['gates_total']} gates, "
        f"{len(ds['oracle_audit']['tier_regression_flags'])} ORACLE tier-regression flags) -> "
        f"{args.out_dir / 'l1_l7_datasource.json'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
