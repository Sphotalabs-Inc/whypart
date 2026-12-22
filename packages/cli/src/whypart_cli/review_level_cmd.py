"""``whypart review-level``: how much of the pending work a person wants to be asked about."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from whypart_core.repo_files import RepoBoundaryError
from whypart_core.review_level import ReviewLevel, read_review_level, write_review_level

from whypart_cli.approve_cmd import EXIT_PASS, EXIT_USAGE

MEANING = {
    ReviewLevel.ALL: "you are asked about every pending decision",
    ReviewLevel.STANDARD: (
        "you are asked when a decision replaces another, touches a sensitive or policy path, "
        "conflicts, or later code builds on it"
    ),
    ReviewLevel.MINIMAL: (
        "you are asked only about replacements, conflicts and your team's policy rules; a "
        "sensitive change that no team rule names is not asked about"
    ),
}


def add_review_level_parser(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    command = sub.add_parser(
        "review-level", help="How much you are asked to review: all, standard or minimal"
    )
    command.add_argument(
        "level",
        nargs="?",
        choices=[level.value for level in ReviewLevel],
        help="The level to set; leave out to see the current one",
    )
    command.add_argument(
        "--root", type=Path, default=Path.cwd(), help="Application repo root (default: cwd)"
    )


def run_review_level_cmd(*, root: Path, level: str | None) -> int:
    if level is None:
        current, warning = read_review_level(root)
        if warning:
            print(f"warning: {warning}", file=sys.stderr)
    else:
        current = ReviewLevel(level)
        try:
            ignored = write_review_level(root, current)
        except (OSError, RepoBoundaryError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return EXIT_USAGE
        if ignored:
            print(f"{ignored}: your review level stays on this machine")
    print(f"review level: {current.value}; {MEANING[current]}")
    return EXIT_PASS
