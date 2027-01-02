"""What the ledger view says about one record: the summary of a proposal or of a decision."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, datetime

from pydantic import BaseModel

from whypart_core.decisions.format import decision_filename
from whypart_core.decisions.review_date import review_due
from whypart_core.models.decision import DecisionRecord
from whypart_core.views.review_need import DescribedReason


class ProposalSummary(BaseModel):
    id: str
    context: str | None
    choice: str | None
    source_ref: str | None
    extracted_by: str | None
    extracted_at: datetime | None
    supersedes: str | None = None
    has_conflict: bool = False  # in a pair a judge called a conflict


class DecisionSummary(BaseModel):
    id: str
    status: str
    context: str | None
    choice: str | None
    oversight: str
    proposed_by: str | None = None
    confirmed_by: str | None
    confirmed_at: datetime | None = None
    # Who and when, for every transition a reviewer may be asked to trust.
    ai_tool: str | None = None
    model: str | None = None
    effort: str | None = None
    recorded_at: datetime | None = None
    # True when recorded_at is the commit that added the file, not a date in the record.
    recorded_at_from_git: bool = False
    approved_by: str | None = None
    approved_at: datetime | None = None
    retired_by: str | None = None
    retired_at: datetime | None = None
    retired_reason: str | None = None
    superseded_by: str | None = None
    # Set only when a person chose between two decisions; a successor written to replace
    # this one carries its own recorder and date.
    superseded_decided_by: str | None = None
    superseded_at: datetime | None = None
    superseded_reason: str | None = None
    owner: str | None = None
    review_by: date | None = None
    review_due: bool = False
    narrows: list[str] = []
    narrowed_by: list[str] = []
    justifies: list[str]
    watchers: list[str]
    # What a reviewer vouches for beyond the choice: carried so a surface can show
    # them at the moment of approval instead of sending the reviewer to the file.
    assumptions: list[str] = []
    alternatives_rejected: list[str] = []
    # Why a person would be asked; kept at every level. ``needs_review`` follows the level.
    review_reasons: list[DescribedReason] = []
    needs_review: bool = False


def proposal_summary(
    record: DecisionRecord, conflicted_ids: set[str] | None = None
) -> ProposalSummary:
    fm = record.frontmatter
    return ProposalSummary(
        id=fm.id,
        context=fm.context,
        choice=fm.choice,
        source_ref=fm.source_ref,
        extracted_by=fm.extracted_by,
        extracted_at=fm.extracted_at,
        supersedes=fm.supersedes,
        has_conflict=fm.id in (conflicted_ids or set()),
    )


def decision_summary(
    record: DecisionRecord,
    git_dates: Mapping[str, datetime] | None = None,
    successors: Mapping[str, str] | None = None,
    *,
    narrowed_by: Sequence[str] = (),
    reasons: Sequence[DescribedReason] = (),
    needs_review: bool = False,
) -> DecisionSummary:
    fm = record.frontmatter
    git_date = None if fm.recorded_at else (git_dates or {}).get(decision_filename(fm.id))
    return DecisionSummary(
        ai_tool=fm.ai_tool,
        model=fm.model,
        effort=fm.effort,
        recorded_at=fm.recorded_at or git_date,
        recorded_at_from_git=git_date is not None,
        approved_by=fm.approved_by,
        approved_at=fm.approved_at,
        retired_by=fm.retired_by,
        retired_at=fm.retired_at,
        retired_reason=fm.retired_reason,
        superseded_by=(successors or {}).get(fm.id),
        superseded_decided_by=fm.superseded_decided_by,
        superseded_at=fm.superseded_at,
        superseded_reason=fm.superseded_reason,
        owner=fm.owner,
        review_by=fm.review_by,
        review_due=review_due(record),
        narrows=list(fm.narrows or []),
        narrowed_by=list(narrowed_by),
        id=fm.id,
        status=fm.status.value,
        context=fm.context,
        choice=fm.choice,
        oversight=fm.oversight.value,
        proposed_by=fm.proposed_by.value if fm.proposed_by else None,
        confirmed_by=fm.confirmed_by,
        confirmed_at=fm.confirmed_at,
        justifies=list(fm.justifies),
        watchers=list(fm.watchers),
        assumptions=list(fm.assumptions),
        alternatives_rejected=list(fm.alternatives_rejected),
        review_reasons=list(reasons),
        needs_review=needs_review,
    )
