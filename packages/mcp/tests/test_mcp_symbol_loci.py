"""S74 — which loci record_decision upgrades, and which it warns about."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from whypart_core.decisions.format import parse_decision_markdown
from whypart_core.reasoning.anchors import locus_problem
from whypart_mcp.tools import call_record_decision

FS = (
    "#[cfg(unix)]\npub fn open() -> u8 {\n    1\n}\n"
    "#[cfg(windows)]\npub fn open() -> u8 {\n    2\n}\n"
)
PROPERTY = (
    "class C:\n    @property\n    def x(self):\n        return 1\n\n"
    "    @x.setter\n    def x(self, value):\n        self._x = value\n"
)


def _record(root: Path, locus: str) -> dict[str, Any]:
    return call_record_decision(
        root,
        context="Which implementation is used?",
        choice="The platform one",
        alternatives_rejected=["A single portable one"],
        ai_tool="claude-code",
        model="test-model",
        proposed_by="ai",
        justifies=[locus],
    )


def _write(root: Path, relative: str, text: str) -> None:
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_text(text, encoding="utf-8")


def _justifies(result: dict[str, Any]) -> list[str]:
    return parse_decision_markdown(result["markdown"]).frontmatter.justifies


@pytest.mark.phase_3
def test_rust_line_locus_becomes_its_symbol(tmp_path: Path) -> None:
    _write(tmp_path, "src/lib.rs", "pub fn parse() -> u8 {\n    1\n}\n")
    result = _record(tmp_path, "src/lib.rs:2")
    assert _justifies(result) == ["src/lib.rs::parse"]
    assert result["warnings"] == []


@pytest.mark.phase_3
@pytest.mark.parametrize(
    ("relative", "text", "line"),
    [("src/fs.rs", FS, 3), ("model.py", PROPERTY, 8)],
)
def test_line_in_a_shared_name_keeps_its_line_range(
    tmp_path: Path, relative: str, text: str, line: int
) -> None:
    _write(tmp_path, relative, text)
    assert _justifies(_record(tmp_path, f"{relative}:{line}")) == [f"{relative}:{line}"]


@pytest.mark.phase_3
def test_explicit_symbol_with_variants_is_saved_with_a_warning(tmp_path: Path) -> None:
    _write(tmp_path, "src/fs.rs", FS)
    result = _record(tmp_path, "src/fs.rs::open")
    assert result["ok"] and _justifies(result) == ["src/fs.rs::open"]
    assert len(result["warnings"]) == 1
    assert "2 definitions of 'open'" in result["warnings"][0]


@pytest.mark.phase_3
def test_symbol_in_unreadable_file_type_is_saved_with_a_warning(tmp_path: Path) -> None:
    _write(tmp_path, "cmd/run.go", "package main\n\nfunc Run() {}\n")
    result = _record(tmp_path, "cmd/run.go::Run")
    assert result["ok"] and _justifies(result) == ["cmd/run.go::Run"]
    assert len(result["warnings"]) == 1
    assert "cmd/run.go:START-END" in result["warnings"][0]


@pytest.mark.phase_3
@pytest.mark.parametrize("locus", ["src/gone.py::run", "src/gone.py:3-9", "src/gone.py"])
def test_locus_in_a_missing_file_is_warned_about(tmp_path: Path, locus: str) -> None:
    result = _record(tmp_path, locus)
    assert result["ok"]
    assert [w for w in result["warnings"] if "not a file in this repository" in w]


@pytest.mark.phase_3
def test_symbol_the_file_does_not_declare_is_warned_about(tmp_path: Path) -> None:
    _write(tmp_path, "card.jsx", "export function Card() {\n  return <p>it's</p>;\n}\n")
    result = _record(tmp_path, "card.jsx::Crad")
    assert [w for w in result["warnings"] if "does not declare" in w]
    assert _record(tmp_path, "card.jsx::Card")["warnings"] == []


@pytest.mark.phase_3
@pytest.mark.parametrize(
    ("relative", "text"),
    [("run", "echo hi\n"), ("broken.js", "const a = `never closed\nfunction run() {}\n")],
)
def test_symbol_that_cannot_be_checked_is_warned_about(
    tmp_path: Path, relative: str, text: str
) -> None:
    _write(tmp_path, relative, text)
    result = _record(tmp_path, f"{relative}::run")
    assert [w for w in result["warnings"] if "could not be checked" in w]


@pytest.mark.phase_3
def test_a_ledger_audit_stays_silent_when_unsure(tmp_path: Path) -> None:
    _write(tmp_path, "broken.js", "const a = `never closed\nfunction run() {}\n")
    assert locus_problem(tmp_path, "broken.js::run") is None
