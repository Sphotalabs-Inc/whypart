"""What ``whypart status`` says about the decisions waiting on a person."""

from __future__ import annotations

from datetime import datetime

from whypart_core.views import DecisionSummary, LedgerView

# A terminal note, not the queue: `whypart ui` holds the whole list.
REVIEW_LINES_SHOWN = 10


def _longest_waiting_first(decision: DecisionSummary) -> tuple[bool, datetime | None, str]:
    """As in the Review tab: oldest first, records with no date last."""
    return (decision.recorded_at is None, decision.recorded_at, decision.id)


def print_review_note(view: LedgerView) -> None:
    for warning in view.review_warnings:
        print(f"warning: {warning}")
    needed, unreviewed = view.counts["needs_review"], view.counts["unreviewed"]
    if not needed and not unreviewed:
        return
    rest = ""
    if unreviewed:
        rest = f"; {unreviewed}{' more' if needed else ''} are unreviewed"
    level = view.review_level.value
    print(f"note: {needed} decision(s) need your review (level: {level}){rest}")
    asked = sorted((d for d in view.decisions if d.needs_review), key=_longest_waiting_first)
    for decision in asked[:REVIEW_LINES_SHOWN]:
        why = "; ".join(reason.text for reason in decision.review_reasons)
        print(f"  {decision.id}  {why or f'asked about because your level is {level}'}")
    if len(asked) > REVIEW_LINES_SHOWN:
        print(f"  and {len(asked) - REVIEW_LINES_SHOWN} more")
