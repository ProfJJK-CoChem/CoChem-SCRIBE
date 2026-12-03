#!/usr/bin/env python3
"""
Layer 1: Verify and extract Angle-vs-Angle (theta_COM, phi_COM) PES datasource
for Figure F3C (hcooh-hsh) directly from authentic calculation outputs.

ZERO mocks, ZERO random numbers, ZERO synthetic surface generation.
If a dense Tier 1-4 2D (theta_COM, phi_COM) scan grid file is supplied via
--dense-angle-grid, it is validated and embedded so Layer 2 panels automatically
render full 2D contours and 3D surfaces. Otherwise, dense_angle_grid.status is
recorded honestly as PENDING.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_dense_angle_grid(grid_path: Path | None) -> dict[str, Any]:
    """Load and validate an optional real Tier 1-4 dense 2D (theta_COM, phi_COM) scan grid."""
    if grid_path is None:
        return {
            "status": "PENDING",
            "message": "Awaiting Tier 1-4 dense (theta_COM, phi_COM) scan grid (PENDING)",
            "source_file": None,
            "method_basis": None,
            "theta_deg": [],
            "phi_deg": [],
            "dE_kcal_matrix": [],
            "R_opt_A_matrix": [],
            "n_converged": 0,
            "n_total_cells": 0,
        }

    if not grid_path.is_file():
        raise FileNotFoundError(f"Dense angle grid file not found: {grid_path}")

    if grid_path.suffix.lower() == ".json":
        raw = json.loads(grid_path.read_text(encoding="utf-8"))
        theta_deg = [float(x) for x in raw["theta_deg"]]
        phi_deg = [float(x) for x in raw["phi_deg"]]
        de_mat = [
            [None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v) for v in row]
            for row in raw["dE_kcal_matrix"]
        ]
        r_mat = raw.get("R_opt_A_matrix", [])
        method_basis = str(raw.get("method_basis", "Tier 1-4 dense angle scan"))
    elif grid_path.suffix.lower() == ".csv":
        # Long-form CSV with columns: theta_COM_deg, phi_COM_deg, dE_kcal[, R_COM_A]
        pts: list[tuple[float, float, float | None, float | None]] = []
        with grid_path.open("r", encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                th = float(row["theta_COM_deg"])
                ph = float(row["phi_COM_deg"])
                de_s = row.get("dE_kcal", "").strip()
                r_s = row.get("R_COM_A", "").strip()
                de_v = None if de_s in ("", "nan", "NaN", "None") else float(de_s)
                r_v = None if r_s in ("", "nan", "NaN", "None") else float(r_s)
                pts.append((th, ph, de_v, r_v))
        theta_deg = sorted({p[0] for p in pts})
        phi_deg = sorted({p[1] for p in pts})
        t_idx = {v: i for i, v in enumerate(theta_deg)}
        p_idx = {v: i for i, v in enumerate(phi_deg)}
        de_mat = [[None for _ in theta_deg] for _ in phi_deg]
        r_mat = [[None for _ in theta_deg] for _ in phi_deg]
        for th, ph, de_v, r_v in pts:
            de_mat[p_idx[ph]][t_idx[th]] = de_v
            r_mat[p_idx[ph]][t_idx[th]] = r_v
        method_basis = "Tier 1-4 dense angle scan (CSV)"
    else:
        raise ValueError(f"Unsupported dense angle grid format: {grid_path.suffix}")

    if len(phi_deg) < 2 or len(theta_deg) < 2:
        raise ValueError("Dense angle grid must have at least 2 phi and 2 theta grid points")
    if len(de_mat) != len(phi_deg) or any(len(row) != len(theta_deg) for row in de_mat):
        raise ValueError("dE_kcal_matrix shape must match (len(phi_deg), len(theta_deg))")
    if any(t < 0.0 or t > 360.0 for t in theta_deg):
        raise ValueError("theta_deg values must lie in [0, 360]")
    if any(p < -90.0 or p > 90.0 for p in phi_deg):
        raise ValueError("phi_deg values must lie in [-90, 90]")

    n_conv = sum(1 for row in de_mat for v in row if v is not None)
    return {
        "status": "REAL",
        "message": f"Verified real dense 2D (theta_COM, phi_COM) grid ({len(phi_deg)}x{len(theta_deg)})",
        "source_file": grid_path.name,
        "source_sha256": sha256_file(grid_path),
        "method_basis": method_basis,
        "theta_deg": theta_deg,
        "phi_deg": phi_deg,
        "dE_kcal_matrix": de_mat,
        "R_opt_A_matrix": r_mat,
        "n_converged": n_conv,
        "n_total_cells": len(phi_deg) * len(theta_deg),
    }


def verify_and_extract_f3c_angles(
    f3_suite_path: Path,
    out_json_path: Path,
    dense_angle_grid_path: Path | None = None,
) -> dict[str, Any]:
    """Run mandatory direct-output integrity checks and write f3c_angles_datasource.json."""
    if not f3_suite_path.is_file():
        raise FileNotFoundError(f"Authentic F3 suite datasource not found: {f3_suite_path}")

    suite = json.loads(f3_suite_path.read_text(encoding="utf-8"))

    # Mandatory direct-output integrity checks
    if suite.get("zero_mock_verified") is not True:
        raise ValueError("Input datasource failed zero_mock_verified integrity check")
    if suite.get("project") != "hcooh-hsh":
        raise ValueError(f"Unexpected project identifier: {suite.get('project')}")

    minima_in = suite.get("minima", [])
    if len(minima_in) != 8:
        raise ValueError(f"Expected 8 authentic hcooh-hsh minima, got {len(minima_in)}")

    minima_out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for m in minima_in:
        iso_id = str(m["isomer"])
        if iso_id in seen_ids:
            raise ValueError(f"Duplicate isomer record: {iso_id}")
        seen_ids.add(iso_id)

        th_com = float(m["theta_COM_ab_deg"])
        ph_com = float(m["phi_COM_deg"])
        r_com_xyz = float(m["R_COM_xyz_A"])
        r_com_t2b = float(m["R_COM_T2B_A"])
        de_wb = float(m["dE_wB97XV_kcal"])
        de_rev = float(m["dE_revDSD_kcal"])
        de_cbs = float(m["dE_DLPNO_CBS_kcal"])
        de0_cbs = float(m["dE0_DLPNO_CBS_kcal"])

        if not (0.0 <= th_com <= 360.0):
            raise ValueError(f"{iso_id}: theta_COM_ab_deg={th_com} out of [0, 360]")
        if not (-90.0 <= ph_com <= 90.0):
            raise ValueError(f"{iso_id}: phi_COM_deg={ph_com} out of [-90, 90]")
        if r_com_xyz <= 0.0 or r_com_t2b <= 0.0:
            raise ValueError(f"{iso_id}: non-positive R_COM")
        if any(not math.isfinite(x) for x in (de_wb, de_rev, de_cbs, de0_cbs)):
            raise ValueError(f"{iso_id}: non-finite relative energy")

        minima_out.append({
            "isomer": iso_id,
            "short_id": str(m["short_id"]),
            "display_label": str(m["display_label"]),
            "conformer_tag": str(m["conformer_tag"]),
            "hcooh_form": str(m["hcooh_form"]),
            "motif_family": str(m["motif_family"]),
            "motif_desc": str(m["motif_desc"]),
            "theta_COM_deg": round(th_com, 2),
            "phi_COM_deg": round(ph_com, 2),
            "R_COM_star_A": round(r_com_xyz, 4),
            "R_COM_T2B_A": round(r_com_t2b, 3),
            "theta_grid_deg": round(float(m["theta_grid_deg"]), 2),
            "R_grid_A": round(float(m["R_grid_A"]), 4),
            "in_plane": bool(m["in_plane"]),
            "is_stacked": bool(m["is_stacked"]),
            "is_perpendicular_h2s": bool(m["is_perpendicular_h2s"]),
            "dE_wB97XV_kcal": round(de_wb, 4),
            "dE_revDSD_kcal": round(de_rev, 4),
            "dE_DLPNO_CBS_kcal": round(de_cbs, 4),
            "dE0_DLPNO_CBS_kcal": round(de0_cbs, 4),
        })

    iso00 = [m for m in minima_out if m["isomer"] == "isomer-00"]
    if not iso00 or abs(iso00[0]["dE_DLPNO_CBS_kcal"]) > 1e-6:
        raise ValueError("Global minimum isomer-00 must have dE_DLPNO_CBS_kcal == 0.0")

    # Verify converged transition states
    ts_section = suite.get("transition_states", {})
    converged_ts_out: list[dict[str, Any]] = []
    for ts in ts_section.get("converged", []):
        ts_r = float(ts["ts_R_A"])
        ts_th = float(ts["ts_theta_deg"])
        ts_z = float(ts.get("ts_z_A", 0.0))
        barrier = float(ts["barrier_kcal"])
        imag_f = float(ts["imag_freq_cm1"])
        if ts_r <= 0.0 or not (0.0 <= ts_th <= 360.0):
            raise ValueError(f"Invalid TS coordinates for {ts.get('path_id')}")
        if imag_f >= 0.0:
            raise ValueError(f"Converged TS {ts.get('path_id')} must have negative imaginary frequency")
        if barrier < 0.0:
            raise ValueError(f"Converged TS {ts.get('path_id')} has negative barrier")
        ts_phi = math.degrees(math.asin(max(-1.0, min(1.0, ts_z / ts_r))))
        converged_ts_out.append({
            "path_id": str(ts["path_id"]),
            "reactant": str(ts["reactant"]),
            "product": str(ts["product"]),
            "status": str(ts["status"]),
            "method_basis": str(ts["method_basis"]),
            "barrier_kcal": round(barrier, 4),
            "imag_freq_cm1": round(imag_f, 2),
            "theta_COM_deg": round(ts_th, 2),
            "phi_COM_deg": round(ts_phi, 2),
            "R_COM_star_A": round(ts_r, 4),
            "connects_endpoints": bool(ts.get("connects_endpoints", True)),
        })

    if not converged_ts_out:
        raise ValueError("Expected at least 1 converged TS (neb_00_wag)")

    # Verify real 1D in-plane (phi=0) 15-deg valley scan points
    grid = suite["grid"]
    v_th = [float(x) for x in grid["valley_theta_deg"]]
    v_de = [float(x) for x in grid["valley_dE_kcal"]]
    v_r = [float(x) for x in grid["valley_R_A"]]
    if not (len(v_th) == len(v_de) == len(v_r) >= 12):
        raise ValueError("In-plane valley scan arrays have mismatched or insufficient lengths")
    if any(not math.isfinite(x) for x in v_th + v_de + v_r):
        raise ValueError("Non-finite values found in in-plane valley scan")

    in_plane_valley = {
        "method_basis": str(grid["method_basis"]),
        "phi_COM_deg": 0.0,
        "angular_step_deg": float(grid["angular_step_deg"]),
        "n_converged_cells": int(grid["n_converged"]),
        "n_valid_non_clashing": int(grid["n_valid_non_clashing"]),
        "theta_COM_deg": v_th,
        "dE_kcal": v_de,
        "R_COM_star_A": v_r,
    }

    dense_grid = _load_dense_angle_grid(dense_angle_grid_path)

    payload = {
        "schema": "cochem-scribe-f3c-angles-datasource/1.0",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "project": "hcooh-hsh",
        "complex": "HCOOH···H2S",
        "coordinate_system": suite["coordinate_system"],
        "zero_mock_verified": True,
        "integrity_checks": {
            "n_minima_verified": len(minima_out),
            "n_converged_ts_verified": len(converged_ts_out),
            "n_in_plane_valley_points": len(v_th),
            "dense_angle_grid_status": dense_grid["status"],
            "all_bounds_valid": True,
        },
        "minima": minima_out,
        "transition_states": {
            "converged": converged_ts_out,
            "pending_or_rejected": ts_section.get("pending_or_rejected", []),
        },
        "in_plane_valley": in_plane_valley,
        "dense_angle_grid": dense_grid,
        "four_tier_legend": suite.get("four_tier_legend", []),
        "input_provenance": {
            f3_suite_path.name: {
                "sha256": sha256_file(f3_suite_path),
                "bytes": f3_suite_path.stat().st_size,
            },
            "upstream_provenance": suite.get("input_provenance", {}),
        },
    }

    out_json_path.parent.mkdir(parents=True, exist_ok=True)
    out_json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Layer 1 verifier & extractor for Figure F3C (theta_COM vs phi_COM)."
    )
    ap.add_argument("--f3-suite", type=Path, required=True, help="Path to f3_suite_datasource.json")
    ap.add_argument("--out", type=Path, required=True, help="Output path for f3c_angles_datasource.json")
    ap.add_argument(
        "--dense-angle-grid",
        type=Path,
        default=None,
        help="Optional real Tier 1-4 dense 2D (theta_COM, phi_COM) scan grid (.json or .csv).",
    )
    args = ap.parse_args()
    data = verify_and_extract_f3c_angles(args.f3_suite, args.out, args.dense_angle_grid)
    print(
        f"[OK] Wrote {args.out} ({len(data['minima'])} minima, "
        f"{len(data['transition_states']['converged'])} converged TS, "
        f"dense_grid={data['dense_angle_grid']['status']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
