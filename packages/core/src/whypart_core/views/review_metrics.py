"""Count what people were asked about and what they answered, on their own machine only.

Two questions decide whether the triggers are right: how often a record is flagged, and whether
people ever reject or change a flagged one. A verdict is joined to its flags by decision id.
Everything written is an id or one of a fixed set of words, and nothing is written unless the
repository has opted in to local metrics.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path

from whypart_core.decisions import load_decisions_from_dir
from whypart_core.decisions.format import DECISIONS_DIR
from whypart_core.decisions.service import approve_decision
from whypart_core.metrics import MetricEvent, emit, emit_new, metrics_enabled
from whypart_core.models.decision import DecisionOversight, DecisionRecord
from whypart_core.review_level import ReviewLevel, read_review_level
from whypart_core.views.review_need import ReviewReason, review_reasons


def note_flagged(
    root: Path, reasons: Mapping[str, Sequence[ReviewReason]], level: ReviewLevel
) -> None:
    """Count each decision's reasons the first time they are seen, however often it is shown."""
    emit_new(
        root,
        MetricEvent.REVIEW_FLAGGED,
        ("decision", "reason"),
        [
            {"decision": decision_id, "reason": reason.kind.value, "level": level.value}
            for decision_id, found in reasons.items()
            for reason in found
        ],
    )


def _reasons_for(root: Path, decision_id: str) -> list[ReviewReason]:
    """Why this record is flagged now; a verdict removes the answer, so ask before giving one."""
    if not metrics_enabled(root):
        return []
    try:
        records = load_decisions_from_dir(root / DECISIONS_DIR)
        return review_reasons(root, records).get(decision_id, [])
    except Exception:  # whatever is wrong elsewhere, counting must not stop a person's verdict
        return []


def give_verdict(
    decision_id: str,
    *,
    root: Path,
    verdict: DecisionOversight,
    approved_by: str,
    approved_at: datetime,
) -> DecisionRecord:
    """``approve_decision``, counted once it has succeeded."""
    reasons = _reasons_for(root, decision_id)
    record = approve_decision(
        decision_id,
        root=root,
        verdict=verdict,
        approved_by=approved_by,
        approved_at=approved_at,
    )
    level, _ = read_review_level(root)
    # A record can be flagged and answered without any surface having been opened.
    note_flagged(root, {decision_id: reasons}, level)
    emit(
        root,
        MetricEvent.VERDICT_GIVEN,
        decision=decision_id,
        verdict=verdict.value,
        level=level.value,
    )
    return record
