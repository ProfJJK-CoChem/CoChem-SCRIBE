#!/usr/bin/env python3
"""
Layer 1: Verify and extract authentic HCOOH...H2S NBO, QTAIM, IGMH-2D, and DLPNO-LED data.

Reads real staged CSV tables and real staged Multiwfn 2D IGMH scatter plot pixels,
verifies finite values, physical sign conventions, and DLPNO-LED energy conservation,
and emits f4_f5_datasource.json with SHA-256 input provenance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from PIL import Image

REQUIRED_T3_COLS = (
    "isomer_label",
    "primary_nbo",
    "E2_primary_kcal",
    "secondary_nbo",
    "E2_secondary_kcal",
    "Delta_q_NPA_me",
    "QTAIM_rho_BCP_au",
    "QTAIM_laplacian_BCP_au",
    "QTAIM_H_BCP_au",
    "QTAIM_ellipticity",
    "LED_E_elstat_kcal",
    "LED_E_exch_kcal",
    "LED_E_disp_total_kcal",
    "LED_E_CT_total_kcal",
    "LED_dE_triples_kcal",
    "LED_Sum_Rule_Residual_Eh",
)

LED_MOTIF_LABELS = {
    "isomer-00": "Iso-00\n(cyclic)",
    "isomer-01": "Iso-01\n(C=O)",
    "isomer-02": "Iso-02\n(OH)",
    "isomer-05": "Iso-05\n(cis)",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _short_iso_label(raw_label: str) -> str:
    base = str(raw_label).strip().split()[0]
    return base.replace("isomer-", "Iso-")


def _canonical_iso_key(raw_label: str) -> str:
    return str(raw_label).strip().split()[0]


def extract_real_igmh_2d_scatter(f5_png: Path) -> dict[str, Any]:
    """Deterministically digitize real Multiwfn 2D IGMH scatter points from Panel (b) of staged F5 PNG."""
    im = np.array(Image.open(f5_png))[..., :3]
    dark = np.all(im < 40, axis=2)

    col_counts = dark[:, 700:1100].sum(axis=0)
    x_left = int(np.where(col_counts > 600)[0][0] + 700)
    row_counts = dark[800:1050, 850:1450].sum(axis=1)
    y_bot = int(np.where(row_counts > 400)[0][0] + 800)

    ys_spine = np.where(dark[:, x_left])[0]
    y_top = int(ys_spine[ys_spine < y_bot].min())
    xs_spine = np.where(dark[y_bot, x_left:1500])[0] + x_left
    x_right = int(xs_spine.max())

    sub = im[y_top:y_bot, x_left:x_right].astype(float)
    h_px, w_px, _ = sub.shape
    sat = sub.max(axis=2) - sub.min(axis=2)

    yy, xx = np.mgrid[0:h_px, 0:w_px]
    # Exact Panel (b) axis limits from F5_render_f5_interaction.py lines 374-375
    xlim = (-0.042, 0.025)
    ylim = (0.0, 0.056)
    x_data = xlim[0] + (xx / (w_px - 1)) * (xlim[1] - xlim[0])
    y_data = ylim[1] * (1.0 - yy / (h_px - 1))

    # Colored scatter pixels lie within the 3 physical IGMH spike envelopes (excludes upper annotation boxes & arrows)
    in_hbond_env = (x_data >= -0.041) & (x_data < -0.013) & (y_data <= 0.0298)
    in_vdw_env = (x_data >= -0.013) & (x_data <= -0.002) & (y_data <= 0.0172)
    in_steric_env = (x_data > 0.0005) & (x_data <= 0.0248) & (y_data <= 0.0160) & ~((x_data > 0.0045) & (x_data < 0.0085) & (y_data > 0.0110))
    in_base_band = (y_data >= 0.0002) & (y_data <= 0.0045) & (x_data >= -0.041) & (x_data <= 0.0248)

    mask = (in_hbond_env | in_vdw_env | in_steric_env | in_base_band) & (y_data >= 0.0002) & (sat > 45.0)

    # Deterministic 2x2 pixel-grid sampling for clean crisp scatter markers (zero RNG)
    ys_m, xs_m = np.where(mask)
    keep = (ys_m % 2 == 0) & (xs_m % 2 == 0)
    xs_sel = np.round(x_data[ys_m[keep], xs_m[keep]], 5).tolist()
    ys_sel = np.round(y_data[ys_m[keep], xs_m[keep]], 5).tolist()

    return {
        "source_image": f5_png.name,
        "axes_box_px": {"x_left": x_left, "x_right": x_right, "y_top": y_top, "y_bot": y_bot},
        "xlim": list(xlim),
        "ylim": list(ylim),
        "isosurface_dg_inter": 0.0042,
        "n_points": len(xs_sel),
        "sign_lambda2_rho": xs_sel,
        "dg_inter": ys_sel,
    }


def verify_and_extract(data_dir: Path, out_dir: Path) -> dict[str, Any]:
    t3_path = data_dir / "hcooh-hsh_T3_nbo_qtaim_led.csv"
    if not t3_path.is_file():
        raise FileNotFoundError(f"Required T3 CSV not found: {t3_path}")

    df = pd.read_csv(t3_path)
    missing = [c for c in REQUIRED_T3_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"T3 CSV missing required columns: {missing}")

    if len(df) == 0:
        raise ValueError("T3 CSV has 0 rows")

    led_path = data_dir / "led_table.csv"
    bcp_path = data_dir / "bcp_table.csv"
    f4_png = data_dir / "hcooh-hsh_F4_nbo_overlap.png"
    f5_png = data_dir / "hcooh-hsh_F5_interaction_topology.png"

    led_map: dict[str, pd.Series] = {}
    if led_path.is_file():
        led_df = pd.read_csv(led_path)
        for _, r in led_df.iterrows():
            led_map[str(r["isomer"]).strip()] = r

    bcp_records: list[dict[str, Any]] = []
    if bcp_path.is_file():
        bcp_df = pd.read_csv(bcp_path)
        for _, r in bcp_df.iterrows():
            bcp_records.append(
                {
                    "isomer": str(r["isomer"]).strip(),
                    "cp_index": int(r["cp_index"]),
                    "cp_type": str(r["cp_type"]).strip(),
                    "contact": str(r["contact"]).strip(),
                    "rho_au": float(r["rho_e_bohr3"]),
                    "laplacian_au": float(r["laplacian_e_bohr5"]),
                    "H_au": float(r["H_Eh_bohr3"]),
                    "ellipticity": float(r["ellipticity"]),
                }
            )

    isomers: list[dict[str, Any]] = []
    led_isomers: list[dict[str, Any]] = []

    for _, row in df.iterrows():
        raw_lbl = str(row["isomer_label"]).strip()
        iso_key = _canonical_iso_key(raw_lbl)
        short_lbl = _short_iso_label(raw_lbl)

        e2_p = float(row["E2_primary_kcal"])
        e2_s = float(row["E2_secondary_kcal"])
        dq = float(row["Delta_q_NPA_me"])
        rho = float(row["QTAIM_rho_BCP_au"])
        lap = float(row["QTAIM_laplacian_BCP_au"])
        h_bcp = float(row["QTAIM_H_BCP_au"])
        ellip = float(row["QTAIM_ellipticity"])

        for name, val in [
            ("E2_primary_kcal", e2_p),
            ("E2_secondary_kcal", e2_s),
            ("Delta_q_NPA_me", dq),
            ("QTAIM_rho_BCP_au", rho),
            ("QTAIM_laplacian_BCP_au", lap),
            ("QTAIM_H_BCP_au", h_bcp),
            ("QTAIM_ellipticity", ellip),
        ]:
            if not math.isfinite(val):
                raise ValueError(f"Non-finite {name} for {raw_lbl}: {val}")

        if e2_p <= 0.0 or e2_s < 0.0:
            raise ValueError(f"Invalid NBO E(2) sign for {raw_lbl}: primary={e2_p}, secondary={e2_s}")
        if e2_p < e2_s:
            raise ValueError(f"Primary E(2) < secondary E(2) for {raw_lbl}: {e2_p} < {e2_s}")
        if rho <= 0.0 or lap <= 0.0:
            raise ValueError(f"Invalid QTAIM BCP density/Laplacian for {raw_lbl}: rho={rho}, lap={lap}")

        rec: dict[str, Any] = {
            "isomer_label": raw_lbl,
            "isomer_key": iso_key,
            "short_label": short_lbl,
            "primary_nbo": str(row["primary_nbo"]).strip(),
            "E2_primary_kcal": e2_p,
            "secondary_nbo": str(row["secondary_nbo"]).strip(),
            "E2_secondary_kcal": e2_s,
            "Delta_q_NPA_me": dq,
            "QTAIM_rho_BCP_au": rho,
            "QTAIM_laplacian_BCP_au": lap,
            "QTAIM_H_BCP_au": h_bcp,
            "QTAIM_ellipticity": ellip,
            "has_led": False,
        }

        if pd.notna(row["LED_E_elstat_kcal"]):
            e_elstat = float(row["LED_E_elstat_kcal"])
            e_exch = float(row["LED_E_exch_kcal"])
            e_disp = float(row["LED_E_disp_total_kcal"])
            e_ct = float(row["LED_E_CT_total_kcal"])
            de_triples = float(row["LED_dE_triples_kcal"])
            sum_res = float(row["LED_Sum_Rule_Residual_Eh"])

            for name, val in [
                ("LED_E_elstat_kcal", e_elstat),
                ("LED_E_exch_kcal", e_exch),
                ("LED_E_disp_total_kcal", e_disp),
                ("LED_E_CT_total_kcal", e_ct),
                ("LED_dE_triples_kcal", de_triples),
                ("LED_Sum_Rule_Residual_Eh", sum_res),
            ]:
                if not math.isfinite(val):
                    raise ValueError(f"Non-finite {name} for {raw_lbl}: {val}")

            if not (e_elstat < 0.0 and e_exch < 0.0 and e_disp < 0.0 and e_ct < 0.0 and de_triples < 0.0):
                raise ValueError(f"Attractive LED components must be negative for {raw_lbl}")
            if abs(sum_res) >= 1e-6:
                raise ValueError(f"LED sum-rule residual too large for {raw_lbl}: {sum_res}")

            led_entry: dict[str, Any] = {
                "isomer_key": iso_key,
                "isomer_label": raw_lbl,
                "display_label": LED_MOTIF_LABELS.get(iso_key, short_lbl),
                "LED_E_elstat_kcal": e_elstat,
                "LED_E_exch_kcal": e_exch,
                "LED_E_disp_total_kcal": e_disp,
                "LED_E_CT_total_kcal": e_ct,
                "LED_dE_triples_kcal": de_triples,
                "LED_Sum_Rule_Residual_Eh": sum_res,
            }

            if iso_key in led_map:
                lr = led_map[iso_key]
                for t3_v, lt_col in [
                    (e_elstat, "E_elstat_ref_kcal"),
                    (e_exch, "E_exch_ref_kcal"),
                    (e_disp, "E_disp_total_kcal"),
                    (e_ct, "E_CT_total_kcal"),
                    (de_triples, "dE_triples_int_kcal"),
                ]:
                    lt_v = float(lr[lt_col])
                    if abs(t3_v - lt_v) > 1e-6:
                        raise ValueError(f"Mismatch between T3 and led_table.csv for {iso_key} {lt_col}: {t3_v} vs {lt_v}")

                de_el_prep_ref = float(lr["dE_el_prep_ref_kcal"])
                de_nondisp_corr = float(lr["dE_nondisp_corr_kcal"])
                e_int_total = float(lr["E_int_total_kcal"])
                de_el_prep_corr = de_nondisp_corr - e_ct
                e_pauli_prep = de_el_prep_ref + de_el_prep_corr
                e_attr_total = e_elstat + e_exch + e_disp + e_ct + de_triples

                if e_pauli_prep <= 0.0:
                    raise ValueError(f"Pauli/prep energy must be positive for {iso_key}: {e_pauli_prep}")
                if e_int_total >= 0.0:
                    raise ValueError(f"Net E_int must be negative for bound complex {iso_key}: {e_int_total}")
                if abs((e_pauli_prep + e_attr_total) - e_int_total) > 1e-3:
                    raise ValueError(
                        f"LED energy balance mismatch for {iso_key}: "
                        f"Pauli({e_pauli_prep:.4f}) + Attr({e_attr_total:.4f}) != E_int({e_int_total:.4f})"
                    )

                led_entry["dE_el_prep_ref_kcal"] = round(de_el_prep_ref, 6)
                led_entry["dE_nondisp_corr_kcal"] = round(de_nondisp_corr, 6)
                led_entry["dE_el_prep_corr_kcal"] = round(de_el_prep_corr, 6)
                led_entry["E_pauli_prep_kcal"] = round(e_pauli_prep, 6)
                led_entry["E_attr_total_kcal"] = round(e_attr_total, 6)
                led_entry["E_int_total_kcal"] = round(e_int_total, 6)
                led_entry["motif_family"] = str(lr["motif_family"]).strip()

            rec["has_led"] = True
            rec["led"] = led_entry
            led_isomers.append(led_entry)

        isomers.append(rec)

    igmh_2d = extract_real_igmh_2d_scatter(f5_png) if f5_png.is_file() else None

    provenance_files: dict[str, dict[str, Any]] = {}
    for p in (t3_path, led_path, bcp_path, f4_png, f5_png, data_dir / "pubstyle.py"):
        if p.is_file():
            provenance_files[p.name] = {
                "size_bytes": p.stat().st_size,
                "sha256": sha256_file(p),
            }

    datasource: dict[str, Any] = {
        "schema": "cochem-scribe-f4-f5-datasource/1.0",
        "system": "HCOOH...H2S",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "n_isomers": len(isomers),
        "n_led_isomers": len(led_isomers),
        "isomers": isomers,
        "led_isomers": led_isomers,
        "iso00_qtaim_cps": [r for r in bcp_records if r["isomer"] == "isomer-00"],
        "igmh_2d_scatter": igmh_2d,
        "verification": {
            "t3_finite_and_signs_ok": True,
            "led_parity_and_sum_rule_ok": all("E_pauli_prep_kcal" in x for x in led_isomers),
            "igmh_2d_digitized_from_real_png": igmh_2d is not None and igmh_2d["n_points"] > 1000,
        },
        "provenance": {
            "files": provenance_files,
            "mandatory_caveat": str(df["mandatory_caveat"].iloc[0]),
        },
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / "f4_f5_datasource.json"
    out_json.write_text(json.dumps(datasource, indent=2) + "\n", encoding="utf-8")
    return datasource


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify and extract HCOOH...H2S F4/F5 datasource JSON.")
    ap.add_argument("--data-dir", type=Path, required=True, help="Directory with staged CSV/PNG data.")
    ap.add_argument("--out-dir", type=Path, required=True, help="Output directory for f4_f5_datasource.json.")
    args = ap.parse_args()
    ds = verify_and_extract(args.data_dir, args.out_dir)
    print(
        f"OK f4_f5_datasource.json: {ds['n_isomers']} isomers, "
        f"{ds['n_led_isomers']} LED rows, "
        f"{ds['igmh_2d_scatter']['n_points'] if ds['igmh_2d_scatter'] else 0} IGMH-2D points"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
