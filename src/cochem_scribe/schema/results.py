"""Canonical 19-column `energy_results.csv` contract and table CSV schemas."""

from __future__ import annotations

import math
import os
import re
from pathlib import Path
from typing import Any

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_validator

from cochem_scribe.style.pubstyle import (
    MONOMER_LABELS,
    SCHEMA_COLUMNS,
    SCHEMA_KEY,
    SCHEMA_NUMERIC_COLUMNS,
    SCHEMA_PROJECTS,
    SCHEMA_TEXT_COLUMNS,
    SchemaError,
    check_results,
    read_results,
    upsert_results,
)

ENERGY_RESULTS_SCHEMA_VERSION: str = "cochem-energy-results/1.0"
ENERGY_RESULTS_COLUMNS: tuple[str, ...] = tuple(SCHEMA_COLUMNS)
assert len(ENERGY_RESULTS_COLUMNS) == 19, "Canonical energy_results.csv contract must have exactly 19 columns"

_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ][0-9:.+\-Z]+)?$")
_PENDING_TOKENS = frozenset({"", "PENDING", "NAN", "NONE", "NULL", "TBD", "N/A"})


def _parse_optional_finite_float(value: Any, field_name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, float):
        return None if math.isnan(value) else (value if math.isfinite(value) else _raise_nonfinite(value, field_name))
    if isinstance(value, str):
        text = value.strip()
        if text.upper() in _PENDING_TOKENS:
            return None
        parsed = float(text)
    else:
        parsed = float(value)
    if not math.isfinite(parsed):
        return _raise_nonfinite(value, field_name)
    return parsed


def _raise_nonfinite(value: Any, field_name: str) -> float:
    raise ValueError(f"Field {field_name!r} must be finite or PENDING/NaN, got {value!r}")


class EnergyResultRow(BaseModel):
    """Pydantic validator for a single row of the 19-column `energy_results.csv` contract."""

    model_config = ConfigDict(extra="allow")

    isomer: str = Field(..., min_length=1)
    project: str = Field(..., min_length=1)
    level: str = Field(..., min_length=1)
    E_e_Eh: float | None = None
    ZPE_Eh: float | None = None
    dE_e_kcal: float | None = None  # noqa: N815
    dE_0_kcal: float | None = None  # noqa: N815
    D_e_raw_kcal: float | None = None
    D_e_CP_kcal: float | None = None
    D_e_halfCP_kcal: float | None = None
    A_e_MHz: float | None = None
    B_e_MHz: float | None = None
    C_e_MHz: float | None = None
    max_gradient_Eh_bohr: float | None = None  # noqa: N815
    softest_freq_cm1: float | None = None
    n_imag: int | None = None
    uncertainty_label: str = ""
    provenance: str = ""
    computed_on: str = ""

    @field_validator(
        "E_e_Eh",
        "ZPE_Eh",
        "dE_e_kcal",
        "dE_0_kcal",
        "D_e_raw_kcal",
        "D_e_CP_kcal",
        "D_e_halfCP_kcal",
        "A_e_MHz",
        "B_e_MHz",
        "C_e_MHz",
        "max_gradient_Eh_bohr",
        "softest_freq_cm1",
        mode="before",
    )
    @classmethod
    def _validate_float_or_pending(cls, v: Any, info: Any) -> float | None:
        return _parse_optional_finite_float(v, info.field_name)

    @field_validator("n_imag", mode="before")
    @classmethod
    def _validate_n_imag(cls, v: Any) -> int | None:
        if v is None:
            return None
        if isinstance(v, float):
            if math.isnan(v):
                return None
            if v < 0 or not v.is_integer():
                raise ValueError(f"n_imag must be a non-negative integer, got {v!r}")
            return int(v)
        if isinstance(v, str):
            text = v.strip()
            if text.upper() in _PENDING_TOKENS:
                return None
            fv = float(text)
            if fv < 0 or not fv.is_integer():
                raise ValueError(f"n_imag must be a non-negative integer, got {v!r}")
            return int(fv)
        iv = int(v)
        if iv < 0:
            raise ValueError(f"n_imag must be >= 0, got {v!r}")
        return iv

    @field_validator("computed_on", mode="before")
    @classmethod
    def _validate_computed_on(cls, v: Any) -> str:
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return ""
        text = str(v).strip()
        if text and not _ISO_DATE_RE.match(text):
            raise ValueError(f"computed_on must be an ISO-8601 date/timestamp, got {text!r}")
        return text


