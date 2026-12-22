"""What taking a decision out of force leaves behind: the code it explained, and who still does.

Retiring (or superseding) a decision never touches code. What it can change is the record: a place
this decision explained may be left with no decision in force behind it. This answers that for each
place the decision names, so a person sees the effect before they give the verdict and can decide
what, if anything, to do about the code themselves.

A place counts as still explained when another decision in force reaches it through ``why``'s own
matching (symbol, line range or file). A decision whose anchor can no longer be found does not: it
still matches the file, but it no longer points at this code.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from whypart_core.decisions.fingerprint import parse_line_locus
from whypart_core.models.decision import DecisionRecord, in_force
from whypart_core.reasoning.why import MatchKind, WhyTarget, resolve_why, target_exists


class UnknownDecisionError(ValueError):
    """The decision is not in the records given."""


@dataclass(frozen=True)
class LocusImpact:
    """One place a decision explains, and the other decisions in force that still explain it."""

    locus: str
    covered_by: tuple[str, ...]
    # False when the file is gone: nothing is left unexplained, the code itself has moved on.
    file_exists: bool

    @property
    def left_unexplained(self) -> bool:
        return self.file_exists and not self.covered_by


def locus_target(locus: str) -> WhyTarget:
    """The ``why`` query for a locus: a symbol, a line range (at its first line) or a file."""
    path, separator, symbol = locus.partition("::")
    if separator:
        return WhyTarget(path=path, line=None, symbol=symbol)
    parsed = parse_line_locus(locus)
    if parsed is not None:
        return WhyTarget(path=parsed[0], line=parsed[1])
    return WhyTarget(path=locus, line=None)


def retire_impact(
    records: Sequence[DecisionRecord], decision_id: str, *, root: Path
) -> list[LocusImpact]:
    """For each place ``decision_id`` explains, who else in force still does. Read-only."""
    record = next((r for r in records if r.frontmatter.id == decision_id), None)
    if record is None:
        raise UnknownDecisionError(f"no decision {decision_id!r} in the ledger")
    others = [
        r
        for r in records
        if r.frontmatter.id != decision_id
        and in_force(r.frontmatter.status, r.frontmatter.oversight)
    ]
    impacts: list[LocusImpact] = []
    for locus in record.frontmatter.justifies:
        target = locus_target(locus)
        hits = resolve_why(others, target, root=root)
        covered = tuple(h.record.frontmatter.id for h in hits if h.match is not MatchKind.LOST)
        impacts.append(
            LocusImpact(locus=locus, covered_by=covered, file_exists=target_exists(root, target))
        )
    return impacts
