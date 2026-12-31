"""Atomic, lock-safe Narrative-First `figure_ledger.csv` engine (CoChem-SCRIBE v1.0, R3).

Enforces the Narrative-First publication contract:
- Mandatory `study_role`, `scientific_claim`, and `companion_table_id` metadata
- Honest preservation of `PENDING` / `NaN` slots (never fabricated or coerced to 0)
- Atomic POSIX/Windows file-lock + `os.replace` writes with pure LF endings
- Prohibition of embedded Matplotlib `ax.table` objects (R2/R3)
"""

from __future__ import annotations

import ast
import csv
import datetime as dt
import json
import math
import os
import time
import warnings
from collections.abc import Iterable, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pandas as pd

from cochem_scribe.schema.package import BundleStatus, compute_file_sha256
from cochem_scribe.style.pubstyle import check_no_embedded_table

NARRATIVE_REQUIRED_COLUMNS: tuple[str, ...] = (
    "study_role",
    "scientific_claim",
    "companion_table_id",
)

LEDGER_COLUMNS: list[str] = [
    "artifact_id",
    "artifact_type",
    "file",
    "filename",
    "formats",
    "kind",
    "caption_id",
    "title",
    "study_role",
    "scientific_claim",
    "companion_table_id",
    "status",
    "bundle_status",
    "level",
    "data_sources",
    "owner",
    "script",
    "date",
    "size_bytes",
    "sha256",
    "campaign_slug",
    "caption_fields",
    "notes",
]

VALID_STATUS: set[str] = {"draft", "final", "external", "PASS", "FAIL", "PENDING"}
VALID_KINDS: set[str] = {"figure", "table", "manuscript", "report", "datasource", "auxiliary"}
VALID_STUDY_ROLES: set[str] = {
    "main_text",
    "supporting_info",
    "methods_benchmark",
    "pre_publication_prediction",
    "educational_companion",
    "verification_report",
    "manuscript_starter",
}


class LedgerContractError(ValueError):
    """Raised when a figure_ledger.csv entry or file violates the R3 Narrative-First contract."""


def _norm_posix_rel(file: str | os.PathLike[str], root: Path | None = None) -> str:
    p = Path(file)
    if root is not None and p.is_absolute():
        try:
            p = p.resolve().relative_to(root.resolve())
        except ValueError:
            pass
    return p.as_posix().lstrip("/")


def _normalize_cell_preserving_pending(value: Any) -> str:
    """Serialize cell values while honestly preserving explicit PENDING and NaN tokens."""
    if value is None:
        return "PENDING"
    if isinstance(value, float):
        if math.isnan(value):
            return "NaN"
        return repr(value)
    text = str(value).strip()
    if text.upper() == "PENDING":
        return "PENDING"
    if text.lower() == "nan":
        return "NaN"
    return text


@contextmanager
def _file_lock(lock_path: Path, timeout_s: float = 15.0, stale_s: float = 60.0):
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    fd: int | None = None
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()} {time.time()}\n".encode())
            break
        except FileExistsError:
            try:
                age = time.time() - lock_path.stat().st_mtime
                if age > stale_s:
                    lock_path.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
            if time.time() - t0 > timeout_s:
                raise TimeoutError(f"Timed out waiting for ledger lock {lock_path}")
            time.sleep(0.05)
    try:
        yield
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


def assert_no_embedded_mpl_table(fig: Any) -> None:
    """Raise ValueError if a Matplotlib Figure contains any embedded `ax.table` (R2/R3)."""
    check_no_embedded_table(fig)


def check_no_ax_table_in_source(source: str, *, filename: str = "<memory>") -> list[str]:
    """AST-scan Python source code for forbidden Matplotlib `.table(...)` calls (R3)."""
    tree = ast.parse(source, filename=filename)
    findings: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "table":
            target_name = ""
            if isinstance(node.func.value, ast.Name):
                target_name = node.func.value.id.lower()
            elif isinstance(node.func.value, ast.Attribute):
                target_name = node.func.value.attr.lower()
            if target_name in {"ax", "axes", "plt"} or target_name.startswith("ax"):
                findings.append(
                    f"{filename}:{node.lineno}: prohibited embedded Matplotlib table call '{target_name}.table(...)' (R3)"
                )
    return findings


def validate_narrative_fields(
    *,
    kind: str,
    study_role: str,
    scientific_claim: str,
    companion_table_id: str,
    require_companion_for_figures: bool = True,
) -> None:
    """Validate mandatory R3 Narrative-First metadata on a ledger row."""
    role = study_role.strip()
    claim = scientific_claim.strip()
    comp_id = companion_table_id.strip()

    if not role:
        raise LedgerContractError("Narrative-First contract (R3): 'study_role' must be non-empty.")
    if role not in VALID_STUDY_ROLES:
        raise LedgerContractError(
            f"Invalid study_role {role!r}; valid roles: {sorted(VALID_STUDY_ROLES)}"
        )
    if not claim:
        raise LedgerContractError("Narrative-First contract (R3): 'scientific_claim' must be non-empty.")
    if require_companion_for_figures and kind == "figure" and not comp_id:
        raise LedgerContractError(
            "Narrative-First contract (R3): figure entries must specify 'companion_table_id' "
            "(use 'NONE' or 'PENDING' explicitly if no table exists yet)."
        )


