"""A decision can carry a review date and an owner; passing the date only flags it."""

from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from whypart_core.decisions import load_decisions_from_dir, record_decision_to_path
from whypart_core.decisions.format import DECISIONS_DIR
from whypart_core.decisions.lifecycle import RetireError, retire_decision
from whypart_core.decisions.review_date import review_due, set_review_date
from whypart_core.models.decision import DecisionRecord, RecordDecisionInput

pytestmark = pytest.mark.phase_5

DAY = date(2027, 3, 1)


def _record(root: Path, **extra: object) -> DecisionRecord:
    inp = RecordDecisionInput.model_validate(
        {"context": "Which queue?", "choice": "The simple one", "ai_tool": "none", **extra}
    )
    return record_decision_to_path(inp, root=root)[0]


def _reload(root: Path) -> DecisionRecord:
    return load_decisions_from_dir(root / DECISIONS_DIR)[0]


@pytest.mark.parametrize("given", ["2027-03-01", DAY])
def test_a_proposed_review_date_is_saved_without_an_owner(tmp_path: Path, given: object) -> None:
    _record(tmp_path, review_by=given)
    assert _reload(tmp_path).frontmatter.review_by == DAY
    assert _reload(tmp_path).frontmatter.owner is None


def test_an_unusable_date_is_left_out(tmp_path: Path) -> None:
    assert _record(tmp_path, review_by="next spring").frontmatter.review_by is None


def test_due_only_after_the_date_and_while_in_force(tmp_path: Path) -> None:
    record = _record(tmp_path, review_by=DAY)
    assert not review_due(record, date(2027, 3, 1))
    assert review_due(record, date(2027, 3, 2))
    retired = retire_decision(
        record.frontmatter.id,
        root=tmp_path,
        retired_by="sam",
        retired_at=datetime.now(UTC),
        reason="gone",
    )
    assert not review_due(retired, date(2027, 3, 2))


def test_setting_moving_and_clearing_the_date(tmp_path: Path) -> None:
    decision_id = _record(tmp_path).frontmatter.id
    set_review_date(decision_id, root=tmp_path, review_by=DAY, owner="sam")
    set_review_date(decision_id, root=tmp_path, review_by=date(2027, 9, 1), owner=None)
    fm = _reload(tmp_path).frontmatter
    assert (fm.review_by, fm.owner) == (date(2027, 9, 1), "sam")
    set_review_date(decision_id, root=tmp_path, review_by=None, owner=None)
    fm = _reload(tmp_path).frontmatter
    assert (fm.review_by, fm.owner) == (None, None)


def test_a_date_needs_an_owner_and_a_decision_in_force(tmp_path: Path) -> None:
    decision_id = _record(tmp_path).frontmatter.id
    with pytest.raises(ValueError, match="owner"):
        set_review_date(decision_id, root=tmp_path, review_by=DAY, owner=" ")
    with pytest.raises(RetireError):
        set_review_date("dec_missing", root=tmp_path, review_by=DAY, owner="sam")