def check_energy_results(
    df: pd.DataFrame,
    *,
    strict: bool = False,
    allow_any_project: bool = False,
) -> pd.DataFrame:
    """Validate a DataFrame against the canonical 19-column `energy_results.csv` schema.

    When `allow_any_project=False` (default), delegates strict vdW checks to `pubstyle.check_results`.
    When `allow_any_project=True`, enforces all 19 columns, unique `(project, isomer, level)` keys,
    non-empty `project`/`isomer`/`level`/`provenance`, finite-or-NaN numerics, and ISO dates across
    all 9 CoChem pathways.
    """
    if not hasattr(df, "columns"):
        raise TypeError("check_energy_results expects a pandas DataFrame")
    missing = [c for c in ENERGY_RESULTS_COLUMNS if c not in df.columns]
    if missing:
        raise SchemaError(
            f"energy_results table is missing {len(missing)} required column(s): "
            f"{', '.join(missing)}"
        )
    if not strict:
        return df
    if not allow_any_project:
        return check_results(df, strict=True)

    problems: list[str] = []
    for row_idx, row in enumerate(df.to_dict(orient="records"), start=2):
        try:
            validated = EnergyResultRow.model_validate(row)
            if not validated.provenance.strip():
                problems.append(f"row {row_idx}: provenance is empty")
        except Exception as exc:
            problems.append(f"row {row_idx}: {exc}")

    dup = df.duplicated(list(SCHEMA_KEY), keep=False)
    if dup.any():
        keys = sorted({tuple(map(str, k)) for k in df.loc[dup, list(SCHEMA_KEY)].itertuples(index=False)})
        problems.append(f"duplicate (project, isomer, level) rows: {keys[:5]}")

    if problems:
        raise SchemaError(f"{len(problems)} energy_results schema problem(s):\n  " + "\n  ".join(problems[:40]))
    return df


def read_energy_results(
    path: str | os.PathLike[str],
    *,
    check: bool = True,
    strict: bool = False,
    allow_any_project: bool = False,
) -> pd.DataFrame:
    """Read a 19-column `energy_results.csv` preserving empty/PENDING numerics as NaN."""
    df = read_results(path, check=False, strict=False)
    if check:
        check_energy_results(df, strict=strict, allow_any_project=allow_any_project)
    return df


def upsert_energy_results(
    path: str | os.PathLike[str],
    new_rows: pd.DataFrame,
    *,
    allow_any_project: bool = False,
) -> pd.DataFrame:
    """Atomically upsert rows into a 19-column `energy_results.csv`."""
    if not allow_any_project:
        return upsert_results(path, new_rows)
    check_energy_results(new_rows, strict=True, allow_any_project=True)
    p = Path(path)
    new_norm = new_rows.copy()
    for col in ENERGY_RESULTS_COLUMNS:
        new_norm[col] = new_norm[col].map(
            lambda v: "" if (v is None or (isinstance(v, float) and math.isnan(v))) else str(v).strip()
        )
    if p.exists():
        old = pd.read_csv(p, encoding="utf-8-sig", dtype=str, keep_default_na=False)
        check_energy_results(old, strict=True, allow_any_project=True)
        new_keys = set(new_norm[list(SCHEMA_KEY)].itertuples(index=False, name=None))
        keep = [k not in new_keys for k in old[list(SCHEMA_KEY)].itertuples(index=False, name=None)]
        merged = pd.concat([old[keep], new_norm], ignore_index=True)
    else:
        merged = new_norm
    extras = [c for c in merged.columns if c not in ENERGY_RESULTS_COLUMNS]
    merged = merged[list(ENERGY_RESULTS_COLUMNS) + extras].fillna("").astype(str)
    merged = merged.sort_values(by=list(SCHEMA_KEY), kind="mergesort").reset_index(drop=True)
    text = merged.to_csv(index=False, lineterminator="\n").encode("utf-8")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.tmp")
    tmp.write_bytes(text)
    os.replace(tmp, p)
    return merged


__all__ = [
    "ENERGY_RESULTS_COLUMNS",
    "ENERGY_RESULTS_SCHEMA_VERSION",
    "EnergyResultRow",
    "MONOMER_LABELS",
    "SCHEMA_COLUMNS",
    "SCHEMA_KEY",
    "SCHEMA_NUMERIC_COLUMNS",
    "SCHEMA_PROJECTS",
    "SCHEMA_TEXT_COLUMNS",
    "SchemaError",
    "check_energy_results",
    "read_energy_results",
    "upsert_energy_results",
]
