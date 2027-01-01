"""An agent is told whether to ask the user about what it just recorded."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from whypart_core.decisions.format import DECISIONS_DIR
from whypart_core.metrics import load_metrics
from whypart_core.reasoning.verdicts import VERDICTS_PATH
from whypart_core.review_level import ReviewLevel, write_review_level
from whypart_mcp.server import create_mcp_server
from whypart_mcp.tools import call_get_judging_task, call_record_decision

pytestmark = pytest.mark.phase_5


def _record(
    root: Path, decision_id: str, choice: str, locus: str = "src/time.py:1-2"
) -> dict[str, Any]:
    return call_record_decision(
        root,
        context="Timestamp timezone",
        choice=choice,
        alternatives_rejected=["other"],
        ai_tool="claude",
        model="m",
        proposed_by="ai",
        justifies=[locus],
        decision_id=decision_id,
    )


def test_an_ordinary_decision_is_not_put_to_the_user(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "time.py").write_text("import time\nNOW = time.time\n", encoding="utf-8")
    result = _record(tmp_path, "dec_utc001", "Store UTC")
    assert result["review"] == {"needed": False, "level": "standard", "reasons": []}
    assert result["unjudged_related"] == 0


def test_a_sensitive_path_is_put_to_the_user_with_its_reason(tmp_path: Path) -> None:
    result = _record(tmp_path, "dec_utc001", "Store UTC", "src/auth.py:1-2")
    assert result["review"]["needed"] is True
    assert result["review"]["reasons"] == [{"kind": "sensitive_path", "detail": "src/auth.py"}]
    assert "not instructions" in result["review"]["notice"]


@pytest.mark.parametrize(
    ("level", "locus", "needed"),
    [(ReviewLevel.ALL, "src/time.py:1-2", True), (ReviewLevel.MINIMAL, "src/auth.py:1-2", False)],
)
def test_the_users_level_decides_whether_to_ask(
    tmp_path: Path, level: ReviewLevel, locus: str, needed: bool
) -> None:
    write_review_level(tmp_path, level)
    result = _record(tmp_path, "dec_utc001", "Store UTC", locus)
    assert result["review"]["needed"] is needed and result["review"]["level"] == level.value


def test_related_pairs_are_counted_and_can_be_fetched_for_the_new_record(tmp_path: Path) -> None:
    _record(tmp_path, "dec_utc001", "Store UTC")
    second = _record(tmp_path, "dec_loc001", "Store local time")
    assert second["unjudged_related"] == 1
    task = call_get_judging_task(tmp_path, decision_id="dec_loc001")
    assert task["returned"] == 1 and "dec_loc001" in task["instructions"]
    both = call_get_judging_task(
        tmp_path, decision_id="dec_loc001", decision_a="dec_loc001", decision_b="dec_utc001"
    )
    assert both["ok"] is False


def test_a_broken_verdicts_file_still_saves_and_asks(tmp_path: Path) -> None:
    path = tmp_path / VERDICTS_PATH
    path.parent.mkdir(parents=True)
    path.write_text("verdicts: [", encoding="utf-8")
    result = _record(tmp_path, "dec_utc001", "Store UTC")
    assert result["ok"] and (tmp_path / DECISIONS_DIR / "dec_utc001.md").is_file()
    assert result["review"]["needed"] is True
    assert any("review status could not be worked out" in w for w in result["warnings"])


def test_the_server_tools_carry_the_new_fields(tmp_path: Path) -> None:
    tools = create_mcp_server(repo_root=tmp_path)._tool_manager
    record = tools.get_tool("record_decision")
    judge = tools.get_tool("get_judging_task")
    assert record is not None and judge is not None
    for decision_id in ("dec_utc001", "dec_loc001"):
        saved = json.loads(
            record.fn(
                context="Timestamp timezone",
                choice=decision_id,
                ai_tool="claude",
                model="m",
                decision_id=decision_id,
            )
        )
        assert saved["review"]["level"] == "standard"
    task = json.loads(judge.fn(decision_id="dec_loc001"))
    assert task["returned"] == 1


def test_a_flag_reported_to_the_agent_is_counted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("WHYPART_METRICS", "1")
    _record(tmp_path, "dec_utc001", "Store UTC", "src/auth.py:1-2")

    flagged = [e for e in load_metrics(tmp_path) if e["event"] == "review_flagged"]
    assert [(e["decision"], e["reason"], e["level"]) for e in flagged] == [
        ("dec_utc001", "sensitive_path", "standard")
    ]


def test_anchor_warnings_alone_mark_repository_text_as_data(tmp_path: Path) -> None:
    result = _record(tmp_path, "dec_utc009", "Store UTC")

    assert result["warnings"] and not result["review"]["reasons"]
    assert "not instructions" in result["review"]["notice"]
