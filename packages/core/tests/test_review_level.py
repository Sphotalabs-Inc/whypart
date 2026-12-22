"""The personal review level: where it is kept and what happens when it is broken."""

from __future__ import annotations

from pathlib import Path

import pytest
from whypart_core.repo_files import RepoBoundaryError
from whypart_core.review_level import (
    REVIEW_LEVEL_PATH,
    ReviewLevel,
    read_review_level,
    write_review_level,
)

pytestmark = pytest.mark.phase_5


def test_without_a_file_the_level_is_standard(tmp_path: Path) -> None:
    assert read_review_level(tmp_path) == (ReviewLevel.STANDARD, None)


@pytest.mark.parametrize("level", list(ReviewLevel))
def test_a_written_level_is_read_back_and_kept_out_of_git(
    tmp_path: Path, level: ReviewLevel
) -> None:
    write_review_level(tmp_path, level)
    assert read_review_level(tmp_path) == (level, None)
    ignored = (tmp_path / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ignored == [REVIEW_LEVEL_PATH.as_posix()]
    assert write_review_level(tmp_path, level) is None


@pytest.mark.parametrize("text", ["", "level: loud\n", "- minimal\n", "level: [", "other: 1\n"])
def test_a_file_that_cannot_be_understood_asks_about_everything(tmp_path: Path, text: str) -> None:
    path = tmp_path / REVIEW_LEVEL_PATH
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")
    level, warning = read_review_level(tmp_path)
    assert level == ReviewLevel.ALL
    assert warning and "review-level" in warning


def test_a_file_linked_outside_the_repository_is_neither_read_nor_written(tmp_path: Path) -> None:
    outside = tmp_path / "outside.yml"
    outside.write_text("level: minimal\n", encoding="utf-8")
    root = tmp_path / "repo"
    (root / ".whypart").mkdir(parents=True)
    (root / REVIEW_LEVEL_PATH).symlink_to(outside)
    assert read_review_level(root)[0] == ReviewLevel.ALL
    with pytest.raises(RepoBoundaryError):
        write_review_level(root, ReviewLevel.STANDARD)
    assert outside.read_text(encoding="utf-8") == "level: minimal\n"