def add_entry(
    file: str | os.PathLike[str],
    caption_id: str,
    *,
    ledger_path: str | Path,
    title: str,
    study_role: str,
    scientific_claim: str,
    companion_table_id: str,
    kind: str = "figure",
    artifact_id: str | None = None,
    artifact_type: str | None = None,
    data_sources: Iterable[str | os.PathLike[str]] = (),
    level: str = "",
    status: str = "final",
    bundle_status: BundleStatus | str = BundleStatus.AWAITING_HUMAN_VERIFICATION,
    owner: str = "SCRIBE-v1",
    script: str | os.PathLike[str] = "",
    campaign_slug: str = "",
    caption_fields: Mapping[str, Any] | None = None,
    formats: str = "pdf;png",
    notes: str = "",
    root_dir: str | Path | None = None,
    warn_missing_asset: bool = False,
) -> dict[str, str]:
    """Atomically upsert one Narrative-First row into `figure_ledger.csv` keyed on `file`."""
    if status not in VALID_STATUS:
        raise LedgerContractError(f"Invalid status {status!r}; must be one of {sorted(VALID_STATUS)}")
    if kind not in VALID_KINDS:
        raise LedgerContractError(f"Invalid kind {kind!r}; must be one of {sorted(VALID_KINDS)}")

    bstatus = (
        bundle_status.value
        if isinstance(bundle_status, BundleStatus)
        else BundleStatus(str(bundle_status)).value
    )
    validate_narrative_fields(
        kind=kind,
        study_role=study_role,
        scientific_claim=scientific_claim,
        companion_table_id=companion_table_id,
    )

    target_ledger = Path(ledger_path).resolve()
    base_dir = Path(root_dir).resolve() if root_dir is not None else target_ledger.parent
    raw_file = Path(file)
    rel_file = _norm_posix_rel(raw_file, base_dir)
    abs_asset = raw_file if raw_file.is_absolute() else (base_dir / rel_file)

    size_bytes = ""
    digest = ""
    if abs_asset.is_file():
        size_bytes = str(abs_asset.stat().st_size)
        digest = compute_file_sha256(abs_asset)
    elif warn_missing_asset:
        warnings.warn(f"Ledger asset file does not exist yet: {abs_asset}", RuntimeWarning, stacklevel=2)

    srcs_norm = [_norm_posix_rel(s, base_dir) for s in data_sources if str(s).strip()]
    script_norm = _norm_posix_rel(script, base_dir) if str(script).strip() else ""
    fields_json = json.dumps(dict(caption_fields or {}), ensure_ascii=False, sort_keys=True)
    today_iso = dt.date.today().isoformat()

    new_row: dict[str, str] = {
        "artifact_id": (artifact_id or Path(rel_file).stem).strip(),
        "artifact_type": (artifact_type or f"publication_{kind}").strip(),
        "file": rel_file,
        "filename": Path(rel_file).name,
        "formats": str(formats).strip(),
        "kind": str(kind).strip(),
        "caption_id": str(caption_id).strip(),
        "title": str(title).strip(),
        "study_role": study_role.strip(),
        "scientific_claim": scientific_claim.strip(),
        "companion_table_id": _normalize_cell_preserving_pending(companion_table_id),
        "status": str(status).strip(),
        "bundle_status": bstatus,
        "level": str(level).strip(),
        "data_sources": ";".join(srcs_norm),
        "owner": str(owner).strip(),
        "script": script_norm,
        "date": today_iso,
        "size_bytes": size_bytes if size_bytes else "PENDING",
        "sha256": digest if digest else "PENDING",
        "campaign_slug": str(campaign_slug).strip(),
        "caption_fields": fields_json,
        "notes": _normalize_cell_preserving_pending(notes) if notes else "",
    }

    lock_file = target_ledger.with_name(target_ledger.name + ".lock")
    with _file_lock(lock_file):
        existing_rows: list[dict[str, str]] = []
        if target_ledger.exists():
            with target_ledger.open("r", encoding="utf-8-sig", newline="") as fh:
                reader = csv.DictReader(fh)
                for row in reader:
                    norm_row = {col: str(row.get(col, "")) for col in LEDGER_COLUMNS}
                    norm_row["file"] = _norm_posix_rel(norm_row["file"], base_dir)
                    if norm_row["file"] != rel_file:
                        existing_rows.append(norm_row)
        existing_rows.append(new_row)
        write_atomic_ledger(target_ledger, existing_rows, enforce_narrative=False)

    return new_row


