"""CoChem-SCRIBE v1.0 modular 4-layer publication figure archetypes (R1, R5–R10)."""

from __future__ import annotations

from ._common import (
    VALID_BUNDLE_STATES,
    BundleState,
    load_pubstyle,
    normalize_bundle_state,
    stamp_bundle_footer,
    write_figure_manifest,
)
from .ftmw.case_studies import assert_f_geom_retired, detect_ftmw_case_studies
from .registry import (
    FIGURE_ARCHETYPES,
    RETIRED_ARCHETYPES,
    FigureArchetype,
    get_archetype,
    list_archetypes,
)

__all__ = [
    "BundleState",
    "FIGURE_ARCHETYPES",
    "FigureArchetype",
    "RETIRED_ARCHETYPES",
    "VALID_BUNDLE_STATES",
    "assert_f_geom_retired",
    "detect_ftmw_case_studies",
    "get_archetype",
    "list_archetypes",
    "load_pubstyle",
    "normalize_bundle_state",
    "stamp_bundle_footer",
    "write_figure_manifest",
]
