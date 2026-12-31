from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
SRC_ROOT = REPO_ROOT / "src"


def _resolve_ecosystem_root(repo_root: Path) -> Path:
    """Resolve the parent CoChem ecosystem directory for both normal clones and git worktrees."""
    if (repo_root.parent / "CoChem-BASE").is_dir():
        return repo_root.parent
    git_marker = repo_root / ".git"
    if git_marker.is_file():
        first_line = (
            git_marker.read_text(encoding="utf-8", errors="ignore").splitlines()[0].strip()
        )
        if first_line.lower().startswith("gitdir:"):
            gitdir = Path(first_line.split(":", 1)[1].strip())
            if not gitdir.is_absolute():
                gitdir = (repo_root / gitdir).resolve()
            for ancestor in gitdir.parents:
                if (ancestor / "CoChem-BASE").is_dir():
                    return ancestor
    return repo_root.parent


# Ensure this checkout's SCRIBE src is importable without shadowing PYTHONPATH CoChem-BASE
for local_path in (str(SRC_ROOT), str(REPO_ROOT)):
    if local_path not in sys.path:
        sys.path.insert(0, local_path)

# Respect PYTHONPATH or already-installed cochem_base BEFORE appending ecosystem fallbacks
if importlib.util.find_spec("cochem_base") is None:
    ECOSYSTEM_ROOT = _resolve_ecosystem_root(REPO_ROOT)
    fallback_paths = (
        str(ECOSYSTEM_ROOT / "CoChem-BASE" / "src"),
        str(ECOSYSTEM_ROOT / "CoChem-BASE"),
        str(ECOSYSTEM_ROOT),
    )
    for p in fallback_paths:
        if p not in sys.path and Path(p).is_dir():
            sys.path.append(p)
