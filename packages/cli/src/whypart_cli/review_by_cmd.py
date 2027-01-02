"""``whypart review-by``: set, move or clear the date to look at a decision again."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from whypart_core.decisions.lifecycle import RetireError
from whypart_core.decisions.review_date import set_review_date
from whypart_core.models.decision import normalize_review_by
from whypart_core.privacy.pii_linter import PiiLintError

from whypart_cli.approve_cmd import EXIT_PASS, EXIT_USAGE
from whypart_cli.identity import resolve_identity

CLEAR = "none"


def add_review_by_parser(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    command = sub.add_parser(
        "review-by", help="Set the date to check a decision still holds, and who to ask"
    )
    command.add_argument("decision_id", help="Ledger decision id, e.g. dec_1a2b3c")
    command.add_argument("date", help=f"YYYY-MM-DD, or '{CLEAR}' to remove the date and owner")
    command.add_argument(
        "--owner",
        default=None,
        help="Who to ask (default: the current owner, else this checkout's git user.name)",
    )
    command.add_argument(
        "--root", type=Path, default=Path.cwd(), help="Application repo root (default: cwd)"
    )


def run_review_by_cmd(*, root: Path, decision_id: str, when: str, owner: str | None) -> int:
    review_by: date | None = None
    if when != CLEAR:
        review_by = normalize_review_by(when)
        if review_by is None:
            print(f"error: not a date: {when!r}; use YYYY-MM-DD or '{CLEAR}'", file=sys.stderr)
            return EXIT_USAGE
    try:
        record = set_review_date(
            decision_id,
            root=root,
            review_by=review_by,
            owner=owner,
            fallback_owner=resolve_identity(root, None),
        )
    except (RetireError, PiiLintError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    fm = record.frontmatter
    if fm.review_by is None:
        print(f"{fm.id}: review date removed")
    else:
        print(f"{fm.id}: review by {fm.review_by.isoformat()}, owner {fm.owner}")
    return EXIT_PASS
