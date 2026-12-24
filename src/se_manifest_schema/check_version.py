"""check_version.py - Version consistency check.

CITATION.cff is the version source of truth, updated manually before release.
This module CHECKS that other version expressions agree with it. It never
writes any file.

Checked for agreement with CITATION.cff:
  - pyproject.toml [project] version, when it is written in the file
  - pyproject.toml fallback-version, when the version comes from the git tag
  - lakefile.toml version, when the repository has one
  - the current git tag (only when require_tag=True)

Each problem names the file and line, and says how to fix it.
"""

from dataclasses import dataclass
import os
from pathlib import Path
import re
import tomllib

from se_manifest_schema.load import get_git_tag

__all__ = [
    "VersionProblem",
    "find_version_problems",
    "get_current_tag",
    "get_fallback_version",
    "get_lakefile_version",
    "get_pyproject_versions",
    "get_version_from_citation",
    "line_of",
    "run",
]

EXIT_OK = 0
EXIT_MISMATCH = 1

CITATION = "CITATION.cff"
LAKEFILE = "lakefile.toml"
PYPROJECT = "pyproject.toml"

# WHY: CITATION.cff is YAML, but only one flat top-level scalar is needed
# (`version:`). Reading that single line with the stdlib keeps this repo at
# zero runtime dependencies; a full YAML parser is not warranted for one field.
# OBS: CITATION.cff is this repo's own file with a known shape, so a constrained
# line read is safe here even though hand-parsing arbitrary YAML would not be.
_CFF_VERSION_LINE = re.compile(
    r"""^\s*version\s*:\s*["']?(?P<version>[^"'\s#]+)["']?\s*(?:#.*)?$"""
)

_FIELD_LINES = {
    "version": re.compile(r"^\s*version\s*="),
    "fallback-version": re.compile(r"^\s*(?:version\.)?fallback-version\s*="),
}


@dataclass(frozen=True)
class VersionProblem:
    """One version that disagrees, where it is, and how to fix it."""

    file: str
    line: int
    message: str
    fix: str

    def render(self, root: Path | None = None) -> str:
        """Return the problem and its fix, starting with a clickable file:line."""
        path = self.file if root is None else (root / self.file).as_posix()
        return f"{path}:{self.line}: {self.message}\n  Fix: {self.fix}"


