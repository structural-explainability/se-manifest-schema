"""Tests for repo_status.py."""

import json
from pathlib import Path

import pytest

from se_manifest_schema import repo_status
from se_manifest_schema.cli import main

HEAD = "a" * 40


def make_repo(path: Path, version: str = "0.2.0") -> Path:
    (path / ".git").mkdir(parents=True)
    (path / "CITATION.cff").write_text(f'version: "{version}"\n', encoding="utf-8")
    (path / "pyproject.toml").write_text(
        f'[project]\nversion = "{version}"\n', encoding="utf-8"
    )
    return path


def fake_commands(
    monkeypatch: pytest.MonkeyPatch,
    *,
    changes: str = "",
    tag: str = "v0.2.0",
    remote_head: str = HEAD,
    conclusion: str = "success",
) -> None:
    run_info = {"workflowName": "CI", "status": "completed", "url": "https://run/1"}
    outputs = {
        "status": changes,
        "ls-remote": f"{remote_head}\trefs/heads/main\n{HEAD}\trefs/tags/v0.1.0\n"
        f"{HEAD}\trefs/tags/{tag}",
        "branch": "main",
        "rev-parse": HEAD,
        "remote": "https://github.com/example/one.git",
        "run": json.dumps([run_info | {"conclusion": conclusion}]),
    }
    monkeypatch.setattr(repo_status, "_capture", lambda args, _cwd: outputs[args[1]])


def test_find_repos_skips_build_folders_and_uncited_repos(tmp_path: Path) -> None:
    one = make_repo(tmp_path / "group" / "one")
    make_repo(tmp_path / ".lake" / "copy")
    (tmp_path / "uncited" / ".git").mkdir(parents=True)

    assert list(repo_status.find_repos(tmp_path)) == [one]


def test_repo_with_nothing_to_fix(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_commands(monkeypatch)
    status = repo_status.read_repo_status(make_repo(tmp_path / "one"))

    assert (status.version, status.tag, status.problems) == ("0.2.0", "v0.2.0", [])


def test_each_problem_says_where_and_how_to_fix(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_commands(
        monkeypatch,
        changes=" M README.md",
        tag="v0.1.1",
        remote_head="b" * 40,
        conclusion="failure",
    )
    repo = make_repo(tmp_path / "one")
    problems = repo_status.read_repo_status(repo).problems
    text = "\n".join(problems)

    assert len(problems) == 4
    assert all(repo.as_posix() in problem for problem in problems)
    assert all("\n  Fix: " in problem for problem in problems)
    assert "1 uncommitted file(s)" in text
    assert "version is 0.2.0, but the latest tag is v0.1.1" in text
    assert "branch main does not match GitHub" in text
    assert "https://run/1" in text


def test_command_reports_counts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_commands(monkeypatch)
    make_repo(tmp_path / "one")

    assert main(["repo-status", "--root", str(tmp_path)]) == 0
    assert "1 repositories, 0 need attention" in capsys.readouterr().out


def test_command_without_repos_returns_1(tmp_path: Path) -> None:
    assert main(["repo-status", "--root", str(tmp_path)]) == 1