def write_atomic_ledger(
    ledger_path: str | Path,
    rows: list[Mapping[str, Any]],
    *,
    enforce_narrative: bool = True,
) -> Path:
    """Atomically write `figure_ledger.csv` (pure LF) preserving PENDING/NaN verbatim."""
    target = Path(ledger_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    normalized_rows: list[dict[str, str]] = []
    for idx, row in enumerate(rows, start=1):
        norm: dict[str, str] = {}
        for col in LEDGER_COLUMNS:
            raw = row.get(col, "")
            if raw is None:
                norm[col] = "PENDING"
            elif isinstance(raw, float) and math.isnan(raw):
                norm[col] = "NaN"
            else:
                norm[col] = str(raw)
        if enforce_narrative:
            try:
                validate_narrative_fields(
                    kind=norm["kind"] or "figure",
                    study_role=norm["study_role"],
                    scientific_claim=norm["scientific_claim"],
                    companion_table_id=norm["companion_table_id"],
                )
            except LedgerContractError as exc:
                raise LedgerContractError(f"Row {idx} ({norm.get('artifact_id', '?')}): {exc}") from exc
        normalized_rows.append(norm)

    tmp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=LEDGER_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(normalized_rows)
    os.replace(tmp, target)
    return target


def read_ledger(
    ledger_path: str | Path,
    *,
    kind: str | None = None,
) -> pd.DataFrame:
    """Read `figure_ledger.csv` as strings preserving `PENDING` and `NaN` tokens verbatim."""
    target = Path(ledger_path)
    if not target.exists():
        return pd.DataFrame(columns=LEDGER_COLUMNS)
    df = pd.read_csv(target, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    for col in LEDGER_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    df = df[LEDGER_COLUMNS]
    if kind is not None:
        df = df[df["kind"] == kind].reset_index(drop=True)
    return df


def get_entry(
    file: str | os.PathLike[str],
    *,
    ledger_path: str | Path,
    root_dir: str | Path | None = None,
) -> dict[str, str] | None:
    """Return one ledger row dict matching relative `file`, or None."""
    target = Path(ledger_path).resolve()
    base_dir = Path(root_dir).resolve() if root_dir is not None else target.parent
    rel_file = _norm_posix_rel(file, base_dir)
    df = read_ledger(target)
    if df.empty:
        return None
    hit = df[df["file"].map(lambda x: _norm_posix_rel(x, base_dir)) == rel_file]
    if hit.empty:
        return None
    return {col: str(hit[col].iat[0]) for col in LEDGER_COLUMNS}


def validate_ledger(
    ledger_path: str | Path,
    *,
    require_non_empty: bool = True,
) -> dict[str, Any]:
    """Audit `figure_ledger.csv` against R3 Narrative-First metadata and PENDING/NaN integrity."""
    target = Path(ledger_path)
    if not target.is_file():
        raise FileNotFoundError(f"figure_ledger.csv not found: {target}")
    with target.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    violations: list[str] = []
    missing_cols = [c for c in NARRATIVE_REQUIRED_COLUMNS if c not in fieldnames]
    if missing_cols:
        violations.append(f"Missing mandatory R3 Narrative-First column(s): {missing_cols}")

    if require_non_empty and not rows:
        violations.append("figure_ledger.csv contains 0 rows")

    pending_entries: list[str] = []
    for idx, row in enumerate(rows, start=1):
        art_id = (row.get("artifact_id") or row.get("file") or f"row_{idx}").strip()
        kind = (row.get("kind") or "figure").strip()
        try:
            validate_narrative_fields(
                kind=kind,
                study_role=row.get("study_role", ""),
                scientific_claim=row.get("scientific_claim", ""),
                companion_table_id=row.get("companion_table_id", ""),
            )
        except LedgerContractError as exc:
            violations.append(f"row {idx} ({art_id}): {exc}")

        if (row.get("status") or "").strip().upper() == "PENDING" or any(
            (row.get(c) or "").strip() in {"PENDING", "NaN"} for c in ("companion_table_id", "sha256", "notes")
        ):
            pending_entries.append(art_id)

    return {
        "ledger_path": str(target),
        "row_count": len(rows),
        "passed": len(violations) == 0,
        "violations": violations,
        "pending_entries": pending_entries,
    }


__all__ = [
    "LEDGER_COLUMNS",
    "NARRATIVE_REQUIRED_COLUMNS",
    "VALID_KINDS",
    "VALID_STATUS",
    "VALID_STUDY_ROLES",
    "LedgerContractError",
    "add_entry",
    "assert_no_embedded_mpl_table",
    "check_no_ax_table_in_source",
    "get_entry",
    "read_ledger",
    "validate_ledger",
    "validate_narrative_fields",
    "write_atomic_ledger",
]
