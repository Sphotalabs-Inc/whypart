"""S74 — Rust symbol loci are found by `why` and checked for drift."""

from __future__ import annotations

from pathlib import Path

import pytest
from reasonledger_core.decisions import load_decisions_from_dir, record_decision_to_path
from reasonledger_core.decisions.format import DECISIONS_DIR
from reasonledger_core.models.decision import AiTool, RecordDecisionInput
from reasonledger_core.reasoning import MatchKind, resolve_why
from reasonledger_core.reasoning.anchors import MISSING_SYMBOL, locus_problem
from reasonledger_core.reasoning.why import WhyTarget

LIB = """use std::io;

pub fn parse(input: &str) -> io::Result<u8> {
    let trimmed = input.trim();
    Ok(trimmed.len() as u8)
}
"""
FS = """#[cfg(unix)]
pub fn open() -> u8 {
    1
}

#[cfg(windows)]
pub fn open() -> u8 {
    2
}
"""
INSERTED = "".join(f"// padding line {n}\n" for n in range(20))


def _record(root: Path, locus: str) -> None:
    record_decision_to_path(
        RecordDecisionInput(
            context="How should input be parsed?",
            choice="Trim, then count bytes",
            ai_tool=AiTool.NONE,
            alternatives_rejected=["Count characters"],
            justifies=[locus],
            decision_id="dec_rust01",
        ),
        root=root,
    )


def _why(root: Path, path: str, line: int) -> list[MatchKind]:
    records = load_decisions_from_dir(root / DECISIONS_DIR)
    return [h.match for h in resolve_why(records, WhyTarget(path=path, line=line), root=root)]


def _write(root: Path, relative: str, text: str) -> None:
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_text(text, encoding="utf-8")


@pytest.mark.phase_4
def test_why_finds_a_rust_symbol_locus_on_any_line_and_after_edits(tmp_path: Path) -> None:
    _write(tmp_path, "src/lib.rs", LIB)
    _record(tmp_path, "src/lib.rs::parse")
    assert [_why(tmp_path, "src/lib.rs", line) for line in (3, 4, 6)] == [[MatchKind.SYMBOL]] * 3
    _write(tmp_path, "src/lib.rs", INSERTED + LIB)
    assert _why(tmp_path, "src/lib.rs", 24) == [MatchKind.SYMBOL]
    assert _why(tmp_path, "src/lib.rs", 1) == []


@pytest.mark.phase_4
def test_why_finds_a_variant_locus_from_either_variant(tmp_path: Path) -> None:
    _write(tmp_path, "src/fs.rs", FS)
    _record(tmp_path, "src/fs.rs::open")
    assert _why(tmp_path, "src/fs.rs", 3) == [MatchKind.SYMBOL]
    assert _why(tmp_path, "src/fs.rs", 8) == [MatchKind.SYMBOL]


@pytest.mark.phase_4
def test_locus_problem_for_rust_symbols(tmp_path: Path) -> None:
    _write(tmp_path, "src/lib.rs", LIB.replace("fn parse", "fn read"))
    assert locus_problem(tmp_path, "src/lib.rs::parse") == MISSING_SYMBOL
    _write(tmp_path, "src/lib.rs", "fn wrapper() {\n    fn parse() {}\n}\n")
    assert locus_problem(tmp_path, "src/lib.rs::parse") is None  # nested: declared, no span
    _write(tmp_path, "src/fs.rs", FS[: FS.index("#[cfg(windows)]")])
    assert locus_problem(tmp_path, "src/fs.rs::open") is None  # one variant remains
