"""Method-driven BibTeX citation delegation to `CoChem-BASE` (single source of truth).

Delegates directly to `cochem_base.formatters.scribe_citation_api`
(`get_citations_for_tokens` and `render_bibtex_for_methods`), failing closed with
a clear `ImportError` if `cochem_base` is unavailable rather than falling back to
a duplicated local catalog.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

_BIBTEX_KEY_RE = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,")


def _import_base_citation_api() -> tuple[Any, Any]:
    """Import CoChem-BASE's canonical SCRIBE citation API or fail closed."""
    try:
        from cochem_base.formatters.scribe_citation_api import (
            get_citations_for_tokens,
            render_bibtex_for_methods,
        )
    except ImportError as exc:
        raise ImportError(
            "CoChem-SCRIBE requires CoChem-BASE (`cochem_base.formatters.scribe_citation_api`) "
            "as the single source of truth for citations. Install CoChem-BASE or add its `src/` "
            "directory to PYTHONPATH."
        ) from exc
    return get_citations_for_tokens, render_bibtex_for_methods


def extract_bibtex_keys(bibtex_text: str) -> list[str]:
    """Return ordered unique BibTeX citation keys present in `bibtex_text`."""
    seen: set[str] = set()
    keys: list[str] = []
    for m in _BIBTEX_KEY_RE.finditer(bibtex_text):
        key = m.group(1).strip()
        if key and key not in seen:
            seen.add(key)
            keys.append(key)
    return keys


def _render_summary_markdown(entries: list[Any], bib_text: str) -> str:
    lines: list[str] = [
        "# CoChem-SCRIBE Scientific Citations Summary",
        "",
        "Resolved deterministically from the authoritative CoChem-BASE citation catalog:",
        "",
        "| Component | Category | Description | Primary Reference / DOI |",
        "|---|---|---|---|",
    ]
    for entry in entries:
        doi = getattr(entry, "doi", None)
        url = getattr(entry, "url", None)
        doi_link = (
            f"[{doi}](https://doi.org/{doi})"
            if doi
            else (f"[Link]({url})" if url else "N/A")
        )
        lines.append(
            f"| **{entry.name}** | {entry.category} | {entry.description} | {doi_link} |"
        )
    lines.extend(["", "## BibTeX Records", "```bibtex", bib_text.strip(), "```", ""])
    return "\n".join(lines)


def generate_citations_bundle(
    method_tokens: Iterable[str],
    out_dir: str | Path,
    *,
    bib_filename: str = "cochem_citations.bib",
    write_summary_md: bool = True,
) -> dict[str, Any]:
    """Generate `cochem_citations.bib` delegating strictly to `CoChem-BASE`."""
    get_citations_for_tokens, render_bibtex_for_methods = _import_base_citation_api()

    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    bib_path = out_root / bib_filename
    tokens = [str(t).strip() for t in method_tokens if str(t).strip()]

    entries = list(get_citations_for_tokens(tokens))
    tracked_ids = [str(e.engine_id) for e in entries]
    unmatched = [tok for tok in tokens if not get_citations_for_tokens([tok])]

    bib_text = str(render_bibtex_for_methods(tokens, include_header=True))
    bib_text = bib_text.replace("\r\n", "\n").replace("\r", "\n")

    tmp_bib = bib_path.with_suffix(".bib.tmp")
    tmp_bib.write_text(bib_text, encoding="utf-8", newline="\n")
    os.replace(tmp_bib, bib_path)

    summary_path: Path | None = None
    if write_summary_md:
        summary_path = out_root / "references_summary.md"
        md_text = _render_summary_markdown(entries, bib_text).replace("\r\n", "\n").replace("\r", "\n")
        tmp_md = summary_path.with_suffix(".md.tmp")
        tmp_md.write_text(md_text, encoding="utf-8", newline="\n")
        os.replace(tmp_md, summary_path)

    cite_keys = extract_bibtex_keys(bib_text)
    return {
        "schema_version": "cochem-scribe-citations/1.1",
        "backend": "cochem_base.formatters.scribe_citation_api",
        "bib_path": str(bib_path),
        "summary_md_path": str(summary_path) if summary_path is not None else None,
        "tracked_ids": tracked_ids,
        "cite_keys": cite_keys,
        "entry_count": len(cite_keys),
        "unmatched_tokens": unmatched,
    }


__all__ = [
    "extract_bibtex_keys",
    "generate_citations_bundle",
]
