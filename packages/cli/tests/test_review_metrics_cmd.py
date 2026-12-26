"""Both doors onto a verdict, `whypart approve` and the Review tab, count it."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from whypart_cli.main import main
from whypart_cli.ui_approve import handle_decision_action
from whypart_core.metrics import load_metrics
from whypart_mcp.tools import call_record_decision

pytestmark = pytest.mark.phase_5


def _record(root: Path, decision_id: str) -> None:
    call_record_decision(
        root,
        context="Which store?",
        choice="Use sqlite",
        alternatives_rejected=["Postgres"],
        ai_tool="claude",
        model="m",
        decision_id=decision_id,
    )


def _verdicts(root: Path) -> list[tuple[object, object]]:
    return [
        (e["decision"], e["verdict"]) for e in load_metrics(root) if e["event"] == "verdict_given"
    ]


def test_approving_from_the_command_line_and_the_ui_is_counted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("WHYPART_METRICS", "1")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.name", "alice"], check=True)
    _record(tmp_path, "dec_cli001")
    _record(tmp_path, "dec_web001")

    rejected = ["approve", "dec_cli001", "--as", "rejected", "--root", str(tmp_path)]
    assert main(rejected) == 0
    status, _ = handle_decision_action(tmp_path, "dec_web001", "approve", {})

    assert status == 200
    assert _verdicts(tmp_path) == [("dec_cli001", "rejected"), ("dec_web001", "reviewed")]
