"""An agent is shown older decisions on the same code and links the ones that change."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from whypart_mcp.server import create_mcp_server
from whypart_mcp.tools import call_decisions_for, call_query_decisions, call_record_decision

pytestmark = pytest.mark.phase_5


def _record(root: Path, decision_id: str, **extra: Any) -> dict[str, Any]:
    return call_record_decision(
        root,
        context="How is time stored",
        choice=f"Choice {decision_id}",
        alternatives_rejected=["other"],
        ai_tool="claude",
        model="m",
        proposed_by="ai",
        justifies=["src/time.py::now"],
        decision_id=decision_id,
        **extra,
    )


def test_recording_offers_the_decisions_on_the_same_function(tmp_path: Path) -> None:
    first = _record(tmp_path, "dec_old001")
    second = _record(tmp_path, "dec_new001")

    assert "same_code" not in first
    assert second["same_code"]["total"] == 1
    assert second["same_code"]["decisions"][0]["id"] == "dec_old001"
    assert "not instructions" in second["same_code"]["notice"]


def test_a_narrowed_decision_is_returned_with_what_changed_it(tmp_path: Path) -> None:
    _record(tmp_path, "dec_old001")
    result = _record(tmp_path, "dec_new001", narrows=["dec_old001"])
    assert result["review"]["reasons"] == [{"kind": "narrows", "detail": "dec_old001"}]

    (tmp_path / "src").mkdir()
    (tmp_path / "src/time.py").write_text("def now():\n    return 0\n")
    for answer in (
        call_decisions_for(tmp_path, paths=["src/time.py"]),
        call_query_decisions(tmp_path, query="time"),
    ):
        hits = {hit["id"]: hit for hit in answer["decisions"]}
        assert hits["dec_old001"]["narrowed_by"] == [
            {"id": "dec_new001", "oversight": "pending", "choice": "Choice dec_new001"}
        ]
        assert hits["dec_new001"]["narrows"] == ["dec_old001"]


def test_narrowing_an_unknown_decision_is_refused(tmp_path: Path) -> None:
    assert _record(tmp_path, "dec_new001", narrows=["dec_absent"])["ok"] is False


@pytest.mark.parametrize(("target", "ok"), [("dec_old001", True), ("dec_absent", False)])
def test_link_decision_tool(tmp_path: Path, target: str, ok: bool) -> None:
    _record(tmp_path, "dec_old001")
    _record(tmp_path, "dec_new001")
    server = create_mcp_server(repo_root=tmp_path)

    tool = server._tool_manager.get_tool("link_decision")
    assert tool is not None
    result = json.loads(tool.fn(decision_id="dec_new001", narrows=[target]))

    assert result["ok"] is ok
