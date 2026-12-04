"""`cochem-publication-package/1` manifest contract, byte-span provenance, and BundleStatus enum."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

PUBLICATION_PACKAGE_SCHEMA = "cochem-publication-package/1"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class BundleStatus(str, Enum):
    """Lifecycle status of a CoChem-SCRIBE publication bundle prior to and after audit."""

    AWAITING_HUMAN_VERIFICATION = "AWAITING_HUMAN_VERIFICATION"
    VERIFIED_FOR_PI_SIGNOFF = "VERIFIED_FOR_PI_SIGNOFF"
    PUBLICATION_READY = "PUBLICATION_READY"
    DRAFT_PENDING_DATA = "DRAFT_PENDING_DATA"


# Canonical unified alias so figure modules and package manifests share one Enum
BundleState = BundleStatus


class ByteSpanProvenance(BaseModel):
    """Exact UTF-8 byte-span and line-span provenance binding an extracted value to a raw calculation log."""

    model_config = ConfigDict(extra="forbid")

    source_file: str = Field(..., min_length=1)
    source_sha256: str = Field(..., pattern=r"^[0-9a-f]{64}$")
    byte_start: int = Field(..., ge=0)
    byte_end: int = Field(..., ge=0)
    line_start: int = Field(..., ge=1)
    line_end: int = Field(..., ge=1)
    regex_pattern: str = Field(..., min_length=1)
    matched_text: str
    extracted_value: str | float | int | None = None
    unit: str = ""
    target_artifact: str = ""
    target_cell: str = ""

    @field_validator("byte_end")
    @classmethod
    def _validate_byte_range(cls, v: int, info: Any) -> int:
        start = info.data.get("byte_start", 0)
        if v < start:
            raise ValueError(f"byte_end ({v}) must be >= byte_start ({start})")
        return v

    @field_validator("line_end")
    @classmethod
    def _validate_line_range(cls, v: int, info: Any) -> int:
        start = info.data.get("line_start", 1)
        if v < start:
            raise ValueError(f"line_end ({v}) must be >= line_start ({start})")
        return v


class PublicationArtifactEntry(BaseModel):
    """Single verified deliverable recorded in `cochem-publication-package/1`."""

    model_config = ConfigDict(extra="allow")

    artifact_id: str = Field(..., min_length=1)
    artifact_type: str = Field(..., min_length=1)
    filename: str = Field(..., min_length=1)
    status: str = Field(..., min_length=1)
    size_bytes: int = Field(..., ge=0)
    sha256: str = Field(..., pattern=r"^[0-9a-f]{64}$")
    campaign_slug: str = Field(..., min_length=1)
    study_role: str = ""
    scientific_claim: str = ""
    companion_table_id: str = ""


class PublicationPackageManifest(BaseModel):
    """Canonical `cochem-publication-package/1` manifest consumed by CoChem-ORACLE v1.0."""

    model_config = ConfigDict(extra="allow")

    schema_id: str = Field(default=PUBLICATION_PACKAGE_SCHEMA, alias="schema")
    campaign_slug: str = Field(..., min_length=1)
    pathway: str = Field(default="vdw_topos", min_length=1)
    bundle_status: BundleStatus = Field(default=BundleStatus.AWAITING_HUMAN_VERIFICATION)
    generated_utc: str = Field(
        default_factory=lambda: dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    overall_status: str = Field(default="PASS")
    overall_passed: bool = Field(default=True)
    stages: list[dict[str, Any]] = Field(default_factory=list)
    verification_summary: dict[str, Any] = Field(default_factory=dict)
    figure_ledger: dict[str, Any] = Field(default_factory=dict)
    artifacts: list[PublicationArtifactEntry] = Field(default_factory=list)
    provenance_spans: list[ByteSpanProvenance] = Field(default_factory=list)

    @field_validator("schema_id")
    @classmethod
    def _check_schema(cls, v: str) -> str:
        if v != PUBLICATION_PACKAGE_SCHEMA:
            raise ValueError(f"Expected schema {PUBLICATION_PACKAGE_SCHEMA!r}, got {v!r}")
        return v

    def to_manifest_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json", by_alias=True)


def compute_file_sha256(path: str | Path) -> str:
    """Compute lowercase hexadecimal SHA-256 digest of a file."""
    p = Path(path)
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_byte_span_provenance(
    source_path: str | Path,
    regex_pattern: str,
    *,
    occurrence: int = -1,
    group: int = 1,
    unit: str = "",
    target_artifact: str = "",
    target_cell: str = "",
    relative_to: str | Path | None = None,
) -> ByteSpanProvenance:
    """Extract an exact UTF-8 byte-span provenance record from a raw log or CSV file.

    `occurrence=-1` selects the final match (standard for converged energies/constants);
    `occurrence=0` selects the first match.
    """
    p = Path(source_path)
    raw_bytes = p.read_bytes()
    digest = hashlib.sha256(raw_bytes).hexdigest()
    text = raw_bytes.decode("utf-8", errors="replace")

    matches = list(re.finditer(regex_pattern, text, re.MULTILINE))
    if not matches:
        raise ValueError(f"Pattern {regex_pattern!r} not found in {p}")
    match = matches[occurrence]

    char_start, char_end = match.span()
    byte_start = len(text[:char_start].encode("utf-8"))
    byte_end = byte_start + len(text[char_start:char_end].encode("utf-8"))
    line_start = text.count("\n", 0, char_start) + 1
    line_end = text.count("\n", 0, char_end) + 1

    if group > 0 and match.lastindex is not None and group <= match.lastindex:
        extracted: str | float | int | None = match.group(group)
    else:
        extracted = match.group(0)

    if relative_to is not None:
        try:
            display_source = p.resolve().relative_to(Path(relative_to).resolve()).as_posix()
        except ValueError:
            display_source = p.name
    else:
        display_source = p.name

    return ByteSpanProvenance(
        source_file=display_source,
        source_sha256=digest,
        byte_start=byte_start,
        byte_end=byte_end,
        line_start=line_start,
        line_end=line_end,
        regex_pattern=regex_pattern,
        matched_text=match.group(0),
        extracted_value=extracted,
        unit=unit,
        target_artifact=target_artifact,
        target_cell=target_cell,
    )


def verify_byte_span_provenance(
    span: ByteSpanProvenance,
    source_path: str | Path,
) -> bool:
    """Re-read raw bytes from `source_path` and verify SHA-256 and exact byte slice match."""
    p = Path(source_path)
    raw_bytes = p.read_bytes()
    if hashlib.sha256(raw_bytes).hexdigest() != span.source_sha256:
        return False
    sliced = raw_bytes[span.byte_start : span.byte_end].decode("utf-8", errors="replace")
    return sliced == span.matched_text


def write_publication_manifest(
    manifest: PublicationPackageManifest | dict[str, Any],
    out_path: str | Path,
) -> Path:
    """Validate and atomically write a `cochem-publication-package/1` JSON manifest (pure LF)."""
    model = (
        manifest
        if isinstance(manifest, PublicationPackageManifest)
        else PublicationPackageManifest.model_validate(manifest)
    )
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(json.dumps(model.to_manifest_dict(), indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, target)
    return target


def load_publication_manifest(path: str | Path) -> PublicationPackageManifest:
    """Load and validate a `cochem-publication-package/1` JSON manifest."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return PublicationPackageManifest.model_validate(data)


__all__ = [
    "PUBLICATION_PACKAGE_SCHEMA",
    "BundleState",
    "BundleStatus",
    "ByteSpanProvenance",
    "PublicationArtifactEntry",
    "PublicationPackageManifest",
    "compute_file_sha256",
    "extract_byte_span_provenance",
    "load_publication_manifest",
    "verify_byte_span_provenance",
    "write_publication_manifest",
]
