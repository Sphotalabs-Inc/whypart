"""A decision that changes part of an older one, without taking it out of force.

``supersedes`` replaces a whole record, so a later choice that only adds an exception had no link
to give and the older record read as fully current. ``narrows`` is that link. The other half,
"narrowed by", is worked out when read, so the older file is never rewritten.

A pending narrowing is shown too: it takes no authority away, and hiding it until approval would
leave agents following the older record as if nothing had changed.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel

from whypart_core.decisions.format import (
    DECISIONS_DIR,
    decision_filename,
    read_decision_file,
    write_decision_file,
)
from whypart_core.decisions.lifecycle import require_in_force
from whypart_core.models.decision import DecisionOversight, DecisionRecord, in_force
from whypart_core.privacy.pii_linter import lint_decision_text
from whypart_core.repo_files import contained_dir

# The most matches offered at once. Named so a busy function cannot flood an agent's context.
SAME_CODE_LIMIT = 8


class LinkError(ValueError):
    """The link cannot be recorded."""


class SameCode(BaseModel):
    """An older decision in force on a function or class a new one also explains."""

    record: DecisionRecord
    shared: list[str]


def check_narrows(record: DecisionRecord, *, root: Path, decisions_dir: Path | None = None) -> None:
    """Every narrowed id is another decision in force, and not the one being replaced."""
    fm = record.frontmatter
    for old in fm.narrows or []:
        if old == fm.id:
            raise LinkError(f"{old!r} cannot narrow itself")
        if old == fm.supersedes:
            raise LinkError(f"{old!r} is already replaced; it cannot also be narrowed")
        require_in_force(old, root=root, decisions_dir=decisions_dir)


def link_decision(
    decision_id: str,
    *,
    root: Path,
    narrows: Sequence[str] = (),
    supersedes: str | None = None,
    decisions_dir: Path | None = None,
) -> DecisionRecord:
    """Add a link to a record no person has judged yet. A verdict is never rewritten."""
    path = contained_dir(root, decisions_dir or DECISIONS_DIR) / decision_filename(decision_id)
    if not path.is_file():
        raise LinkError(f"no decision {decision_id!r} in the ledger")
    record = read_decision_file(path)
    fm = record.frontmatter
    if fm.oversight is not DecisionOversight.PENDING or not in_force(fm.status, fm.oversight):
        raise LinkError(f"{decision_id!r} is not pending; record a new decision instead")
    if not narrows and not supersedes:
        raise LinkError("name a decision it narrows or supersedes")
    if supersedes:
        if fm.supersedes and fm.supersedes != supersedes:
            raise LinkError(f"{decision_id!r} already supersedes {fm.supersedes!r}")
        if supersedes == decision_id:
            raise LinkError(f"{decision_id!r} cannot supersede itself")
        require_in_force(supersedes, root=root, decisions_dir=decisions_dir)
        fm.supersedes = supersedes
    fm.narrows = list(dict.fromkeys([*(fm.narrows or []), *narrows])) or None
    check_narrows(record, root=root, decisions_dir=decisions_dir)
    lint_decision_text(record)
    write_decision_file(path, record)
    return record


def narrowed_by_map(records: Sequence[DecisionRecord]) -> dict[str, list[DecisionRecord]]:
    """Old decision id -> the records in force that narrow it, oldest id first."""
    found: dict[str, list[DecisionRecord]] = {}
    for record in sorted(records, key=lambda r: r.frontmatter.id):
        fm = record.frontmatter
        if in_force(fm.status, fm.oversight):
            for old in fm.narrows or []:
                found.setdefault(old, []).append(record)
    return found


def _symbols(record: DecisionRecord) -> set[str]:
    return {locus for locus in record.frontmatter.justifies if "::" in locus}


def same_code(records: Sequence[DecisionRecord], decision_id: str) -> list[SameCode]:
    """Decisions in force sharing a ``path::symbol`` with this one and not yet linked to it.

    Most shared first, then newest. The caller reads them and decides which, if any, the new
    decision replaces or narrows: sharing code alone says neither.
    """
    mine = next((r for r in records if r.frontmatter.id == decision_id), None)
    if mine is None:
        return []
    symbols = _symbols(mine)
    linked = {decision_id, mine.frontmatter.supersedes, *(mine.frontmatter.narrows or [])}
    matches = [
        SameCode(record=r, shared=sorted(symbols & _symbols(r)))
        for r in records
        if r.frontmatter.id not in linked
        and in_force(r.frontmatter.status, r.frontmatter.oversight)
        and symbols & _symbols(r)
    ]
    matches.sort(key=lambda m: str(m.record.frontmatter.recorded_at or ""), reverse=True)
    matches.sort(key=lambda m: len(m.shared), reverse=True)
    return matches
