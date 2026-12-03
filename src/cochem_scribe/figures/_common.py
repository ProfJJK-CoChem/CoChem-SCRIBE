"""Shared helpers for CoChem-SCRIBE v1.0 modular figure archetypes.

Provides:
  - Dynamic loading of ``cochem_scribe.style.pubstyle`` (with standalone
    ``pubstyle`` PYTHONPATH fallback; zero hardcoded local Drive paths).
  - Explicit ``BundleState`` enum & validator (``AWAITING_HUMAN_VERIFICATION``,
    ``VERIFIED_FOR_PI_SIGNOFF``, ``PUBLICATION_READY``).
  - Atomic JSON/manifest stamping with SHA-256 checksums and non-mockup
    bundle-state metadata.
  - Lightweight verification-report records compatible with
    ``cochem_scribe.ledger.cochem_scribe_verifier``.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Mapping, Sequence


class BundleState(str, Enum):
    """Explicit verification lifecycle state for SCRIBE publication bundles."""

    AWAITING_HUMAN_VERIFICATION = "AWAITING_HUMAN_VERIFICATION"
    VERIFIED_FOR_PI_SIGNOFF = "VERIFIED_FOR_PI_SIGNOFF"
    PUBLICATION_READY = "PUBLICATION_READY"


VALID_BUNDLE_STATES: frozenset[str] = frozenset(s.value for s in BundleState)

# Phrases prohibited in publication-grade panel subtitles per W2-AUDIT
FORBIDDEN_INTERNAL_SPEC_PHRASES: tuple[str, ...] = (
    "Corner Callouts",
    "Unified Interaction Colors",
    "TODO",
    "DRAFT",
)


def normalize_bundle_state(bundle_state: str | BundleState | None) -> str:
    """Validate and normalize a bundle_state value."""
    if bundle_state is None:
        return BundleState.AWAITING_HUMAN_VERIFICATION.value
    if isinstance(bundle_state, BundleState):
        return bundle_state.value
    text = str(bundle_state).strip().upper()
    if text not in VALID_BUNDLE_STATES:
        raise ValueError(
            f"Invalid bundle_state={bundle_state!r}; expected one of {sorted(VALID_BUNDLE_STATES)}"
        )
    return text


def load_pubstyle() -> Any:
    """Import canonical ``cochem_scribe.style.pubstyle`` (or ``pubstyle`` on PYTHONPATH).

    Zero hardcoded Windows Drive paths per CONTRA-01.
    """
    try:
        from cochem_scribe.style import pubstyle as ps  # type: ignore[import-not-found]

        return ps
    except ImportError:
        import pubstyle as ps  # type: ignore[import-not-found]

        return ps


class _LazyPubstyle:
    """Lazy attribute proxy deferring ``pubstyle`` import until first render call."""

    def __getattr__(self, name: str) -> Any:
        return getattr(load_pubstyle(), name)


pubstyle: Any = _LazyPubstyle()


def sha256_file(path: Path) -> str:
    """Return lowercase hex SHA-256 digest of ``path``."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(payload: bytes) -> str:
    """Return lowercase hex SHA-256 digest of ``payload``."""
    return hashlib.sha256(payload).hexdigest()


def atomic_write_json(path: Path, payload: Mapping[str, Any]) -> Path:
    """Atomically write UTF-8 LF JSON (CR=0) to ``path``."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp_", suffix=".json")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    return target


def atomic_write_text(path: Path, text: str) -> Path:
    """Atomically write UTF-8 LF text (CR=0) to ``path``."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp_", suffix=".txt")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(normalized)
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    return target


def stamp_bundle_footer(fig: Any, bundle_state: str | BundleState, archetype_id: str) -> str:
    """Attach a clean, non-mockup bundle-state provenance footer to a figure if requested.

    Never emits synthetic layout mockup banners. For ``PUBLICATION_READY`` bundles,
    no draft footer text is stamped onto the journal canvas (metadata lives strictly
    in the sidecar JSON manifest). For ``AWAITING_HUMAN_VERIFICATION`` or
    ``VERIFIED_FOR_PI_SIGNOFF``, stamps a subtle 5.5 pt bottom-right status tag.
    """
    state = normalize_bundle_state(bundle_state)
    if state != BundleState.PUBLICATION_READY.value:
        fig.text(
            0.992,
            0.004,
            f"CoChem-SCRIBE v1.0 | {archetype_id} | {state}",
            ha="right",
            va="bottom",
            fontsize=5.2,
            color="#64748B",
        )
    return state


def write_figure_manifest(
    out_dir: Path,
    *,
    archetype_id: str,
    pathway_id: str,
    companion_table_id: str | None,
    png_path: Path | None,
    pdf_path: Path | None,
    datasource_path: Path | None = None,
    bundle_state: str | BundleState = BundleState.AWAITING_HUMAN_VERIFICATION,
    extra: Mapping[str, Any] | None = None,
) -> Path:
    """Write a canonical ``<archetype_id>_manifest.json`` sidecar with SHA-256 & bundle_state."""
    state = normalize_bundle_state(bundle_state)
    artifacts: dict[str, dict[str, Any]] = {}
    for key, p in (("png", png_path), ("pdf", pdf_path), ("datasource", datasource_path)):
        if p is not None and Path(p).is_file():
            pp = Path(p)
            artifacts[key] = {
                "filename": pp.name,
                "bytes": pp.stat().st_size,
                "sha256": sha256_file(pp),
            }

    manifest: dict[str, Any] = {
        "schema": "cochem-scribe-figure-manifest/1.0",
        "archetype_id": archetype_id,
        "pathway_id": pathway_id,
        "companion_table_id": companion_table_id,
        "bundle_state": state,
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "artifacts": artifacts,
    }
    if extra:
        manifest.update(dict(extra))

    manifest_path = Path(out_dir) / f"{archetype_id.lower()}_manifest.json"
    return atomic_write_json(manifest_path, manifest)


# ---------------------------------------------------------------------------
# Lightweight Verification Report Helpers (compatible with W1-T03 ledger verifier)
# ---------------------------------------------------------------------------


@dataclass
class GateResult:
    gate_id: str
    passed: bool
    detail: str
    target: str = ""


@dataclass
class FileVerificationResult:
    file_path: str
    file_type: str
    sha256: str
    passed: bool
    gates: list[GateResult] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


def build_verification_report(
    campaign_slug: str,
    results: Sequence[FileVerificationResult],
) -> dict[str, Any]:
    """Build a canonical verification report matching ``cochem_scribe_verifier`` schema."""
    gates_total = sum(len(r.gates) for r in results)
    gates_passed = sum(sum(1 for g in r.gates if g.passed) for r in results)
    overall_passed = all(r.passed for r in results) and gates_passed == gates_total
    return {
        "schema": "cochem-scribe-verification-report/1.0",
        "campaign_slug": campaign_slug,
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overall_passed": overall_passed,
        "overall_status": "PASS" if overall_passed else "FAIL",
        "summary": {
            "files_checked": len(results),
            "gates_passed": gates_passed,
            "gates_total": gates_total,
        },
        "files": [
            {
                "file_path": r.file_path,
                "file_type": r.file_type,
                "sha256": r.sha256,
                "passed": r.passed,
                "gates": [asdict(g) for g in r.gates],
                "metadata": r.metadata,
            }
            for r in results
        ],
    }
