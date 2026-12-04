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
  4. Parse genuine ORCA ``TOTAL RUN TIME:`` solver logs and verified runtime manifests
     with zero hardcoded per-isomer constants and zero per-leg multiplications; emit
     explicit ``status="PENDING"``, ``wall_time_s=None``, ``is_measured=False`` when
     no real solver log or verified runtime receipt exists.
  5. Emit f6_f7_datasource.json with SHA-256 provenance digests for all input files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

T1A_FILENAME = "hcooh-hsh_T1A_rel_energetics.csv"
T2A_FILENAME = "hcooh-hsh_T2A_rotational_constants.csv"
TSTAT_FILENAME = "hcooh-hsh_T_STAT_mlff_benchmark.csv"
MLFF_FILENAME = "mlff_benchmark_full.csv"
WALLTIME_MANIFEST_FILENAMES: tuple[str, ...] = (
    "walltime_manifest.json",
    "measured_walltimes.json",
)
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

# Non-numeric display metadata only; wall-times MUST come from parsed solver logs
# or verified runtime receipts (never hardcoded literals or per-leg multiplications).
QM_WALLTIME_METADATA: dict[str, dict[str, str]] = {
    "GFN2-xTB": {
        "hardware_tag": "xTB CPU",
        "stage_label": "GFN2-xTB\n(xTB CPU Opt+Freq)",
        "color_key": "vermillion",
        "log_subdir": "gfn2_xtb",
    },
    "r2SCAN-3c": {
        "hardware_tag": "ORCA CPU",
        "stage_label": r"r$^2$SCAN-3c" + "\n(ORCA CPU Opt+Freq)",
        "color_key": "bluish_green",
        "log_subdir": "r2scan_3c",
    },
    "\u03c9B97X-V": {
        "hardware_tag": "RTX 3090 GPU",
        "stage_label": r"$\omega$B97X-V" + "\n(RTX 3090 GPU)",
        "color_key": "orange",
        "log_subdir": "wb97xv",
    },
    "revDSD": {
        "hardware_tag": "ORCA CPU",
        "stage_label": "revDSD-PBEP86-D4\n(ORCA CPU Opt+Freq)",
        "color_key": "reddish_purple",
        "log_subdir": "revdsd",
    },
    "DLPNO-CBS": {
        "hardware_tag": "ORCA CPU (6-leg CP)",
        "stage_label": "DLPNO-CCSD(T1)/CBS\n(ORCA CPU 6-leg CP)",
        "color_key": "#333333",
        "log_subdir": "dlpno_cbs",
    },
}

QM_WALLTIME_BAR_ORDER: tuple[str, ...] = (
    "r2SCAN-3c",
    "\u03c9B97X-V",
    "revDSD",
    "DLPNO-CBS",
)

ORCA_TOTAL_RUN_TIME_RE = re.compile(
    r"TOTAL\s+RUN\s+TIME:\s*"
    r"(\d+)\s+days?\s+"
    r"(\d+)\s+hours?\s+"
    r"(\d+)\s+minutes?\s+"
    r"(\d+)\s+seconds?"
    r"(?:\s+(\d+)\s+msec)?",
    re.IGNORECASE,
)

SYNTHETIC_WALLTIME_PATTERN = re.compile(
    r"(?i)("
    r"cpu[\s\-_]*eq|"
    r"equiv|"
    r"extrapolat|"
    r"synthetic|"
    r"estimated|"
    r"projected|"
    r"speedup[\s\-_]*derived|"
    r"s/leg\s*[x\u00d7*]\s*\d+|"
    r"per[\s\-_]*leg\s*[x\u00d7*]\s*\d+|"
    r"\d+(?:\.\d+)?\s*[x\u00d7*]\s*\d+\s*legs?"
    r")"
)


HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _has_verified_digest(entry: Mapping[str, Any]) -> bool:
    """Return True iff entry carries a valid 64-hex source_sha256 or non-empty log_sha256."""
    src_sha = entry.get("source_sha256")
    if isinstance(src_sha, str) and HEX64_RE.fullmatch(src_sha.strip()):
        return True
    log_sha = entry.get("log_sha256")
    if isinstance(log_sha, str) and HEX64_RE.fullmatch(log_sha.strip()):
        return True
    if isinstance(log_sha, Mapping) and log_sha:
        return all(
            isinstance(v, str) and bool(HEX64_RE.fullmatch(v.strip()))
            for v in log_sha.values()
        )
    return False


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
    raise FileNotFoundError(
        f"Required real data file not found: {filename} (searched under {data_dir})"
    )


