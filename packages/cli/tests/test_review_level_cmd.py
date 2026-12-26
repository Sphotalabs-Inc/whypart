"""``whypart review-level`` shows and sets the personal review level."""

from __future__ import annotations

from pathlib import Path

import pytest
from whypart_cli.main import EXIT_PASS, EXIT_USAGE, main
from whypart_core.review_level import REVIEW_LEVEL_PATH, ReviewLevel, read_review_level

pytestmark = pytest.mark.phase_5


def _run(root: Path, *args: str) -> int:
    return main(["review-level", *args, "--root", str(root)])


def test_it_shows_the_default_then_what_was_set(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _run(tmp_path) == EXIT_PASS
    assert capsys.readouterr().out.startswith("review level: standard;")
    assert not (tmp_path / REVIEW_LEVEL_PATH).exists()

    assert _run(tmp_path, "minimal") == EXIT_PASS
    out = capsys.readouterr().out
    assert "stays on this machine" in out and "no team rule names is not asked about" in out
    assert read_review_level(tmp_path)[0] == ReviewLevel.MINIMAL


def test_a_broken_file_is_reported(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / REVIEW_LEVEL_PATH
    path.parent.mkdir(parents=True)
    path.write_text("level: loud\n", encoding="utf-8")
    assert _run(tmp_path) == EXIT_PASS
    captured = capsys.readouterr()
    assert "warning:" in captured.err and captured.out.startswith("review level: all;")


def test_a_link_out_of_the_repository_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    (root / ".whypart").mkdir(parents=True)
    (root / REVIEW_LEVEL_PATH).symlink_to(tmp_path / "outside.yml")
    assert _run(root, "minimal") == EXIT_USAGE
    assert "outside the repository" in capsys.readouterr().err
    assert not (tmp_path / "outside.yml").exists()
