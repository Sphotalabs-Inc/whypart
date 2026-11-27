"""Retiring never touches code, but it can leave code with no decision in force behind it.

The retire dialog and `reasonledger retire` say which places those are (alpha feedback: a tester
expected Retire to act on the code and could not tell what it did).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from reasonledger_cli.main import main
from reasonledger_core.decisions import load_decisions_from_dir
from reasonledger_core.decisions.format import DECISIONS_DIR
from reasonledger_core.reasoning.impact import UnknownDecisionError, retire_impact
from reasonledger_mcp.tools import call_record_decision
from test_ui_server import _UiServer

SOURCE = "def one():\n    return 1\n\n\ndef two():\n    return 2\n"


def _repo(root: Path) -> None:
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text(SOURCE, encoding="utf-8")


def _record(root: Path, name: str, justifies: list[str]) -> str:
    result = call_record_decision(
        root,
        context=f"Question about {name}?",
        choice=f"Answer for {name}",
        alternatives_rejected=[f"Not {name}"],
        justifies=justifies,
        ai_tool="claude",
        model="claude-sonnet-5-5",
    )
    return str(result["decision_id"])


def _impact(root: Path, decision_id: str) -> dict[str, tuple[str, ...]]:
    records = load_decisions_from_dir(root / DECISIONS_DIR)
    return {i.locus: i.covered_by for i in retire_impact(records, decision_id, root=root)}


@pytest.mark.phase_4
def test_a_place_another_decision_explains_is_not_left_bare(tmp_path: Path) -> None:
    _repo(tmp_path)
    first = _record(tmp_path, "first", ["src/a.py::one", "src/a.py::two"])
    second = _record(tmp_path, "second", ["src/a.py::one"])

    impact = _impact(tmp_path, first)
    assert impact["src/a.py::one"] == (second,)
    assert impact["src/a.py::two"] == ()


@pytest.mark.phase_4
def test_a_decision_that_is_itself_out_of_force_does_not_count(tmp_path: Path) -> None:
    _repo(tmp_path)
    first = _record(tmp_path, "first", ["src/a.py::one"])
    second = _record(tmp_path, "second", ["src/a.py::one"])
    assert (
        main(["retire", second, "--by", "alice", "--reason", "gone", "--root", str(tmp_path)]) == 0
    )

    assert _impact(tmp_path, first)["src/a.py::one"] == ()


@pytest.mark.phase_4
def test_a_file_that_is_gone_is_not_reported_as_left_unexplained(tmp_path: Path) -> None:
    _repo(tmp_path)
    decision_id = _record(tmp_path, "gone", ["src/a.py::one"])
    (tmp_path / "src" / "a.py").unlink()

    records = load_decisions_from_dir(tmp_path / DECISIONS_DIR)
    (impact,) = retire_impact(records, decision_id, root=tmp_path)
    assert impact.file_exists is False and impact.left_unexplained is False


@pytest.mark.phase_4
def test_an_unknown_decision_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(UnknownDecisionError):
        retire_impact([], "dec_nope00", root=tmp_path)


@pytest.mark.phase_4
def test_retire_says_what_it_left_without_a_decision_and_that_code_is_untouched(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _repo(tmp_path)
    decision_id = _record(tmp_path, "only", ["src/a.py::two"])

    code = main(["retire", decision_id, "--by", "alice", "--reason", "no", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert "Your code was not changed" in out
    assert "src/a.py::two" in out
    assert (tmp_path / "src" / "a.py").read_text(encoding="utf-8") == SOURCE


@pytest.mark.phase_4
def test_retire_stays_quiet_about_places_that_are_still_explained(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _repo(tmp_path)
    first = _record(tmp_path, "first", ["src/a.py::one"])
    _record(tmp_path, "second", ["src/a.py::one"])

    main(["retire", first, "--by", "alice", "--reason", "no", "--root", str(tmp_path)])
    assert "Your code was not changed" not in capsys.readouterr().out


@pytest.mark.phase_3
def test_impact_endpoint_lists_places_and_validates_the_id(
    tmp_path: Path, git_identity: str
) -> None:
    _repo(tmp_path)
    first = _record(tmp_path, "first", ["src/a.py::one", "src/a.py::two"])
    second = _record(tmp_path, "second", ["src/a.py::one"])
    ui = _UiServer(tmp_path)
    try:
        status, raw = ui.request("GET", f"/api/impact?id={first}")
        assert status == 200
        body = json.loads(raw)
        by_locus = {row["locus"]: row for row in body["loci"]}
        assert by_locus["src/a.py::one"]["covered_by"] == [second]
        assert by_locus["src/a.py::two"]["left_unexplained"] is True
        assert body["left_unexplained"] == 1

        assert ui.request("GET", "/api/impact?id=not-an-id")[0] == 404
        assert ui.request("GET", "/api/impact?id=dec_nope00")[0] == 404
        assert ui.request("GET", f"/api/impact?id={first}", token=None)[0] == 403
    finally:
        ui.close()
