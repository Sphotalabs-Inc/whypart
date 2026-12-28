"""Decision text handed out for judging is marked as data, like any other decision text."""

from __future__ import annotations

from pathlib import Path

import pytest
from whypart_mcp.hits import DATA_NOTICE
from whypart_mcp.tools import call_get_judging_task, call_record_decision


@pytest.mark.phase_4
def test_the_judging_task_says_its_text_is_data_and_unreviewed(tmp_path: Path) -> None:
    for choice in ("Store timestamps in UTC", "Store timestamps in local time"):
        call_record_decision(
            tmp_path,
            context="Which timezone should stored timestamps use?",
            choice=choice,
            alternatives_rejected=["The other one"],
            ai_tool="none",
            justifies=["app/time.py:1-5"],
        )

    task = call_get_judging_task(tmp_path)

    assert task["notice"] == DATA_NOTICE
    assert [(p["a"]["oversight"], p["b"]["oversight"]) for p in task["pairs"]] == [
        ("pending", "pending")
    ]
