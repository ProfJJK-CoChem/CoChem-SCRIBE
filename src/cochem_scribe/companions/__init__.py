"""Deterministic educational companions for CoChem-SCRIBE v1.0 (zero LLM)."""

from __future__ import annotations

from .presentation_guide import generate_presentation_guide
from .provenance_ledger import PHYSICAL_CONSTANTS, generate_provenance_ledger

__all__ = [
    "PHYSICAL_CONSTANTS",
    "generate_presentation_guide",
    "generate_provenance_ledger",
]