def parse_orca_total_run_time_seconds(log_path: Path) -> float | None:
    """Parse genuine ORCA ``TOTAL RUN TIME: D days H hours M minutes S seconds [M msec]``.

    Returns total wall-time in seconds from the final ``TOTAL RUN TIME:`` line in
    ``log_path``, or ``None`` if the file does not exist or has no valid timing line.
    """
    p = Path(log_path)
    if not p.is_file():
        return None
    text = p.read_text(encoding="utf-8", errors="replace")
    matches = list(ORCA_TOTAL_RUN_TIME_RE.finditer(text))
    if not matches:
        return None
    m = matches[-1]
    days = int(m.group(1))
    hours = int(m.group(2))
    minutes = int(m.group(3))
    seconds = int(m.group(4))
    msec = int(m.group(5)) if m.group(5) is not None else 0
    total = days * 86400.0 + hours * 3600.0 + minutes * 60.0 + seconds + (msec / 1000.0)
    if not math.isfinite(total) or total <= 0.0:
        return None
    return float(total)


def _pending_walltime_entry(
    key: str,
    *,
    reason: str = "PENDING: no verified solver log or runtime receipt staged",
) -> dict[str, Any]:
    meta = QM_WALLTIME_METADATA.get(
        key,
        {
            "hardware_tag": "PENDING",
            "stage_label": f"{key}\n(PENDING)",
            "color_key": "grey",
        },
    )
    return {
        "key": key,
        "stage_label": meta["stage_label"],
        "hardware_tag": meta["hardware_tag"],
        "color_key": meta["color_key"],
        "status": "PENDING",
        "wall_time_s": None,
        "mean_wall_s": None,
        "campaign_min": None,
        "is_measured": False,
        "is_synthetic": False,
        "provenance": reason,
    }


def _resolve_log_path(raw_path: str | Path, base_dir: Path | None) -> Path:
    p = Path(raw_path)
    if p.is_absolute() or base_dir is None:
        return p
    return (base_dir / p).resolve()


