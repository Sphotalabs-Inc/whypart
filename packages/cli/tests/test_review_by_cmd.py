"""``whypart review-by`` sets the date, status and why show it once passed."""

import subprocess
from pathlib import Path

import pytest
from whypart_cli.main import main
from whypart_core.decisions import record_decision_to_path
from whypart_core.models.decision import RecordDecisionInput

pytestmark = pytest.mark.phase_5


def _decision(root: Path) -> str:
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "sam"], cwd=root, check=True)
    inp = RecordDecisionInput(
        context="Which queue?", choice="The simple one", ai_tool="none", justifies=["q.py:1-2"]
    )
    return record_decision_to_path(inp, root=root)[0].frontmatter.id


def test_a_passed_date_is_listed_with_its_owner(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    decision_id = _decision(tmp_path)
    assert main(["review-by", decision_id, "2020-01-01", "--root", str(tmp_path)]) == 0
    assert "owner sam" in capsys.readouterr().out
    main(["status", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert "review date passed" in out and f"{decision_id}  2020-01-01  ask sam" in out
    main(["why", "q.py", "--root", str(tmp_path)])
    assert "date passed, check it still holds" in capsys.readouterr().out


def test_a_future_date_is_not_listed_and_none_removes_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    decision_id = _decision(tmp_path)
    args = ["--root", str(tmp_path)]
    assert main(["review-by", decision_id, "2999-01-01", "--owner", "kim", *args]) == 0
    main(["status", *args])
    assert "review date passed" not in capsys.readouterr().out
    assert main(["review-by", decision_id, "none", *args]) == 0
    assert "review date removed" in capsys.readouterr().out


def test_a_bad_date_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    decision_id = _decision(tmp_path)
    assert main(["review-by", decision_id, "soon", "--root", str(tmp_path)]) == 2
    assert "YYYY-MM-DD" in capsys.readouterr().err
