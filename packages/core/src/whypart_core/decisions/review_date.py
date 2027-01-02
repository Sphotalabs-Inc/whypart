"""A decision's review date and owner: when to look at it again, and who to ask.

A reason can stop being true without any code changing. A date cannot tell whether it has; it
only makes someone look. Nothing is retired or hidden when the date passes.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path

from whypart_core.decisions.format import write_decision_file
from whypart_core.decisions.lifecycle import load_in_force
from whypart_core.models.decision import DecisionRecord, in_force
from whypart_core.privacy.pii_linter import lint_decision_text


def review_due(record: DecisionRecord, today: date | None = None) -> bool:
    """Whether a decision still in force is past its review date (the date itself is not past)."""
    fm = record.frontmatter
    if fm.review_by is None or not in_force(fm.status, fm.oversight):
        return False
    return fm.review_by < (today or datetime.now(UTC).date())


def set_review_date(
    decision_id: str,
    *,
    root: Path,
    review_by: date | None,
    owner: str | None,
    fallback_owner: str | None = None,
    decisions_dir: Path | None = None,
) -> DecisionRecord:
    """Set the review date and its owner, or clear both when ``review_by`` is None.

    The owner is ``owner`` if given, else the one already there, else ``fallback_owner``.

    The verdict and the text of the decision are left as they were. Raises RetireError for a
    decision that is unknown or out of force, and ValueError for a date with no owner.
    """
    path, record = load_in_force(decision_id, root=root, decisions_dir=decisions_dir)
    who = (owner or "").strip() or record.frontmatter.owner or fallback_owner
    if review_by is not None and who is None:
        raise ValueError("an owner is required: who should be asked when the date passes?")
    record.frontmatter.review_by = review_by
    record.frontmatter.owner = who if review_by is not None else None
    lint_decision_text(record)
    write_decision_file(path, record)
    return record
