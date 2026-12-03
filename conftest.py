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
        first_line = git_marker.read_text(encoding="utf-8", errors="ignore").splitlines()[0].strip()
        if first_line.lower().startswith("gitdir:"):
            gitdir = Path(first_line.split(":", 1)[1].strip())
            if not gitdir.is_absolute():
                gitdir = (repo_root / gitdir).resolve()
            for ancestor in gitdir.parents:
                if (ancestor / "CoChem-BASE").is_dir():
                    return ancestor
    return repo_root.parent


ECOSYSTEM_ROOT = _resolve_ecosystem_root(REPO_ROOT)

paths_to_add = [
    str(SRC_ROOT),
    str(REPO_ROOT),
    str(ECOSYSTEM_ROOT / "CoChem-BASE" / "src"),
    str(ECOSYSTEM_ROOT / "CoChem-BASE"),
    str(ECOSYSTEM_ROOT),
]

for p in paths_to_add:
    if p not in sys.path:
        sys.path.insert(0, p)
