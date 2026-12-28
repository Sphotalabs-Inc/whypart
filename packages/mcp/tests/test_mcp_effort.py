"""A record can carry the reasoning effort the agent ran at, as the agent reports it."""

from __future__ import annotations

from pathlib import Path

import pytest
from whypart_core.decisions.format import parse_decision_markdown
from whypart_core.views.ledger import build_ledger_view
from whypart_mcp.tools import call_record_decision


def _record(root: Path, **extra: str) -> dict[str, object]:
    return call_record_decision(
        root,
        context="Which queue should hold retries?",
        choice="An in-process queue",
        alternatives_rejected=["An external broker"],
        ai_tool="claude-code",
        model="claude-sonnet-5-6",
        proposed_by="ai",
        **extra,
    )


@pytest.mark.phase_3
def test_effort_is_saved_and_shown(tmp_path: Path) -> None:
    result = _record(tmp_path, effort=" Medium ")

    saved = parse_decision_markdown(str(result["markdown"]))
    assert saved.frontmatter.effort == "medium"
    assert [d.effort for d in build_ledger_view(tmp_path).decisions] == ["medium"]


@pytest.mark.phase_3
def test_effort_is_optional(tmp_path: Path) -> None:
    result = _record(tmp_path)

    assert "effort" not in str(result["markdown"])
    assert not any("effort" in w for w in result["warnings"])


@pytest.mark.phase_3
def test_an_effort_that_is_not_a_short_label_is_left_out_with_a_warning(tmp_path: Path) -> None:
    result = _record(tmp_path, effort="quite hard, I think")

    assert result["ok"] is True
    assert parse_decision_markdown(str(result["markdown"])).frontmatter.effort is None
    assert any("effort" in w for w in result["warnings"])
