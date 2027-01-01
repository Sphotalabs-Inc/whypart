"""How much a person asked to be asked about, kept on their own machine.

People differ in how much they want to review, so it is a personal setting: one file per
checkout, ignored by git, and never a way to hide what the team's policy asks for. A file that
cannot be understood means `all`: a gate must not go quiet because its file is broken.
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

import yaml

from whypart_core.gitignore import append_ignore_rule
from whypart_core.layout import LEDGER_DIR
from whypart_core.repo_files import contained_path, read_repo_text

REVIEW_LEVEL_PATH = LEDGER_DIR / "review.local.yml"
_KEY = "level"


class ReviewLevel(StrEnum):
    ALL = "all"
    STANDARD = "standard"
    MINIMAL = "minimal"


DEFAULT_REVIEW_LEVEL = ReviewLevel.STANDARD

# What each level asks, in the words every surface shows beside the choice.
LEVEL_MEANINGS = {
    ReviewLevel.ALL: "you are asked about every pending decision",
    ReviewLevel.STANDARD: (
        "you are asked when a decision replaces or narrows another, touches a sensitive or "
        "policy path, conflicts, or later code builds on it"
    ),
    ReviewLevel.MINIMAL: (
        "you are asked only about replacements, narrowings, conflicts and your team's policy "
        "rules; a sensitive change that no team rule names is not asked about"
    ),
}


def read_review_level(root: Path) -> tuple[ReviewLevel, str | None]:
    """The level for this checkout, and a warning when its file could not be understood."""
    path = root / REVIEW_LEVEL_PATH
    if not path.exists() and not path.is_symlink():
        return DEFAULT_REVIEW_LEVEL, None
    text = read_repo_text(root, REVIEW_LEVEL_PATH.as_posix())
    try:
        return ReviewLevel(yaml.safe_load(text or "")[_KEY]), None
    except (yaml.YAMLError, KeyError, TypeError, ValueError):
        return ReviewLevel.ALL, (
            f"cannot read the review level in {REVIEW_LEVEL_PATH.as_posix()}, so every decision "
            "is asked about; set it with `whypart review-level`"
        )


def write_review_level(root: Path, level: ReviewLevel) -> str | None:
    """Store ``level``, kept out of git; say what was done to .gitignore, if anything."""
    path = contained_path(root, root / REVIEW_LEVEL_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Ignored before it exists, so it is never committed for teammates.
    ignored = append_ignore_rule(root, REVIEW_LEVEL_PATH.as_posix())
    path.write_text(f"{_KEY}: {level.value}\n", encoding="utf-8")
    return ignored
