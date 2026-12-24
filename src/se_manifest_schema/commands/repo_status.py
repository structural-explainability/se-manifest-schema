"""src/se_manifest_schema/commands/repo_status.py.

Report the release status of every repository under a folder.
"""

from pathlib import Path

from se_manifest_schema.repo_status import run as repo_status_run

__all__ = ["run"]


def run(*, root: Path | None = None) -> int:
    """Print what needs attention in each repository. Writes nothing.

    Args:
        root: Folder to search. Defaults to the current directory.

    Returns:
        0 when the report was made, 1 if no repositories were found.
    """
    return repo_status_run(root=root)