def _parse_single_manifest_entry(
    key: str,
    raw: Mapping[str, Any],
    *,
    n_isomers: int | None,
    base_dir: Path | None,
) -> dict[str, Any]:
    meta = QM_WALLTIME_METADATA.get(
        key,
        {
            "hardware_tag": str(raw.get("hardware_tag", "")).strip(),
            "stage_label": str(raw.get("stage_label", key)),
            "color_key": str(raw.get("color_key", "grey")),
        },
    )
    hw_tag = str(raw.get("hardware_tag") or meta["hardware_tag"]).strip()
    stage_label = str(raw.get("stage_label") or meta["stage_label"])
    color_key = str(raw.get("color_key") or meta["color_key"])
    provenance = str(raw.get("provenance") or "").strip()

    # Preserve explicitly synthetic entries so the gate records & rejects them loudly
    if raw.get("is_synthetic", False):
        wall_s = raw.get("mean_wall_s", raw.get("wall_time_s"))
        camp_m = raw.get("campaign_min")
        if camp_m is None and isinstance(wall_s, int | float) and n_isomers:
            camp_m = float(wall_s) * n_isomers / 60.0
        return {
            "key": key,
            "stage_label": stage_label,
            "hardware_tag": hw_tag,
            "color_key": color_key,
            "status": "REJECTED_SYNTHETIC",
            "wall_time_s": wall_s,
            "mean_wall_s": wall_s,
            "campaign_min": camp_m,
            "is_measured": False,
            "is_synthetic": True,
            "provenance": provenance or "synthetic entry",
        }

    # Mode A: Real ORCA solver log paths declared in manifest
    log_paths_raw = raw.get("orca_logs") or raw.get("log_paths")
    if isinstance(log_paths_raw, list) and log_paths_raw:
        parsed_secs: list[float] = []
        log_digests: dict[str, str] = {}
        missing_or_invalid: list[str] = []
        for lp in log_paths_raw:
            resolved = _resolve_log_path(lp, base_dir)
            sec = parse_orca_total_run_time_seconds(resolved)
            if sec is None:
                missing_or_invalid.append(resolved.name)
            else:
                parsed_secs.append(sec)
                log_digests[resolved.name] = sha256_file(resolved)
        if missing_or_invalid or not parsed_secs:
            return _pending_walltime_entry(
                key,
                reason=f"PENDING: missing or unparseable ORCA log(s): {', '.join(missing_or_invalid)}",
            )
        mean_s = float(np.mean(parsed_secs))
        total_s = float(np.sum(parsed_secs))
        camp_min = total_s / 60.0
        return {
            "key": key,
            "stage_label": stage_label,
            "hardware_tag": hw_tag,
            "color_key": color_key,
            "status": "MEASURED",
            "wall_time_s": mean_s,
            "mean_wall_s": mean_s,
            "total_wall_s": total_s,
            "campaign_min": camp_min,
            "log_count": len(parsed_secs),
            "log_sha256": log_digests,
            "is_measured": True,
            "is_synthetic": False,
            "provenance": provenance
            or f"Parsed ORCA TOTAL RUN TIME from {len(parsed_secs)} solver log(s)",
        }

    # Mode B: Real CSV runtime receipt declared in manifest (e.g. GPU4PySCF wall_s CSV)
    csv_raw = raw.get("csv_path")
    if csv_raw:
        csv_path = _resolve_log_path(csv_raw, base_dir)
        wall_col = str(raw.get("wall_column") or "wall_s")
        if not csv_path.is_file():
            return _pending_walltime_entry(
                key,
                reason=f"PENDING: runtime CSV receipt not found: {csv_path.name}",
            )
        df = pd.read_csv(csv_path, encoding="utf-8-sig")
        if wall_col not in df.columns:
            return _pending_walltime_entry(
                key,
                reason=f"PENDING: column {wall_col!r} missing from {csv_path.name}",
            )
        vals = pd.to_numeric(df[wall_col], errors="coerce").to_numpy(dtype=float)
        if vals.size == 0 or not np.all(np.isfinite(vals)) or np.any(vals <= 0.0):
            return _pending_walltime_entry(
                key,
                reason=f"PENDING: non-finite or non-positive timings in {csv_path.name}",
            )
        mean_s = float(np.mean(vals))
        total_s = float(np.sum(vals))
        return {
            "key": key,
            "stage_label": stage_label,
            "hardware_tag": hw_tag,
            "color_key": color_key,
            "status": "MEASURED",
            "wall_time_s": mean_s,
            "mean_wall_s": mean_s,
            "total_wall_s": total_s,
            "campaign_min": total_s / 60.0,
            "log_count": int(vals.size),
            "source_sha256": sha256_file(csv_path),
            "is_measured": True,
            "is_synthetic": False,
            "provenance": provenance
            or f"{csv_path.name} ({wall_col}, N={vals.size})",
        }

    # Mode C: Verified pre-extracted measured receipt in manifest JSON (requires SHA-256 + measured total)
    wall_raw = raw.get("wall_time_s", raw.get("mean_wall_s"))
    is_meas = raw.get("is_measured") is True
    status_raw = str(raw.get("status") or "").upper()
    if status_raw != "MEASURED" or not is_meas or wall_raw is None:
        return _pending_walltime_entry(
            key,
            reason=provenance or "PENDING: no measured solver wall-time recorded",
        )
    if not _has_verified_digest(raw):
        return _pending_walltime_entry(
            key,
            reason="PENDING: manifest receipt missing 64-hex log_sha256 or source_sha256",
        )

    wall_val = float(wall_raw)
    camp_raw = raw.get("campaign_min")
    if camp_raw is not None:
        camp_val = float(camp_raw)
    elif raw.get("total_wall_s") is not None:
        camp_val = float(raw["total_wall_s"]) / 60.0
    else:
        return _pending_walltime_entry(
            key,
            reason="PENDING: manifest receipt missing explicit measured campaign_min or total_wall_s",
        )

    out_rec: dict[str, Any] = {
        "key": key,
        "stage_label": stage_label,
        "hardware_tag": hw_tag,
        "color_key": color_key,
        "status": "MEASURED",
        "wall_time_s": wall_val,
        "mean_wall_s": wall_val,
        "campaign_min": camp_val,
        "is_measured": True,
        "is_synthetic": False,
        "provenance": provenance,
    }
    if raw.get("source_sha256") is not None:
        out_rec["source_sha256"] = raw["source_sha256"]
    if raw.get("log_sha256") is not None:
        out_rec["log_sha256"] = raw["log_sha256"]
    return out_rec


