"""S74 — which loci record_decision upgrades, and which it warns about."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from reasonledger_core.decisions.format import parse_decision_markdown
from reasonledger_mcp.tools import call_record_decision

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
