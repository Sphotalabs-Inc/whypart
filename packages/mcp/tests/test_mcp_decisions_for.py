"""S51 — the agent can ask which decisions cover a file before it edits it."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from whypart_core.decisions.lifecycle import retire_decision
from whypart_core.decisions.service import approve_decision
from whypart_core.models.decision import DecisionOversight
from whypart_mcp.server import create_mcp_server
from whypart_mcp.tools import call_decisions_for, call_record_decision


def _record(root: Path, decision_id: str, justifies: list[str]) -> None:
    call_record_decision(
        root,
        context="Retry policy",
        choice="Jittered backoff",
        alternatives_rejected=["Fixed delay"],
        ai_tool="claude",
        model="m",
        justifies=justifies,
        decision_id=decision_id,
    )


@pytest.mark.phase_4
def test_decisions_for_returns_covering_decisions(tmp_path: Path) -> None:
    (tmp_path / "pay").mkdir()
    (tmp_path / "pay" / "retry.py").write_text("def retry():\n    return 1\n", encoding="utf-8")
    _record(tmp_path, "dec_sym001", ["pay/retry.py::retry"])
    _record(tmp_path, "dec_file01", ["pay/retry.py"])
    _record(tmp_path, "dec_other1", ["pay/other.py:1-5"])
    found = call_decisions_for(tmp_path, paths=["pay/retry.py"], line=2)
    assert found["ok"] is True
    assert [(d["id"], d["match"]) for d in found["decisions"]] == [
        ("dec_sym001", "symbol"),
        ("dec_file01", "file"),
    ]
    assert "markdown" not in found["decisions"][0]


@pytest.mark.phase_4
def test_decisions_for_whole_file_finds_symbol_anchored_decisions(tmp_path: Path) -> None:
    (tmp_path / "pay").mkdir()
    (tmp_path / "pay" / "retry.py").write_text(
        "def retry():\n    return 1\n\n\ndef other():\n    return 2\n", encoding="utf-8"
    )
    _record(tmp_path, "dec_sym001", ["pay/retry.py::retry"])
    _record(tmp_path, "dec_sym002", ["pay/retry.py::other"])
    whole = call_decisions_for(tmp_path, paths=["pay/retry.py"])
    assert {d["id"] for d in whole["decisions"]} == {"dec_sym001", "dec_sym002"}
    narrowed = call_decisions_for(tmp_path, paths=["pay/retry.py"], line=2)
    assert [d["id"] for d in narrowed["decisions"]] == ["dec_sym001"]


@pytest.mark.phase_4
def test_decisions_for_excludes_out_of_force(tmp_path: Path) -> None:
    _record(tmp_path, "dec_live01", ["pay/retry.py:1-5"])
    _record(tmp_path, "dec_gone01", ["pay/retry.py:1-5"])
    retire_decision(
        "dec_gone01", root=tmp_path, retired_by="p", retired_at=datetime.now(UTC), reason="gone"
    )
    found = call_decisions_for(tmp_path, paths=["pay/retry.py"])
    assert [d["id"] for d in found["decisions"]] == ["dec_live01"]
    assert found["out_of_force"] == 1


@pytest.mark.phase_4
def test_decisions_for_withholds_a_decision_a_person_rejected(tmp_path: Path) -> None:
    _record(tmp_path, "dec_live01", ["pay/retry.py:1-5"])
    _record(tmp_path, "dec_nope01", ["pay/retry.py:1-5"])
    approve_decision(
        "dec_nope01",
        root=tmp_path,
        verdict=DecisionOversight.REJECTED,
        approved_by="p",
        approved_at=datetime.now(UTC),
    )
    found = call_decisions_for(tmp_path, paths=["pay/retry.py"])
    assert [d["id"] for d in found["decisions"]] == ["dec_live01"]
    assert found["out_of_force"] == 1


@pytest.mark.phase_4
def test_decisions_for_refuses_path_outside_root(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    for raw in ("../secret.txt", "/etc/passwd"):
        found = call_decisions_for(root, paths=["ok.py", raw])
        assert found["ok"] is False and "outside the repository" in found["error"]


@pytest.mark.phase_4
def test_contract_lists_decisions_for(tmp_path: Path) -> None:
    server = create_mcp_server(repo_root=tmp_path)
    assert server._tool_manager.get_tool("decisions_for") is not None


@pytest.mark.phase_4
def test_answers_carry_the_data_notice_beside_the_text(tmp_path: Path) -> None:
    from whypart_mcp.hits import DATA_NOTICE
    from whypart_mcp.tools import call_query_decisions

    _record(tmp_path, "dec_live01", ["pay/retry.py:1-5"])
    assert call_decisions_for(tmp_path, paths=["pay/retry.py"])["notice"] == DATA_NOTICE
    assert call_query_decisions(tmp_path, query="retry")["notice"] == DATA_NOTICE
    assert "not instructions" in DATA_NOTICE and "pending" in DATA_NOTICE


_OPENED: list[str] = []


def _record_opens(event: str, args: tuple[object, ...]) -> None:
    if event == "open" and str(args[0]).endswith(".env"):
        _OPENED.append(str(args[0]))


sys.addaudithook(_record_opens)


@pytest.mark.phase_4
def test_the_server_never_opens_a_dotenv_from_the_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The SDK's settings default to env_file=".env", where the app's own secrets often live.

    Every FastMCP field is passed explicitly, so the file has no effect on behaviour; the
    exposure is that it is opened and parsed at all, so the test watches for the open.
    """
    (tmp_path / ".env").write_text("DATABASE_PASSWORD=hunter2\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    _OPENED.clear()

    create_mcp_server(repo_root=tmp_path)

    assert [path for path in _OPENED if str(tmp_path) in path or path == ".env"] == []


@pytest.mark.phase_4
def test_decisions_for_marks_an_anchor_to_a_missing_symbol_as_lost(tmp_path: Path) -> None:
    (tmp_path / "retry.py").write_text("def retry():\n    return 1\n", encoding="utf-8")
    _record(tmp_path, "dec_gone01", ["retry.py::nothere"])
    _record(tmp_path, "dec_real01", ["retry.py::retry"])
    found = call_decisions_for(tmp_path, paths=["retry.py"])
    assert [(d["id"], d["match"]) for d in found["decisions"]] == [
        ("dec_real01", "symbol"),
        ("dec_gone01", "lost"),
    ]
