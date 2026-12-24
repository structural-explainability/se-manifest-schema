"""Tests for check_version.py."""

from pathlib import Path
from unittest.mock import patch

import pytest

from se_manifest_schema.check_version import (
    EXIT_MISMATCH,
    EXIT_OK,
    find_version_problems,
    get_fallback_version,
    get_pyproject_versions,
    get_version_from_citation,
    run,
)

MATCHING_VERSION = "1.2.3"
DIFFERENT_VERSION = "1.2.4"
MATCHING_TAG = f"v{MATCHING_VERSION}"
DIFFERENT_TAG = f"v{DIFFERENT_VERSION}"


@pytest.fixture(autouse=True)
def _not_on_github(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ignore the tag and annotations of the GitHub run that runs these tests."""
    monkeypatch.delenv("GITHUB_REF_TYPE", raising=False)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)


def make_repo(root: Path, *, lakefile: str = MATCHING_VERSION) -> None:
    (root / "CITATION.cff").write_text(
        f'cff-version: "1.2.0"\nversion: "{MATCHING_VERSION}"\n', encoding="utf-8"
    )
    (root / "pyproject.toml").write_text(
        f'[project]\nversion = "{MATCHING_VERSION}"\n', encoding="utf-8"
    )
    (root / "lakefile.toml").write_text(
        f'name = "example"\nversion = "{lakefile}"\n', encoding="utf-8"
    )


def test_run_names_the_lakefile_line_and_the_fix(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    make_repo(tmp_path, lakefile=DIFFERENT_VERSION)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")

    assert run() == EXIT_MISMATCH
    out = capsys.readouterr().out
    assert "lakefile.toml:2: version is 1.2.4, but CITATION.cff:2 says 1.2.3." in out
    assert 'Fix: set version to "1.2.3" in lakefile.toml.' in out
    assert "::error file=lakefile.toml,line=2::" in out


def test_v_prefix_is_reported_once_in_citation(tmp_path: Path) -> None:
    make_repo(tmp_path)
    (tmp_path / "CITATION.cff").write_text(
        f'version: "v{MATCHING_VERSION}"\n', encoding="utf-8"
    )

    problems = find_version_problems(tmp_path)

    assert [problem.file for problem in problems] == ["CITATION.cff"]
    assert problems[0].fix == 'set version to "1.2.3" in CITATION.cff.'


def test_run_checks_the_tag_github_is_releasing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    make_repo(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GITHUB_REF_TYPE", "tag")
    monkeypatch.setenv("GITHUB_REF_NAME", MATCHING_TAG)
    assert run(require_tag=True) == EXIT_OK

    monkeypatch.setenv("GITHUB_REF_NAME", DIFFERENT_TAG)
    assert run(require_tag=True) == EXIT_MISMATCH
    assert f"git push origin :refs/tags/{DIFFERENT_TAG}" in capsys.readouterr().out


def test_get_fallback_version_reads_pyproject(tmp_path: Path) -> None:
    path = tmp_path / "pyproject.toml"
    path.write_text(
        """
[tool.hatch.version]
fallback-version = "1.2.3"
""",
        encoding="utf-8",
    )

    assert get_fallback_version(path) == MATCHING_VERSION


def test_get_fallback_version_missing_file_raises(tmp_path: Path) -> None:
    path = tmp_path / "pyproject.toml"

    try:
        get_fallback_version(path)
    except FileNotFoundError as exc:
        assert "pyproject.toml not found" in str(exc)
    else:
        raise AssertionError("Expected FileNotFoundError")


def test_get_fallback_version_missing_field_raises(tmp_path: Path) -> None:
    path = tmp_path / "pyproject.toml"
    path.write_text("[tool.hatch.version]\n", encoding="utf-8")

    try:
        get_fallback_version(path)
    except TypeError as exc:
        assert "fallback-version" in str(exc)
    else:
        raise AssertionError("Expected TypeError")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ('[project]\nversion = "1.2.3"\n', {"version": "1.2.3"}),
        (
            (
                '[project]\ndynamic = ["version"]\n'
                '[tool.hatch]\nversion.source = "vcs"\n'
                'version.fallback-version = "1.2.3"\n'
            ),
            {"fallback-version": "1.2.3"},
        ),
        (
            (
                '[project]\nversion = "1.2.3"\n'
                '[tool.hatch.version]\nfallback-version = "1.2.4"\n'
            ),
            {"version": "1.2.3", "fallback-version": "1.2.4"},
        ),
    ],
)
def test_get_pyproject_versions_reads_each_style(
    tmp_path: Path, text: str, expected: dict[str, str]
) -> None:
    path = tmp_path / "pyproject.toml"
    path.write_text(text, encoding="utf-8")

    assert get_pyproject_versions(path) == expected


def test_get_pyproject_versions_missing_version_raises(tmp_path: Path) -> None:
    path = tmp_path / "pyproject.toml"
    path.write_text('[project]\nname = "example"\n', encoding="utf-8")

    with pytest.raises(TypeError, match=r"\[project\] version"):
        get_pyproject_versions(path)


@pytest.mark.parametrize(
    ("version", "expected"),
    [(MATCHING_VERSION, EXIT_OK), (DIFFERENT_VERSION, EXIT_MISMATCH)],
)
def test_run_compares_version_written_in_pyproject(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str, expected: int
) -> None:
    (tmp_path / "CITATION.cff").write_text(
        f'version: "{MATCHING_VERSION}"\n', encoding="utf-8"
    )
    (tmp_path / "pyproject.toml").write_text(
        f'[project]\nversion = "{version}"\n', encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)

    assert run() == expected


def test_get_version_from_citation_missing_file_raises(tmp_path: Path) -> None:
    path = tmp_path / "CITATION.cff"

    try:
        get_version_from_citation(path)
    except FileNotFoundError as exc:
        assert "CITATION.cff not found" in str(exc)
    else:
        raise AssertionError("Expected FileNotFoundError")


def test_get_version_from_citation_missing_version_raises(tmp_path: Path) -> None:
    path = tmp_path / "CITATION.cff"
    path.write_text("cff-version: 1.2.0\n", encoding="utf-8")

    try:
        get_version_from_citation(path)
    except ValueError as exc:
        assert "version" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_get_version_from_citation_reads_unquoted_version(tmp_path: Path) -> None:
    path = tmp_path / "CITATION.cff"
    path.write_text(
        f"cff-version: 1.2.0\nversion: {MATCHING_VERSION}\n", encoding="utf-8"
    )

    assert get_version_from_citation(path) == MATCHING_VERSION


def test_get_version_from_citation_reads_quoted_version(tmp_path: Path) -> None:
    path = tmp_path / "CITATION.cff"
    path.write_text(f'version: "{MATCHING_VERSION}"\n', encoding="utf-8")

    assert get_version_from_citation(path) == MATCHING_VERSION


def test_run_returns_mismatch_when_fallback_differs() -> None:
    with (
        patch(
            "se_manifest_schema.check_version.get_version_from_citation",
            return_value=MATCHING_VERSION,
        ),
        patch(
            "se_manifest_schema.check_version.get_fallback_version",
            return_value=DIFFERENT_VERSION,
        ),
    ):
        result = run()

    assert result == EXIT_MISMATCH


def test_run_returns_mismatch_when_tag_differs() -> None:
    with (
        patch(
            "se_manifest_schema.check_version.get_version_from_citation",
            return_value=MATCHING_VERSION,
        ),
        patch(
            "se_manifest_schema.check_version.get_fallback_version",
            return_value=MATCHING_VERSION,
        ),
        patch(
            "se_manifest_schema.check_version.get_git_tag", return_value=DIFFERENT_TAG
        ),
    ):
        result = run(require_tag=True)

    assert result == EXIT_MISMATCH


def test_run_returns_ok_when_tag_matches_with_v_prefix() -> None:
    with (
        patch(
            "se_manifest_schema.check_version.get_version_from_citation",
            return_value=MATCHING_VERSION,
        ),
        patch(
            "se_manifest_schema.check_version.get_fallback_version",
            return_value=MATCHING_VERSION,
        ),
        patch(
            "se_manifest_schema.check_version.get_git_tag", return_value=MATCHING_TAG
        ),
    ):
        result = run(require_tag=True)

    assert result == EXIT_OK


def test_run_returns_ok_when_versions_match() -> None:
    with (
        patch(
            "se_manifest_schema.check_version.get_version_from_citation",
            return_value=MATCHING_VERSION,
        ),
        patch(
            "se_manifest_schema.check_version.get_fallback_version",
            return_value=MATCHING_VERSION,
        ),
    ):
        result = run()

    assert result == EXIT_OK
