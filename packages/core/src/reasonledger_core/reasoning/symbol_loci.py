"""What a decision's loci will resolve to, settled when the decision is recorded.

A ``path:line`` locus is upgraded to ``path::symbol`` only when that name has exactly one span in
the file: a line inside one ``cfg`` variant, or a Python setter that shares its getter's name,
keeps its fingerprinted line range, because the shared name would also cover code the line does
not point at. A ``path::symbol`` locus earns a warning when `why` cannot resolve it in that file
type, or when it names several spans and so covers all of them.
"""

from __future__ import annotations

from pathlib import Path

from reasonledger_core.reasoning.symbols import SymbolSpan, extract_symbols, supports
from reasonledger_core.repo_files import read_repo_text


class LocusSources:
    """Reads each repository file once, however many loci name it."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._spans: dict[str, list[SymbolSpan] | None] = {}

    def spans(self, path: str) -> list[SymbolSpan] | None:
        if path not in self._spans:
            source = read_repo_text(self._root, path)
            self._spans[path] = None if source is None else extract_symbols(source, path)
        return self._spans[path]


def _unique_symbol_at(spans: list[SymbolSpan], line: int) -> str | None:
    matches = [span for span in spans if span.start <= line <= span.end]
    if not matches:
        return None
    name = min(matches, key=lambda span: span.end - span.start).name
    return name if sum(span.name == name for span in spans) == 1 else None


def anchor_line_loci(loci: list[str], sources: LocusSources) -> list[str]:
    """Upgrade ``path:line`` loci to ``path::symbol`` where the line names one unique symbol."""
    anchored: list[str] = []
    for locus in loci:
        path, separator, line_text = locus.rpartition(":")
        readable = separator and line_text.isdigit() and supports(path)
        spans = sources.spans(path) if readable else None
        symbol = _unique_symbol_at(spans, int(line_text)) if spans else None
        anchored.append(f"{path}::{symbol}" if symbol is not None else locus)
    return anchored


def symbol_locus_warnings(loci: list[str], sources: LocusSources) -> list[str]:
    """Name ``path::symbol`` loci that `why` cannot resolve, or that cover several variants."""
    warnings: list[str] = []
    for locus in loci:
        path, separator, symbol = locus.partition("::")
        if not separator:
            continue
        if not supports(path):
            warnings.append(
                f"justifies {locus!r} names a symbol in a file type ReasonLedger cannot read "
                f"symbols from, so `reasonledger why {path}:<line>` will not find it; use "
                f"{path}:START-END instead"
            )
            continue
        count = sum(span.name == symbol for span in sources.spans(path) or [])
        if count > 1:
            warnings.append(
                f"justifies {locus!r} names {count} definitions of {symbol!r} (such as cfg "
                f"variants) and covers all of them; use {path}:START-END to name just one"
            )
    return warnings
