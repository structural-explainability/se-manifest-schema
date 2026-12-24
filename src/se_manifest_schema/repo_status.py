"""repo_status.py - Release status of every repository under a folder.

Reports what needs attention in each repository: versions that disagree,
releases not yet tagged, uncommitted files, commits not on GitHub, and failing
GitHub checks. Reads only. It never fetches, commits, or writes a file.
"""

from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import shutil
import subprocess

from se_manifest_schema.check_version import (
    find_version_problems,
    get_version_from_citation,
)

__all__ = ["RepoStatus", "find_repos", "read_repo_status", "run"]

EXIT_OK = 0
EXIT_ERROR = 1

SKIPPED_FOLDERS = {".git", ".lake", ".venv", "node_modules"}
MAX_DEPTH = 3
# WHY: Most of the time is spent waiting on GitHub, but too many requests at
# once are refused.
WORKERS = 8
TIMEOUT_SECONDS = 60

_TAG = re.compile(r"refs/tags/v(\d+)\.(\d+)\.(\d+)$")
_GITHUB = re.compile(r"github\.com[:/](?P<slug>[^/]+/[^/]+?)(?:\.git)?$")


@dataclass
class RepoStatus:
    """One repository, its version, and what needs attention."""

    path: Path
    version: str = "?"
    tag: str = "none"
    problems: list[str] = field(default_factory=list)

    def add(self, message: str, fix: str) -> None:
        """Record a problem and how to fix it."""
        self.problems.append(f"{message}\n  Fix: {fix}")


def _capture(args: list[str], cwd: Path) -> str | None:
    """Return a command's output, or None if it is missing or fails."""
    program = shutil.which(args[0])
    if program is None:
        return None
    try:
        result = subprocess.run(
            [program, *args[1:]],
            cwd=cwd,
            capture_output=True,
            check=False,
            encoding="utf-8",
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def find_repos(root: Path, depth: int = MAX_DEPTH) -> Iterable[Path]:
    """Yield each Git repository with a CITATION.cff at or below root."""
    if (root / ".git").exists():
        if (root / "CITATION.cff").is_file():
            yield root
        return
    if depth == 0:
        return
    for child in sorted(root.iterdir()):
        if child.is_dir() and child.name not in SKIPPED_FOLDERS:
            yield from find_repos(child, depth - 1)


def _check_versions(status: RepoStatus) -> None:
    """Record versions that disagree with CITATION.cff."""
    try:
        status.version = get_version_from_citation(status.path / "CITATION.cff")
        # WHY: Papers and data repositories have no Python project to compare.
        if not (status.path / "pyproject.toml").is_file():
            return
        problems = find_version_problems(status.path)
    except (FileNotFoundError, TypeError, ValueError) as exc:
        status.add(
            f"{status.path.as_posix()}: {exc}",
            "add the missing version, then run `uvx se-manifest-schema check-version`.",
        )
        return
    status.problems.extend(problem.render(status.path) for problem in problems)


def _check_local_changes(status: RepoStatus) -> None:
    """Record files that are not committed."""
    changes = _capture(["git", "status", "--porcelain"], status.path)
    if changes:
        count = len(changes.splitlines())
        status.add(
            f"{status.path.as_posix()}: {count} uncommitted file(s)",
            "review them with `git status`, then commit or discard them.",
        )


def _check_github(status: RepoStatus) -> None:
    """Record missing tags and commits that differ from GitHub."""
    path = status.path.as_posix()
    refs = _capture(["git", "ls-remote", "origin"], status.path)
    if refs is None:
        status.add(
            f"{path}: could not read origin on GitHub",
            "check the network and `git remote -v`.",
        )
        return

    tags = [
        tuple(int(part) for part in match.groups())
        for line in refs.splitlines()
        if (match := _TAG.search(line))
    ]
    if tags:
        status.tag = "v" + ".".join(str(part) for part in max(tags))
    if status.version != "?" and f"v{status.version.removeprefix('v')}" != status.tag:
        latest = "nothing is tagged" if not tags else f"the latest tag is {status.tag}"
        status.add(
            f"{path}/CITATION.cff: version is {status.version}, but {latest}",
            f"finish the release steps in {path}/CHANGELOG.md, "
            "or correct the version in CITATION.cff.",
        )

    branch = _capture(["git", "branch", "--show-current"], status.path)
    head = _capture(["git", "rev-parse", "HEAD"], status.path)
    remote = next(
        (
            line.split()[0]
            for line in refs.splitlines()
            if line.endswith(f"\trefs/heads/{branch}")
        ),
        None,
    )
    if head and remote != head:
        status.add(
            f"{path}: branch {branch} does not match GitHub",
            "run `git fetch` and `git status`, then pull or push.",
        )


def _check_workflows(status: RepoStatus) -> None:
    """Record workflows whose latest finished run on main failed."""
    remote = _capture(["git", "remote", "get-url", "origin"], status.path) or ""
    match = _GITHUB.search(remote)
    if match is None:
        return
    fields = "workflowName,status,conclusion,url"
    output = _capture(
        ["gh", "run", "list", "-R", match["slug"], "-b", "main", "-L", "30"]
        + ["--json", fields],
        status.path,
    )
    if output is None:
        status.add(
            f"{status.path.as_posix()}: could not read GitHub checks",
            "install the GitHub CLI and run `gh auth status`.",
        )
        return

    seen: set[str] = set()
    for run_info in json.loads(output):
        name = run_info["workflowName"]
        if run_info["status"] != "completed" or name in seen:
            continue
        seen.add(name)
        if run_info["conclusion"] == "failure":
            status.add(
                f"{status.path.as_posix()}: GitHub check failed: {name}",
                f"read the log at {run_info['url']}",
            )


def read_repo_status(path: Path) -> RepoStatus:
    """Return the release status of one repository."""
    status = RepoStatus(path)
    _check_versions(status)
    _check_local_changes(status)
    _check_github(status)
    _check_workflows(status)
    return status


def run(*, root: Path | None = None) -> int:
    """Print the release status of every repository under a folder.

    Args:
        root: Folder to search. Defaults to the current directory.

    Returns:
        0 when the report was made, 1 if no repositories were found.
    """
    base = (root if root is not None else Path()).resolve()
    repos = list(find_repos(base)) if base.is_dir() else []
    if not repos:
        print(f"ERROR: no Git repositories with a CITATION.cff under {base}")
        return EXIT_ERROR

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        statuses = list(pool.map(read_repo_status, repos))

    attention = [status for status in statuses if status.problems]
    for status in attention:
        print(f"== {status.path.name} (version {status.version}, tag {status.tag})")
        for problem in status.problems:
            print(problem)
        print()

    print(f"[repo-status] {len(repos)} repositories, {len(attention)} need attention")
    return EXIT_OK
