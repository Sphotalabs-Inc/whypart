"""An agent can propose a review date, never an owner; lookups say when it has passed."""

from pathlib import Path

import pytest
from whypart_core.decisions.review_date import set_review_date
from whypart_mcp.tools import call_decisions_for, call_record_decision

pytestmark = pytest.mark.phase_5


def _record(root: Path, **extra: str) -> dict[str, object]:
    return call_record_decision(
        root,
        context="Which queue?",
        choice="The simple one",
        alternatives_rejected=["A broker"],
        justifies=["q.py:1-2"],
        **extra,
    )


def test_a_passed_date_reaches_the_agent(tmp_path: Path) -> None:
    result = _record(tmp_path, review_by="2020-01-01")
    decision_id = str(result["decision_id"])
    [hit] = call_decisions_for(tmp_path, paths=["q.py"])["decisions"]
    assert (hit["review_by"], hit["review_due"]) == ("2020-01-01", True)
    assert "owner" not in hit
    set_review_date(decision_id, root=tmp_path, review_by=None, owner=None)
    [hit] = call_decisions_for(tmp_path, paths=["q.py"])["decisions"]
    assert "review_by" not in hit and "review_due" not in hit


def test_an_unreadable_date_is_left_out_with_a_warning(tmp_path: Path) -> None:
    result = _record(tmp_path, review_by="next spring")
    assert result["ok"] is True
    assert any("review_by" in warning for warning in result["warnings"])  # type: ignore[union-attr]
