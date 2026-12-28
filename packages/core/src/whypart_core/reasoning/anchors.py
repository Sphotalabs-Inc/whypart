"""Whether a decision's anchor still points at something.

Only the file part is checked, never the line span: lines move constantly and flagging that would
be noise. A symbol anchor is checked when an extractor exists for the language; the extractors are
conservative (top-level functions and classes only), so a symbol they miss is looked for among every
declared name before it is called missing; when that is unsure too, the anchor is not flagged.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from whypart_core.decisions.fingerprint import (
    Drift,
    parse_line_locus,
    read_lines,
    resolve_anchor,
)
from whypart_core.models.decision import DecisionRecord
from whypart_core.reasoning.symbols import (
    declared_names,
    extract_symbols,
    supports,
    symbol_exists,
)
from whypart_core.repo_files import read_repo_text, resolves_inside

MISSING_FILE = "missing_file"
MISSING_SYMBOL = "missing_symbol"
UNVERIFIABLE = "unverifiable"
ANCHOR_MOVED = "anchor_moved"
ANCHOR_LOST = "anchor_lost"
# A line range that runs past the last line of its file.
PAST_END = "past_end"


def split_locus(locus: str) -> tuple[str, str | None]:
    """``(file part, symbol)`` of a locus; the symbol is None for a path or ``path:START-END``."""
    file_part, separator, symbol = locus.partition("::")
    if not separator:
        return (locus.rpartition(":")[0] or locus).strip(), None
    return file_part.strip(), symbol


def names_no_file(root: Path, file_part: str) -> bool:
    """Whether ``file_part`` is no file in the repo: absent, or resolving outside it."""
    path = root / file_part
    return not path.exists() or not resolves_inside(root.resolve(), path)


def symbol_status(source: str, symbol: str, path: str) -> str | None:
    """``missing_symbol``, ``unverifiable`` (no extractor can tell), or None when it is there."""
    if symbol_exists(source, symbol, path):
        return None
    declared = declared_names(source, path)
    if declared is None:
        return UNVERIFIABLE
    return None if symbol.rpartition(".")[2] in declared else MISSING_SYMBOL


def missing_symbols(source: str, symbols: Iterable[str], path: str) -> set[str]:
    """Those of ``symbols`` that `symbol_status` calls missing, reading ``source`` once."""
    declared = declared_names(source, path)
    if declared is None:
        return set()
    spanned = {span.name for span in extract_symbols(source, path)}
    return {s for s in symbols if s not in spanned and s.rpartition(".")[2] not in declared}


def locus_problem(root: Path, locus: str) -> str | None:
    """``missing_file`` or ``missing_symbol`` when the anchor points at nothing, else ``None``.

    Silent when unsure: this flags anchors already in the ledger, where a false alarm is noise.
    Recording a new one warns about the unsure case too (see ``symbol_loci``).
    """
    file_part, symbol = split_locus(locus)
    if not file_part:
        return None
    # A locus that resolves outside the repo names no file in it, wherever it points.
    if names_no_file(root, file_part):
        return MISSING_FILE
    if symbol is None or not supports(file_part):
        return None
    source = read_repo_text(root, file_part)
    if source is None:
        return None
    return MISSING_SYMBOL if symbol_status(source, symbol, file_part) == MISSING_SYMBOL else None


def drifted_loci(
    root: Path, record: DecisionRecord, lines_cache: dict[str, list[str] | None]
) -> list[tuple[str, str]]:
    """``(locus, anchor_moved | anchor_lost | past_end)`` for line anchors that no longer hold.

    A range with no fingerprint, or whose fingerprinted lines are intact, is still ``past_end``
    when it runs beyond the file. Reads each file once through ``lines_cache``; never writes.
    """
    hashes = record.frontmatter.anchor_hashes or {}
    drifted: list[tuple[str, str]] = []
    for locus in record.frontmatter.justifies:
        parsed = parse_line_locus(locus)
        if parsed is None:
            continue
        path, start, end = parsed
        if path not in lines_cache:
            lines_cache[path] = read_lines(root, path)
        lines = lines_cache[path]
        if lines is None:
            continue  # a missing file is reported as orphaned, not as drift
        stored = hashes.get(locus)
        state = Drift.INTACT if stored is None else resolve_anchor(lines, start, end, stored).state
        if state is not Drift.INTACT:
            drifted.append((locus, ANCHOR_MOVED if state is Drift.MOVED else ANCHOR_LOST))
        elif end > len(lines):
            drifted.append((locus, PAST_END))
    return drifted
