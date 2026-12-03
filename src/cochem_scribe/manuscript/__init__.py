"""CoChem-SCRIBE v1.0 deterministic manuscript starters & `CoChem-BASE` citation delegation (R11)."""

from __future__ import annotations

from .citations import FallbackCitation, extract_bibtex_keys, generate_citations_bundle
from .starters import (
    EXPERIMENTAL_PLACEHOLDER,
    INTERPRETATION_PLACEHOLDER,
    build_manuscript_starters,
    generate_experimental_starter,
    generate_methods_starter,
    generate_results_starter,
)

__all__ = [
    "EXPERIMENTAL_PLACEHOLDER",
    "INTERPRETATION_PLACEHOLDER",
    "FallbackCitation",
    "build_manuscript_starters",
    "extract_bibtex_keys",
    "generate_citations_bundle",
    "generate_experimental_starter",
    "generate_methods_starter",
    "generate_results_starter",
]