def line_of(path: Path, pattern: re.Pattern[str]) -> int:
    """Return the 1-based number of the first matching line, or 1 if none match."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return next((n for n, text in enumerate(lines, 1) if pattern.match(text)), 1)


def get_current_tag() -> str:
    """Return the tag GitHub is releasing, or the tag on the current commit."""
    # WHY: A commit can carry two tags. The release must check the one pushed.
    if os.environ.get("GITHUB_REF_TYPE") == "tag":
        return os.environ["GITHUB_REF_NAME"]
    return get_git_tag()


def get_fallback_version(path: Path | None = None) -> str:
    """Read fallback-version from pyproject.toml [tool.hatch.version].

    Args:
        path: Path to pyproject.toml. Defaults to ./pyproject.toml.

    Returns:
        The declared fallback-version string.

    Raises:
        FileNotFoundError: If pyproject.toml does not exist.
        TypeError: If fallback-version is missing or not a string.
    """
    target = path if path is not None else Path(PYPROJECT)
    if not target.is_file():
        raise FileNotFoundError("pyproject.toml not found")

    data = tomllib.loads(target.read_text(encoding="utf-8"))
    version = (
        data.get("tool", {}).get("hatch", {}).get("version", {}).get("fallback-version")
    )
    if not isinstance(version, str):
        raise TypeError(
            "pyproject.toml missing [project] version or "
            "[tool.hatch.version] fallback-version"
        )
    return version


def get_lakefile_version(path: Path | None = None) -> str | None:
    """Read the package version from lakefile.toml, or None if there is none."""
    target = path if path is not None else Path(LAKEFILE)
    if not target.is_file():
        return None
    version = tomllib.loads(target.read_text(encoding="utf-8")).get("version")
    return version if isinstance(version, str) else None


def get_pyproject_versions(path: Path | None = None) -> dict[str, str]:
    """Read every version declared in pyproject.toml.

    A repository either writes [project] version in the file or takes its
    version from the git tag, with fallback-version as the backup.

    Args:
        path: Path to pyproject.toml. Defaults to ./pyproject.toml.

    Returns:
        Each declared version, keyed by its field name.

    Raises:
        FileNotFoundError: If pyproject.toml does not exist.
        TypeError: If neither version is declared.
    """
    target = path if path is not None else Path(PYPROJECT)
    if not target.is_file():
        raise FileNotFoundError("pyproject.toml not found")

    data = tomllib.loads(target.read_text(encoding="utf-8"))
    static = data.get("project", {}).get("version")
    if not isinstance(static, str):
        return {"fallback-version": get_fallback_version(path)}

    versions = {"version": static}
    # WHY: A leftover fallback-version can disagree with the written version.
    if "fallback-version" in data.get("tool", {}).get("hatch", {}).get("version", {}):
        versions["fallback-version"] = get_fallback_version(path)
    return versions


def get_version_from_citation(path: Path | None = None) -> str:
    """Read the canonical version from CITATION.cff.

    Args:
        path: Path to CITATION.cff. Defaults to ./CITATION.cff.

    Returns:
        The declared version string.

    Raises:
        FileNotFoundError: If CITATION.cff does not exist.
        ValueError: If no top-level version field is found.
    """
    target = path if path is not None else Path(CITATION)
    if not target.is_file():
        raise FileNotFoundError("CITATION.cff not found")

    for line in target.read_text(encoding="utf-8").splitlines():
        match = _CFF_VERSION_LINE.match(line)
        if match is not None:
            return match.group("version")

    raise ValueError("CITATION.cff missing a top-level 'version' field")


def find_version_problems(root: Path | None = None) -> list[VersionProblem]:
    """Compare every version written in the repository with CITATION.cff.

    Args:
        root: Repository root. Defaults to the current directory.

    Returns:
        One problem for each version that disagrees.
    """
    base = root if root is not None else Path()
    citation = base / CITATION
    canonical = get_version_from_citation(citation)
    citation_line = line_of(citation, _CFF_VERSION_LINE)
    source = f"{CITATION}:{citation_line}"
    # WHY: Only the git tag starts with "v". Report that once, at its source,
    # instead of asking for the "v" to be copied into the other files.
    plain = canonical.removeprefix("v")
    prefix_problems = (
        [
            VersionProblem(
                file=CITATION,
                line=citation_line,
                message=f'version is {canonical}, but only git tags start with "v".',
                fix=f'set version to "{plain}" in {CITATION}.',
            )
        ]
        if plain != canonical
        else []
    )

    declared = [
        (PYPROJECT, field, version)
        for field, version in get_pyproject_versions(base / PYPROJECT).items()
    ]
    if (lake_version := get_lakefile_version(base / LAKEFILE)) is not None:
        declared.append((LAKEFILE, "version", lake_version))

    return prefix_problems + [
        VersionProblem(
            file=file,
            line=line_of(base / file, _FIELD_LINES[field]),
            message=f"{field} is {version}, but {source} says {plain}.",
            fix=f'set {field} to "{plain}" in {file}. '
            f"If {version} is the right version, update {CITATION} instead.",
        )
        for file, field, version in declared
        if version != plain
    ]


def _find_tag_problem() -> VersionProblem | None:
    """Compare the release tag with CITATION.cff."""
    canonical = get_version_from_citation()
    tag = get_current_tag()
    if tag.removeprefix("v") == canonical:
        return None
    return VersionProblem(
        file=CITATION,
        line=line_of(Path(CITATION), _CFF_VERSION_LINE),
        message=f"version is {canonical}, but the git tag is {tag}.",
        fix="check that you tagged the right repository, then delete the tag with "
        f"`git tag -d {tag}` and `git push origin :refs/tags/{tag}`. "
        f"The tag that matches is v{canonical}.",
    )


def run(*, require_tag: bool = False) -> int:
    """Check that all version expressions agree with CITATION.cff.

    Compares CITATION.cff against the versions in pyproject.toml and
    lakefile.toml, and (when require_tag is True) against the current git tag.
    Reports every mismatch and returns a nonzero exit code if any are found.
    Writes nothing.

    Args:
        require_tag: Also require the version to match the current git tag.

    Returns:
        EXIT_OK (0) when all checked versions agree, EXIT_MISMATCH (1) otherwise.
    """
    canonical = get_version_from_citation()
    problems = find_version_problems()
    if require_tag and (tag_problem := _find_tag_problem()) is not None:
        problems.append(tag_problem)

    if problems:
        print(f"[check-version] MISMATCH: {len(problems)} to fix")
        for problem in problems:
            print(problem.render())
            # WHY: GitHub turns this line into a link to the file in the run summary.
            if os.environ.get("GITHUB_ACTIONS") == "true":
                print(
                    f"::error file={problem.file},line={problem.line}::"
                    f"{problem.message} Fix: {problem.fix}"
                )
        return EXIT_MISMATCH

    checked = [CITATION, PYPROJECT]
    if get_lakefile_version() is not None:
        checked.append(LAKEFILE)
    if require_tag:
        checked.append("git tag")
    print(f"[check-version] OK: {', '.join(checked)} agree at {canonical}")
    return EXIT_OK
