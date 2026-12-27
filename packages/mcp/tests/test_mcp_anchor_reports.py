"""Lookups and warnings for anchors: narrowing, unreachable anchors and pending replacements."""

from __future__ import annotations

from pathlib import Path

import pytest
from whypart_core.decisions.format import DECISIONS_DIR
from whypart_core.decisions.service import load_decisions_from_dir
from whypart_core.reasoning.why import parse_target, resolve_why
from whypart_mcp.tools import call_decisions_for, call_record_decision

SOURCE = """\
function foo() {
  return 1;
}

function bar() {
  return 2;
}

const LIMIT = { max: 5 };

const handler = wrap(async (req) => {
  return req;
});
"""


def _record(root: Path, decision_id: str, locus: str, **extra: object) -> list[str]:
    result = call_record_decision(
        root,
        context="Return value",
        choice=f"choice {decision_id}",
        alternatives_rejected=["other"],
        ai_tool="claude",
        model="m",
        justifies=[locus],
        decision_id=decision_id,
        **extra,
    )
    return list(result["warnings"])


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.js").write_text(SOURCE, encoding="utf-8")
    return tmp_path


@pytest.mark.phase_5
def test_a_symbol_query_leaves_out_line_ranges_elsewhere_in_the_file(repo: Path) -> None:
    _record(repo, "dec_foo001", "src/a.js::foo")
    _record(repo, "dec_bar001", "src/a.js:5-7")
    _record(repo, "dec_far001", "src/a.js:400-420")
    _record(repo, "dec_in0001", "src/a.js:2-3")
    records = load_decisions_from_dir(repo / DECISIONS_DIR)

    hits = resolve_why(records, parse_target("src/a.js::foo"), root=repo)

    assert [hit.record.frontmatter.id for hit in hits] == ["dec_foo001", "dec_in0001"]


@pytest.mark.phase_5
def test_recording_warns_about_anchors_no_line_lookup_can_reach(repo: Path) -> None:
    past = _record(repo, "dec_past01", "src/a.js:400-420")
    constant = _record(repo, "dec_const1", "src/a.js::LIMIT")
    wrapped = _record(repo, "dec_wrap01", "src/a.js::handler")
    fine = _record(repo, "dec_fine01", "src/a.js::foo", proposed_by="ai")

    assert any("past the end" in warning for warning in past)
    assert any("no line span" in warning for warning in constant)
    assert any("no line span" in warning for warning in wrapped)
    assert fine == []


@pytest.mark.phase_5
def test_a_replacement_says_the_old_decision_is_still_in_force(repo: Path) -> None:
    _record(repo, "dec_old001", "src/a.js::foo")

    warnings = _record(repo, "dec_new001", "src/a.js::foo", supersedes="dec_old001")

    assert any("dec_old001 stays in force" in warning for warning in warnings)
    found = call_decisions_for(repo, paths=["src/a.js"], line=2)["decisions"]
    linked = {hit["id"]: hit.get("supersedes") for hit in found}
    assert linked == {"dec_old001": None, "dec_new001": "dec_old001"}


@pytest.mark.phase_3
@pytest.mark.parametrize(
    ("name", "source", "dotted"),
    [
        ("router.js", "class Router {\n  route(a) {\n    return a;\n  }\n}\n", "Router.route"),
        ("router.py", "class Router:\n    def route(self):\n        return 1\n", "Router.route"),
    ],
)
def test_a_bare_method_name_is_answered_with_the_dotted_form(
    tmp_path: Path, name: str, source: str, dotted: str
) -> None:
    (tmp_path / name).write_text(source, encoding="utf-8")
    result = call_record_decision(
        tmp_path,
        context="c",
        choice="x",
        ai_tool="none",
        proposed_by="human",
        justifies=[f"{name}::route"],
    )
    assert [w for w in result["warnings"] if f"{name}::{dotted}" in w]
    assert not any("does not declare" in w for w in result["warnings"])
