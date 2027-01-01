"""Read-only projections of a repo's ``.whypart/`` state (S13).

``build_ledger_view`` is the single projection the status CLI, the local UI
(S14), and the org panel (S16) all consume. Views never mutate ledger files (finding what
later code built on keeps a rebuildable cache under ``.whypart/cache/``): staleness
derived from ``watch_values`` is display-level only, and related decisions are
read from committed verdicts — the view never calls a model (see ``reasoning.judge``).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from pydantic import BaseModel

from whypart_core.decisions import load_decisions_from_dir, superseded_by_map
from whypart_core.decisions.format import DECISIONS_DIR
from whypart_core.decisions.narrowing import narrowed_by_map
from whypart_core.importer.propose import PROPOSED_DIR
from whypart_core.models.decision import (
    OUT_OF_FORCE,
    DecisionOversight,
    DecisionProposer,
    DecisionRecord,
    DecisionStatus,
    in_force,
)
from whypart_core.models.reasoning import Conflict, ConflictWithDetails, WatcherStatus
from whypart_core.reasoning.anchors import (
    ANCHOR_LOST,
    ANCHOR_MOVED,
    MISSING_FILE,
    MISSING_SYMBOL,
    drifted_loci,
    locus_problem,
)
from whypart_core.reasoning.cache import CachingEmbedder
from whypart_core.reasoning.conflict_config import (
    EmbedderStatus,
    resolve_conflict_embedder_with_status,
)
from whypart_core.reasoning.embeddings import Embedder
from whypart_core.reasoning.related import VerdictSource
from whypart_core.reasoning.verdicts import relate_in_repo
from whypart_core.reasoning.watchers import WatcherConditionError, rebuild_watchers
from whypart_core.review_level import LEVEL_MEANINGS, ReviewLevel
from whypart_core.sync.repo import first_commit_dates
from whypart_core.views.related_view import project_related, with_details
from whypart_core.views.review_metrics import note_flagged
from whypart_core.views.review_need import review_queue
from whypart_core.views.summaries import (
    DecisionSummary,
    ProposalSummary,
    decision_summary,
    proposal_summary,
)

# Watcher display status when no source value is available for its metric.
WATCHER_STATUS_UNKNOWN = "unknown"


_MISSING_REASONS = frozenset({MISSING_FILE, MISSING_SYMBOL})


class OrphanView(BaseModel):
    """A `justifies` locus whose file or anchored symbol is no longer present."""

    decision_id: str
    locus: str
    reason: str  # missing_file | missing_symbol | anchor_moved | anchor_lost
    # Decisions still in force that explain code beside the lost locus (same file, or for a
    # missing file the same directory): where the replacement reasoning is most likely found.
    candidates: list[str] = []


class WatcherView(BaseModel):
    decision_id: str
    condition: str
    status: str  # healthy | drifting | stale | unknown
    last_value: float | None


class LedgerView(BaseModel):
    root: str
    generated_at: datetime
    proposals: list[ProposalSummary]
    decisions: list[DecisionSummary]
    stale: list[DecisionSummary]
    orphaned: list[OrphanView]
    watchers: list[WatcherView]
    # Pairs a judge called conflicts; `related` holds the rest of the shortlist
    # (judged compatible, or not judged yet). Each list also comes with both
    # decisions' details, so the UI can show what each side says.
    conflicts: list[Conflict]
    conflicts_with_details: list[ConflictWithDetails]
    related: list[Conflict] = []
    related_with_details: list[ConflictWithDetails] = []
    counts: dict[str, int]
    # This checkout's review level, what could not be read, and what each level asks.
    review_level: ReviewLevel
    review_warnings: list[str] = []
    review_levels: dict[ReviewLevel, str]
    # Set only when this build resolved the embedder from repo config; a caller that
    # injects its own embedder already knows what it is running on.
    embedder: EmbedderStatus | None = None


def shared_dump(view: LedgerView) -> dict[str, object]:
    """The view as JSON data for a file that will be passed around.

    Why a decision is flagged is the same for everyone and stays. What follows from one
    person's review level is left out, so the file does not depend on who made it.
    """
    mine = {"needs_review": True}
    return view.model_dump(
        mode="json",
        exclude={
            "review_level": True,
            "review_warnings": True,
            "review_levels": True,
            "counts": {"needs_review", "unreviewed"},
            "decisions": {"__all__": mine},
            "stale": {"__all__": mine},
        },
    )


def _count_proposed_by(records: list[DecisionRecord], proposer: DecisionProposer) -> int:
    return sum(1 for r in records if r.frontmatter.proposed_by is proposer)


def _locus_file(locus: str) -> str:
    """The path part of a ``path::symbol`` or ``path:START-END`` locus."""
    file_part, separator, _ = locus.partition("::")
    return (file_part if separator else locus.rpartition(":")[0] or locus).strip()


def _candidates(
    record: DecisionRecord, locus: str, reason: str, in_force: list[DecisionRecord]
) -> list[str]:
    """Other decisions in force on the same file, or in its directory if the file is gone."""
    lost = _locus_file(locus)
    near = PurePosixPath(lost).parent if reason == MISSING_FILE else None
    found = []
    for other in in_force:
        if other.frontmatter.id == record.frontmatter.id:
            continue
        for other_locus in other.frontmatter.justifies:
            path = _locus_file(other_locus)
            if path == lost or (near is not None and PurePosixPath(path).parent == near):
                found.append(other.frontmatter.id)
                break
    return found


def _orphan_views(records: list[DecisionRecord], root: Path) -> list[OrphanView]:
    """Loci pointing at missing files or symbols, and line anchors that moved or were lost.

    Only decisions in force are listed: a retired or superseded one is history, and its
    code being gone is expected rather than something to act on.
    """
    live = [r for r in records if in_force(r.frontmatter.status, r.frontmatter.oversight)]
    orphans: list[OrphanView] = []
    lines_cache: dict[str, list[str] | None] = {}
    for record in live:
        found = list(drifted_loci(root, record, lines_cache))
        found.extend(
            (locus, problem)
            for locus in record.frontmatter.justifies
            if (problem := locus_problem(root, locus))
        )
        orphans.extend(
            OrphanView(
                decision_id=record.frontmatter.id,
                locus=locus,
                reason=reason,
                candidates=_candidates(record, locus, reason, live),
            )
            for locus, reason in found
        )
    orphans.sort(key=lambda orphan: (orphan.decision_id, orphan.locus))
    return orphans


def _load_sorted(directory: Path) -> list[DecisionRecord]:
    if not directory.is_dir():
        return []
    records = load_decisions_from_dir(directory)
    return sorted(records, key=lambda r: r.frontmatter.id)


def _watcher_views(
    records: list[DecisionRecord],
    values: Mapping[str, float],
) -> tuple[list[WatcherView], set[str]]:
    """Derive display watcher state; unknown metrics stay 'unknown', never stale."""
    views: list[WatcherView] = []
    display_stale_ids: set[str] = set()
    for record in records:
        if not record.frontmatter.watchers:
            continue
        try:
            watchers = rebuild_watchers(record, values)
        except WatcherConditionError:
            views.extend(
                WatcherView(
                    decision_id=record.frontmatter.id,
                    condition=raw,
                    status=WATCHER_STATUS_UNKNOWN,
                    last_value=None,
                )
                for raw in record.frontmatter.watchers
            )
            continue
        for watcher in watchers:
            no_value = watcher.last_value is None
            views.append(
                WatcherView(
                    decision_id=watcher.decision_id,
                    condition=watcher.condition,
                    status=WATCHER_STATUS_UNKNOWN if no_value else watcher.status.value,
                    last_value=watcher.last_value,
                )
            )
            if not no_value and watcher.status == WatcherStatus.STALE:
                display_stale_ids.add(watcher.decision_id)
    views.sort(key=lambda w: (w.decision_id, w.condition))
    return views, display_stale_ids


def build_ledger_view(
    root: Path,
    *,
    watch_values: Mapping[str, float] | None = None,
    embedder: Embedder | None = None,
    verdicts: VerdictSource | None = None,
) -> LedgerView:
    """Project the repo's decision lifecycle. Writes no ledger file."""
    proposal_records = _load_sorted(root / PROPOSED_DIR)
    ledger_records = _load_sorted(root / DECISIONS_DIR)

    watcher_views, display_stale_ids = _watcher_views(ledger_records, watch_values or {})
    orphan_views = _orphan_views(ledger_records, root)

    stale_records = [
        record
        for record in ledger_records
        if record.frontmatter.status == DecisionStatus.STALE
        or record.frontmatter.id in display_stale_ids
    ]

    all_records = proposal_records + ledger_records
    pairs: list[Conflict] = []
    embedder_status: EmbedderStatus | None = None
    if len(all_records) >= 2:
        if embedder is None:
            embedder, embedder_status = resolve_conflict_embedder_with_status(root)
        # Memory memo only here — per-vector disk writes dominate cold builds at
        # ledger scale; interactive callers already sit behind build_ledger_view_cached.
        pairs = relate_in_repo(
            root, all_records, embedder=CachingEmbedder(embedder), verdicts=verdicts
        )
    projection = project_related(pairs, all_records, root)
    conflicts = projection.conflicts

    # Older records carry no date of their own; git knows when each file was added.
    undated = any(record.frontmatter.recorded_at is None for record in ledger_records)
    git_dates = first_commit_dates(root, DECISIONS_DIR) if undated else {}
    successors = superseded_by_map(ledger_records)
    narrowers = narrowed_by_map(ledger_records)
    queue = review_queue(root, ledger_records)
    note_flagged(root, queue.reasons, queue.level)
    decisions = [
        decision_summary(
            record,
            git_dates,
            successors,
            narrowed_by=[r.frontmatter.id for r in narrowers.get(record.frontmatter.id, [])],
            reasons=queue.reasons.get(record.frontmatter.id, []),
            needs_review=record.frontmatter.id in queue.asked,
        )
        for record in ledger_records
    ]

    # Build set of proposal IDs involved in conflicts for UI marking
    conflicted_ids: set[str] = set()
    for conflict in conflicts:
        conflicted_ids.add(conflict.decision_a)
        conflicted_ids.add(conflict.decision_b)

    counts = {
        "proposed": len(proposal_records),
        "confirmed": sum(
            1 for r in ledger_records if r.frontmatter.status == DecisionStatus.CONFIRMED
        ),
        "active": sum(1 for r in ledger_records if r.frontmatter.status == DecisionStatus.ACTIVE),
        "superseded": sum(
            1 for r in ledger_records if r.frontmatter.status == DecisionStatus.SUPERSEDED
        ),
        "retired": sum(1 for r in ledger_records if r.frontmatter.status == DecisionStatus.RETIRED),
        "pending_approval": sum(
            1
            for r in ledger_records
            if r.frontmatter.oversight is DecisionOversight.PENDING
            and r.frontmatter.status not in OUT_OF_FORCE
        ),
        "needs_review": len(queue.asked),
        "unreviewed": len(queue.unreviewed),
        "agreed": _count_proposed_by(ledger_records, DecisionProposer.HUMAN),
        "recommended": _count_proposed_by(ledger_records, DecisionProposer.AI),
        "stale": len(stale_records),
        "orphaned": sum(1 for o in orphan_views if o.reason in _MISSING_REASONS),
        "moved_anchors": sum(1 for o in orphan_views if o.reason == ANCHOR_MOVED),
        "lost_anchors": sum(1 for o in orphan_views if o.reason == ANCHOR_LOST),
        "conflicts": len(conflicts),
        "related": len(projection.related),
        "unverified": projection.unverified,
        "dismissed": projection.dismissed,
        "reopened": projection.reopened,
    }
    return LedgerView(
        root=str(root),
        generated_at=datetime.now(UTC),
        proposals=[proposal_summary(record, conflicted_ids) for record in proposal_records],
        decisions=decisions,
        stale=[
            decision_summary(record, reasons=queue.reasons.get(record.frontmatter.id, []))
            for record in stale_records
        ],
        orphaned=orphan_views,
        watchers=watcher_views,
        conflicts=conflicts,
        conflicts_with_details=with_details(conflicts, all_records),
        related=projection.related,
        related_with_details=with_details(projection.related, all_records),
        counts=counts,
        review_level=queue.level,
        review_warnings=list(queue.warnings),
        review_levels=LEVEL_MEANINGS,
        embedder=embedder_status,
    )