def parse_walltime_from_manifest(
    source: Path | Mapping[str, Any] | None,
    *,
    n_isomers: int | None = None,
    base_dir: Path | None = None,
) -> dict[str, dict[str, Any]]:
    """Read authentic measured wall-time receipts from a manifest JSON, dict, or data directory.

    Supports:
      - Explicit manifest JSON / dict with ``levels`` (or top-level method keys) referencing
        real ORCA ``.out`` logs (parsed via ``parse_orca_total_run_time_seconds``), runtime CSVs,
        or verified measured receipts.
      - Directory discovery of ``walltime_manifest.json`` / ``measured_walltimes.json``,
        staged ``orca_logs/<level>/*.out`` (or ``walltime_logs/<level>/*.out``), and
        ``wb97xv_gpu_revdsd_preopt.csv``.

    Never fabricates or hardcodes wall-times; missing levels are absent or marked ``PENDING``.
    """
    if source is None:
        return {}

    entries: dict[str, dict[str, Any]] = {}
    resolved_base = base_dir

    if isinstance(source, Mapping):
        manifest_obj: Mapping[str, Any] = source
        levels_block = manifest_obj.get("levels") or manifest_obj.get("methods")
        if isinstance(levels_block, Mapping):
            for key, raw in levels_block.items():
                if isinstance(raw, Mapping):
                    entries[str(key)] = _parse_single_manifest_entry(
                        str(key), raw, n_isomers=n_isomers, base_dir=resolved_base
                    )
        else:
            for key, raw in manifest_obj.items():
                if isinstance(raw, Mapping) and (
                    "orca_logs" in raw
                    or "log_paths" in raw
                    or "csv_path" in raw
                    or "mean_wall_s" in raw
                    or "wall_time_s" in raw
                    or "is_measured" in raw
                    or "status" in raw
                ):
                    entries[str(key)] = _parse_single_manifest_entry(
                        str(key), raw, n_isomers=n_isomers, base_dir=resolved_base
                    )
        return entries

    path = Path(source)
    if path.is_file():
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(loaded, Mapping):
            raise ValueError(f"Wall-time manifest must be a JSON object: {path}")
        return parse_walltime_from_manifest(
            loaded, n_isomers=n_isomers, base_dir=resolved_base or path.parent
        )

    if path.is_dir():
        resolved_base = resolved_base or path
        # 1. Explicit manifest JSON if staged in data_dir or data_dir/downloads
        for fname in WALLTIME_MANIFEST_FILENAMES:
            for cand in (path / fname, path / "downloads" / fname):
                if cand.is_file():
                    entries.update(
                        parse_walltime_from_manifest(
                            cand, n_isomers=n_isomers, base_dir=cand.parent
                        )
                    )
                    break

        # 2. Direct ORCA log directories: orca_logs/<subdir>/*.out or walltime_logs/<subdir>/*.out
        for log_root_name in ("orca_logs", "walltime_logs"):
            log_root = path / log_root_name
            if not log_root.is_dir():
                continue
            for key, meta in QM_WALLTIME_METADATA.items():
                if key in entries and entries[key].get("is_measured") is True:
                    continue
                sub = log_root / meta["log_subdir"]
                if not sub.is_dir():
                    continue
                out_files = sorted(sub.glob("*.out"))
                if out_files:
                    entries[key] = _parse_single_manifest_entry(
                        key,
                        {
                            "orca_logs": [str(f) for f in out_files],
                            "hardware_tag": meta["hardware_tag"],
                            "stage_label": meta["stage_label"],
                            "color_key": meta["color_key"],
                        },
                        n_isomers=n_isomers,
                        base_dir=resolved_base,
                    )

        # 3. Staged GPU4PySCF CSV receipt for wB97X-V if present
        if "\u03c9B97X-V" not in entries:
            for cand in (
                path / "wb97xv_gpu_revdsd_preopt.csv",
                path / "downloads" / "wb97xv_gpu_revdsd_preopt.csv",
            ):
                if cand.is_file():
                    meta = QM_WALLTIME_METADATA["\u03c9B97X-V"]
                    entries["\u03c9B97X-V"] = _parse_single_manifest_entry(
                        "\u03c9B97X-V",
                        {
                            "csv_path": str(cand),
                            "wall_column": "wall_s",
                            "hardware_tag": meta["hardware_tag"],
                            "stage_label": meta["stage_label"],
                            "color_key": meta["color_key"],
                        },
                        n_isomers=n_isomers,
                        base_dir=resolved_base,
                    )
                    break

    return entries


