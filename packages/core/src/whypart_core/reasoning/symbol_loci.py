"""What a decision's loci will resolve to, settled when the decision is recorded.

A ``path:line`` locus is upgraded to ``path::symbol`` only when that name has exactly one span in
the file: a line inside one ``cfg`` variant, or a Python setter that shares its getter's name,
keeps its fingerprinted line range, because the shared name would also cover code the line does
not point at. A locus earns a warning when its file does not exist, when a ``path::symbol`` names
nothing in the file or an extractor cannot tell, when `why` cannot resolve symbols in that file
type, or when the symbol names several spans and so covers all of them.
"""

from __future__ import annotations

from pathlib import Path

from whypart_core.decisions.fingerprint import parse_line_locus
from whypart_core.reasoning.anchors import (
    MISSING_SYMBOL,
    UNVERIFIABLE,
    names_no_file,
    split_locus,
    symbol_status,
)
from whypart_core.reasoning.symbols import SymbolSpan, extract_symbols, supports
from whypart_core.repo_files import read_repo_text


class LocusSources:
    """Reads each repository file once, however many loci name it."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._sources: dict[str, str | None] = {}
        self._spans: dict[str, list[SymbolSpan] | None] = {}

    def source(self, path: str) -> str | None:
        if path not in self._sources:
            self._sources[path] = read_repo_text(self.root, path)
        return self._sources[path]

    def spans(self, path: str) -> list[SymbolSpan] | None:
        if path not in self._spans:
            source = self.source(path)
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


def _symbol_warning(locus: str, path: str, symbol: str, sources: LocusSources) -> str | None:
    if not supports(path):
        return (
            f"justifies {locus!r} names a symbol in a file type whypart cannot read "
            f"symbols from, so `whypart why {path}:<line>` will not find it; use "
            f"{path}:START-END instead"
        )
    spans = sources.spans(path) or []
    dotted = sorted({span.name for span in spans if span.name.endswith(f".{symbol}")})
    if dotted and all(span.name != symbol for span in spans):
        names = " or ".join(f"{path}::{name}" for name in dotted)
        return (
            f"justifies {locus!r}: {path} declares {symbol!r} only inside another name; use {names}"
        )
    source = sources.source(path)
    status = UNVERIFIABLE if source is None else symbol_status(source, symbol, path)
    if status == MISSING_SYMBOL:
        return (
            f"justifies {locus!r} names {symbol!r}, which {path} does not declare; check the "
            "spelling, or use "
            f"{path}:START-END"
        )
    if status == UNVERIFIABLE:
        return (
            f"justifies {locus!r} could not be checked: whypart cannot tell whether {path} "
            f"declares {symbol!r}, so a typo here would go unnoticed; use {path}:START-END "
            "if it does not resolve in `whypart why`"
        )
    count = sum(span.name == symbol for span in spans)
    if count == 0:
        return (
            f"justifies {locus!r}: {symbol!r} is declared but whypart has no line span for it, "
            f"so a lookup by line will not find this decision; use {path}:START-END"
        )
    if count > 1:
        return (
            f"justifies {locus!r} names {count} definitions of {symbol!r} (such as cfg "
            f"variants) and covers all of them; use {path}:START-END to name just one"
        )
    return None


def _range_warning(locus: str, sources: LocusSources) -> str | None:
    parsed = parse_line_locus(locus)
    if parsed is None:
        return None
    path = parsed[0]
    source = sources.source(path)
    if source is None:
        return None
    total = len(source.splitlines())
    if parsed[2] <= total:
        return None
    return (
        f"justifies {locus!r} runs past the end of {path}, which has {total} line(s); "
        "a lookup by line will not find those lines, so check the range"
    )


def symbol_locus_warnings(loci: list[str], sources: LocusSources) -> list[str]:
    """Name loci that point at nothing, cannot be checked, or that `why` cannot resolve."""
    warnings: list[str] = []
    for locus in loci:
        path, symbol = split_locus(locus)
        if not path:
            continue
        if names_no_file(sources.root, path):
            warnings.append(
                f"justifies {locus!r} names {path}, which is not a file in this repository; "
                "check the path, relative to the project root"
            )
        elif symbol is not None:
            if warning := _symbol_warning(locus, path, symbol, sources):
                warnings.append(warning)
        elif warning := _range_warning(locus, sources):
            warnings.append(warning)
    return warnings