def enforce_measured_walltime_only(
    entries: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Partition candidate campaign wall-time entries into ``(accepted, rejected)``.

    Rejects any entry that:
      - has ``is_synthetic=True`` or ``is_measured is not True``
      - has ``status="PENDING"``
      - lacks a non-empty explicit ``hardware_tag``
      - contains synthetic/CPU-equivalent/extrapolated/per-leg-multiplied wording
      - has non-positive, ``None``, or non-finite ``campaign_min`` / ``mean_wall_s``
    """
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for entry in entries:
        reasons: list[str] = []
        if entry.get("is_synthetic", False):
            reasons.append("is_synthetic=True")
        if str(entry.get("status", "")).upper() != "MEASURED":
            reasons.append("status is not explicitly MEASURED")
        if entry.get("is_measured") is not True:
            reasons.append("is_measured is not True")
        if not _has_verified_digest(entry):
            reasons.append("missing verified 64-hex source_sha256 or log_sha256")

        hw = str(entry.get("hardware_tag", "")).strip()
        if not hw or hw.upper() == "PENDING":
            reasons.append("missing explicit hardware_tag")

        text_blob = " ".join(
            str(entry.get(k, ""))
            for k in ("key", "stage_label", "hardware_tag", "provenance", "wall_source", "notes")
        )
        m = SYNTHETIC_WALLTIME_PATTERN.search(text_blob)
        if m:
            reasons.append(f"synthetic/extrapolated/derived marker detected: '{m.group(0)}'")

        wall_s = entry.get("mean_wall_s", entry.get("wall_time_s"))
        camp_m = entry.get("campaign_min")
        if not isinstance(wall_s, int | float) or isinstance(wall_s, bool) or not np.isfinite(wall_s) or wall_s <= 0:
            reasons.append("invalid mean_wall_s")
        if not isinstance(camp_m, int | float) or isinstance(camp_m, bool) or not np.isfinite(camp_m) or camp_m <= 0:
            reasons.append("invalid campaign_min")

        if reasons:
            rej = dict(entry)
            rej["gate_status"] = "REJECTED"
            rej["rejection_reason"] = "; ".join(reasons)
            rejected.append(rej)
        else:
            acc = dict(entry)
            acc["status"] = "MEASURED"
            acc["wall_time_s"] = float(wall_s)
            acc["mean_wall_s"] = float(wall_s)
            acc["gate_status"] = "ACCEPTED_MEASURED"
            accepted.append(acc)

    return accepted, rejected


def enforce_measured_pareto_points(
    points: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Gate Panel F7(a) Pareto points: only explicitly MEASURED, SHA-256-provenanced entries pass.

    Any point missing explicit ``status == 'MEASURED'``, missing ``is_measured is True``,
    missing a verified 64-hex ``source_sha256`` / ``log_sha256``, carrying synthetic/per-leg
    markers (e.g. ``273.5 s/leg x 6``), or lacking positive finite ``mean_wall_s`` /
    ``mae_vs_cbs`` is demoted to ``PENDING`` and returned in ``rejected``.
    """
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for pt in points:
        reasons: list[str] = []
        if pt.get("is_synthetic", False):
            reasons.append("is_synthetic=True")
        if str(pt.get("status", "")).upper() != "MEASURED":
            reasons.append("status is not explicitly MEASURED")
        if pt.get("is_measured") is not True:
            reasons.append("is_measured is not True")
        if not _has_verified_digest(pt):
            reasons.append("missing verified 64-hex source_sha256 or log_sha256")
        text_blob = " ".join(
            str(pt.get(k, ""))
            for k in ("key", "display", "hardware_tag", "wall_source", "provenance", "notes")
        )
        m = SYNTHETIC_WALLTIME_PATTERN.search(text_blob)
        if m:
            reasons.append(f"synthetic/derived marker detected: '{m.group(0)}'")
        wall_s = pt.get("mean_wall_s", pt.get("wall_time_s"))
        mae = pt.get("mae_vs_cbs")
        if not isinstance(wall_s, int | float) or isinstance(wall_s, bool) or not np.isfinite(wall_s) or wall_s <= 0:
            reasons.append("invalid mean_wall_s")
        if not isinstance(mae, int | float) or isinstance(mae, bool) or not np.isfinite(mae) or mae <= 0:
            reasons.append("invalid mae_vs_cbs")
        if reasons:
            rej = dict(pt)
            rej["status"] = "PENDING"
            rej["is_measured"] = False
            rej["rejection_reason"] = "; ".join(reasons)
            rejected.append(rej)
        else:
            acc = dict(pt)
            acc["status"] = "MEASURED"
            acc["mean_wall_s"] = float(wall_s)
            acc["wall_time_s"] = float(wall_s)
            acc["mae_vs_cbs"] = float(mae)
            accepted.append(acc)
    return accepted, rejected


def assert_measured_walltime_only(entries: list[dict[str, Any]]) -> None:
    """Hard gate assertion: raises ValueError if any entry fails measured-walltime validation."""
    accepted, rejected = enforce_measured_walltime_only(entries)
    if rejected:
        summary = "; ".join(f"{r.get('key', '?')}: {r['rejection_reason']}" for r in rejected)
        raise ValueError(f"Measured-walltime-only validation failed: {summary}")
    if not accepted:
        raise ValueError("Measured-walltime-only validation failed: zero measured wall-time entries provided")


def compute_pareto_frontier(points: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Mark exact mathematical Pareto-optimal methods minimizing ``(mean_wall_s, mae_vs_cbs)``.

    Method ``i`` is dominated iff there exists ``j != i`` with ``wall_j <= wall_i`` and
    ``mae_j <= mae_i`` and at least one strict inequality.
    """
    out = [dict(p) for p in points]
    for i, p_i in enumerate(out):
        dominated = False
        for j, p_j in enumerate(out):
            if i == j:
                continue
            if (
                p_j["mean_wall_s"] <= p_i["mean_wall_s"]
                and p_j["mae_vs_cbs"] <= p_i["mae_vs_cbs"]
            ) and (
                p_j["mean_wall_s"] < p_i["mean_wall_s"]
                or p_j["mae_vs_cbs"] < p_i["mae_vs_cbs"]
            ):
                dominated = True
                break
        p_i["pareto"] = not dominated
    return out


def extract_f6_f7_datasource(
    data_dir: Path,
    out_dir: Path,
    *,
    walltime_manifest: Path | Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run Layer 1 verification and extraction on real staged HCOOH-H2S CSVs and solver logs."""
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
    y_rev_de = t1a["dE_e_revDSD_kcal"].to_numpy(dtype=float)
    y_rev_b = t2a["B_e_revDSD_MHz"].to_numpy(dtype=float)

    if not np.all(np.isfinite(y_cbs)):
        raise ValueError("Incomplete DLPNO-CCSD(T1)/CBS reference energies (NaN/inf detected)")
    if not np.all(np.isfinite(y_rev_de)):
        raise ValueError("Incomplete revDSD reference energies (NaN/inf detected)")
    if not np.all(np.isfinite(y_rev_b)) or np.any(y_rev_b <= 0):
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

    # Exact revDSD vs DLPNO-CCSD(T1)/CBS stats
    rev_diffs = y_rev_de - y_cbs
    rev_slope, rev_int, rev_r, _, _ = stats.linregress(y_cbs, y_rev_de)
    rev_rho, _ = stats.spearmanr(y_rev_de, y_cbs)
    rev_tau, _ = stats.kendalltau(y_rev_de, y_cbs)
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
        sub = mlff_h2s[
            (mlff_h2s["level"] == lev) & (mlff_h2s["isomer"].isin(w_isos))
        ].set_index("isomer")
        b_arr = np.array([float(sub.loc[w, "B_e_MHz"]) for w in w_isos], dtype=float)
        w_arr = np.array([float(sub.loc[w, "wall_s"]) for w in w_isos], dtype=float)
        if not np.all(np.isfinite(b_arr)) or not np.all(np.isfinite(w_arr)):
            raise ValueError(f"Non-finite B_e or wall_s for {lev} in mlff_benchmark_full.csv")
        method_b_series[lev] = [float(v) for v in b_arr]
        be_pct_errors[lev] = [float(e) for e in ((b_arr - y_rev_b) / y_rev_b * 100.0)]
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
        be_pct_errors[m_name] = [float(e) for e in ((b_arr - y_rev_b) / y_rev_b * 100.0)]

    # 4. Bland-Altman data (MACE-OFF-23L vs DLPNO-CCSD(T1)/CBS)
    ba_model = "MACE-OFF-23L"
    de_ba = np.array(method_de_series[ba_model], dtype=float)
    ba_diffs = de_ba - y_cbs
    ba_means = (de_ba + y_cbs) / 2.0
    ba_mean_bias = float(np.mean(ba_diffs))
    ba_std_bias = float(np.std(ba_diffs, ddof=1))

    # 5. Parse authentic QM wall-times from solver logs / manifest (ZERO hardcoded literals)
    qm_walltimes = parse_walltime_from_manifest(
        walltime_manifest if walltime_manifest is not None else data_dir,
        n_isomers=n_isos,
        base_dir=data_dir,
    )
    # Validate any candidate QM receipts through the strict gate; reject synthetic/derived
    qm_measured_valid: dict[str, dict[str, Any]] = {}
    qm_pending_records: dict[str, dict[str, Any]] = {}
    rejected_walltime: list[dict[str, Any]] = []

    for key in QM_WALLTIME_METADATA:
        rec = qm_walltimes.get(key)
        if rec is None:
            qm_pending_records[key] = _pending_walltime_entry(key)
        elif rec.get("status") == "PENDING" and not rec.get("is_synthetic", False):
            qm_pending_records[key] = rec
        else:
            acc_one, rej_one = enforce_measured_walltime_only([rec])
            if acc_one:
                qm_measured_valid[key] = acc_one[0]
            else:
                rejected_walltime.extend(rej_one)
                qm_pending_records[key] = _pending_walltime_entry(
                    key,
                    reason=f"PENDING: candidate wall-time rejected ({rej_one[0]['rejection_reason']})",
                )

    # Also capture any extra explicitly synthetic manifest entries in the audit list
    for extra_key, rec in qm_walltimes.items():
        if extra_key not in QM_WALLTIME_METADATA:
            _, rej_extra = enforce_measured_walltime_only([rec])
            rejected_walltime.extend(rej_extra)

    # 6. F7(a) Dual-Log Pareto dataset (only genuinely measured methods enter numeric Pareto)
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

    mlff_sha = sha256_file(mlff_path)
    pareto_raw: list[dict[str, Any]] = []
    pareto_pending: list[dict[str, Any]] = []
    for key, disp, col_key, mk, hw_tag in pareto_specs:
        if key == "DLPNO-CBS":
            mae_val = None
            is_ref_floor = False
        else:
            mae_val = float(stats_vs_cbs[key]["mae"])
            is_ref_floor = False

        if key in mlff_wall_s and mae_val is not None:
            pareto_raw.append(
                {
                    "key": key,
                    "display": disp,
                    "color_key": col_key,
                    "marker": mk,
                    "hardware_tag": hw_tag,
                    "status": "MEASURED",
                    "is_measured": True,
                    "is_synthetic": False,
                    "wall_time_s": mlff_wall_s[key]["mean_wall_s"],
                    "mean_wall_s": mlff_wall_s[key]["mean_wall_s"],
                    "mae_vs_cbs": mae_val,
                    "is_reference_precision_floor": is_ref_floor,
                    "source_sha256": mlff_sha,
                    "wall_source": f"mlff_benchmark_full.csv mean wall_s (hcooh-hsh, N={n_isos})",
                }
            )
        elif key in qm_measured_valid and mae_val is not None:
            qrec = qm_measured_valid[key]
            qpt: dict[str, Any] = {
                "key": key,
                "display": disp,
                "color_key": col_key,
                "marker": mk,
                "hardware_tag": qrec["hardware_tag"],
                "status": "MEASURED",
                "is_measured": True,
                "is_synthetic": False,
                "wall_time_s": qrec["mean_wall_s"],
                "mean_wall_s": qrec["mean_wall_s"],
                "mae_vs_cbs": mae_val,
                "is_reference_precision_floor": is_ref_floor,
                "wall_source": qrec["provenance"],
            }
            if qrec.get("source_sha256") is not None:
                qpt["source_sha256"] = qrec["source_sha256"]
            if qrec.get("log_sha256") is not None:
                qpt["log_sha256"] = qrec["log_sha256"]
            pareto_raw.append(qpt)
        else:
            pending_reason = (
                "PENDING: reference method (MAE=0 by definition; requires measured wall-time logs)"
                if key == "DLPNO-CBS"
                else qm_pending_records[key]["provenance"]
            )
            pareto_pending.append(
                {
                    "key": key,
                    "display": disp,
                    "color_key": col_key,
                    "marker": mk,
                    "hardware_tag": hw_tag,
                    "status": "PENDING",
                    "is_measured": False,
                    "wall_time_s": None,
                    "mean_wall_s": None,
                    "mae_vs_cbs": mae_val,
                    "is_reference_precision_floor": is_ref_floor,
                    "wall_source": pending_reason,
                }
            )

    pareto_valid, pareto_rejected = enforce_measured_pareto_points(pareto_raw)
    pareto_pending.extend(pareto_rejected)
    pareto_points = compute_pareto_frontier(pareto_valid)

    # 7. F7(b) Measured-Only Campaign Wall-Times + honest PENDING rows
    candidate_measured: list[dict[str, Any]] = [
        {
            "key": "MACE-OFF-23L",
            "stage_label": "MACE-OFF-23L\n(RTX 3090 GPU)",
            "hardware_tag": "RTX 3090 GPU",
            "color_key": "sky_blue",
            "status": "MEASURED",
            "wall_time_s": mlff_wall_s["MACE-OFF-23L"]["mean_wall_s"],
            "mean_wall_s": mlff_wall_s["MACE-OFF-23L"]["mean_wall_s"],
            "campaign_min": mlff_wall_s["MACE-OFF-23L"]["campaign_min"],
            "is_measured": True,
            "is_synthetic": False,
            "source_sha256": mlff_sha,
            "provenance": f"mlff_benchmark_full.csv exact sum(wall_s) over {n_isos} working isomers",
        }
    ]
    pending_walltime_bars: list[dict[str, Any]] = []

    for key in QM_WALLTIME_BAR_ORDER:
        if key in qm_measured_valid:
            candidate_measured.append(qm_measured_valid[key])
        else:
            pending_walltime_bars.append(qm_pending_records[key])

    accepted_walltime, extra_rejected = enforce_measured_walltime_only(candidate_measured)
    rejected_walltime.extend(extra_rejected)
    assert_measured_walltime_only(accepted_walltime)

    datasource: dict[str, Any] = {
        "schema_version": "cochem-scribe-f6-f7-datasource/1.1",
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
            "measured_walltime_only": "PASS",
            "measured_walltime_count": len(accepted_walltime),
            "pending_walltime_count": len(pending_walltime_bars),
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
            "dE_e_revDSD_kcal": [float(v) for v in y_rev_de],
            "B_e_revDSD_MHz": [float(v) for v in y_rev_b],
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
        "f7_a_pending_points": pareto_pending,
        "f7_b_measured_walltime": accepted_walltime,
        "f7_b_pending_walltime": pending_walltime_bars,
        "f7_b_rejected_synthetic_audit": rejected_walltime,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / DATASOURCE_FILENAME
    out_path.write_text(
        json.dumps(datasource, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return datasource


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Layer 1: Verify real HCOOH-H2S DLPNO-CCSD(T1)/CBS data and emit f6_f7_datasource.json."
    )
    parser.add_argument(
        "--data-dir", type=Path, required=True, help="Directory containing staged real CSV files."
    )
    parser.add_argument(
        "--out-dir", type=Path, required=True, help="Output directory for f6_f7_datasource.json."
    )
    parser.add_argument(
        "--walltime-manifest",
        type=Path,
        default=None,
        help="Optional explicit JSON manifest or directory of measured solver wall-time logs.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    ds = extract_f6_f7_datasource(
        args.data_dir, args.out_dir, walltime_manifest=args.walltime_manifest
    )
    print(
        f"OK Layer-1 extracted {DATASOURCE_FILENAME} "
        f"(N={ds['n_isomers']}, measured={ds['gates']['measured_walltime_count']}, "
        f"pending={ds['gates']['pending_walltime_count']}, "
        f"rejected_synthetic={ds['gates']['rejected_synthetic_count']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
