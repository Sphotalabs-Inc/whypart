"""Which pending decisions a person is asked about, and why.

A queue of every pending record becomes a chore or gets rubber-stamped, so a person is asked
only when there is a reason that can be stated: the record replaces or narrows a decision still in
force, it touches a path the team's policy or the built-in list marks as sensitive, a judge found
it clashes with another, or later code was built on it. Every reason comes from the team's files,
the record's own links and anchors, or the repository: the agent never rates its own impact.

Computed when read and never written to a record, so a change to the rules changes the list at
once. Everything else stays ``pending``: it guides agents as before and can be reviewed any time.
"""

from __future__ import annotations

import fnmatch
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel

from whypart_core.models.decision import (
    DecisionOversight,
    DecisionRecord,
    DecisionStatus,
    in_force,
)
from whypart_core.models.policy import PolicyRule, ViolationAction
from whypart_core.models.review import ReviewKind
from whypart_core.policy.evaluate import paths_match
from whypart_core.policy.parse import DEFAULT_POLICY_PATH, PolicyParseError, parse_policy_yaml
from whypart_core.reasoning.anchors import split_locus
from whypart_core.reasoning.built_on import built_on
from whypart_core.reasoning.verdicts import standing_conflicts
from whypart_core.repo_files import read_repo_text
from whypart_core.review_level import ReviewLevel, read_review_level

# Matched against the file part of each anchor, lower-cased. Adds to the team's rules.
SENSITIVE_PATHS = (
    "*auth*",
    "*login*",
    "*password*",
    "*secret*",
    "*credential*",
    "*token*",
    "*crypt*",
    "*consent*",
    "*privacy*",
    "*security*",
    "*permission*",
    "*payment*",
    "*billing*",
    "*migration*",
    ".github/workflows/*",
)

# Proposals are not in force yet and have their own step (`confirm`).
_NOT_IN_LEDGER = frozenset({DecisionStatus.PROPOSED, DecisionStatus.CONFIRMED})


# What no review level leaves out: a replacement, a clash, and whatever the team asks for.
# Sensitive paths and "built on" are the two a person can turn off.
_ALWAYS_ASKED = frozenset(
    {
        ReviewKind.POLICY_UNREADABLE,
        ReviewKind.REPLACES,
        ReviewKind.NARROWS,
        ReviewKind.POLICY_PATH,
        ReviewKind.CONFLICT,
    }
)


class ReviewReason(BaseModel):
    kind: ReviewKind
    # What to look at: a decision id, a path, a rule and path, or the policy parse error.
    # For built_on, the file that uses what the decision explains.
    detail: str


class DescribedReason(ReviewReason):
    """A reason with the sentence a person reads, so no surface words it differently."""

    text: str


def _describe(reason: ReviewReason) -> DescribedReason:
    detail = reason.detail
    rule, _, path = detail.partition(": ")
    text = {
        ReviewKind.POLICY_UNREADABLE: "the team's policy file cannot be read",
        ReviewKind.REPLACES: f"replaces {detail}",
        ReviewKind.NARROWS: f"narrows {detail}",
        ReviewKind.POLICY_PATH: (
            f"touches {path} (your rule {rule})" if path else f"asked for by your rule {rule}"
        ),
        ReviewKind.SENSITIVE_PATH: f"touches {detail} (sensitive path)",
        ReviewKind.CONFLICT: f"conflicts with {detail}",
        ReviewKind.BUILT_ON: f"built on by {detail}",
    }[reason.kind]
    return DescribedReason(kind=reason.kind, detail=detail, text=text)


def awaiting_verdict(record: DecisionRecord) -> bool:
    """A record in the ledger, still in force, that no person has given a verdict on."""
    fm = record.frontmatter
    return (
        fm.oversight == DecisionOversight.PENDING
        and fm.status not in _NOT_IN_LEDGER
        and in_force(fm.status, fm.oversight)
    )


def _review_rules(root: Path) -> tuple[list[PolicyRule], str | None]:
    """The policy rules that ask for a person, or the error that stopped them being read.

    A catch-all warning, as in the starter file, would ask about everything, so a rule with no
    paths counts only when it fails a check.
    """
    path = root / DEFAULT_POLICY_PATH
    if not path.exists() and not path.is_symlink():
        return [], None
    text = read_repo_text(root, DEFAULT_POLICY_PATH.as_posix())
    if text is None:
        return [], f"cannot read {DEFAULT_POLICY_PATH.as_posix()}"
    try:
        policy = parse_policy_yaml(text)
    except PolicyParseError as exc:
        return [], str(exc)
    return [
        rule
        for rule in policy.rules
        if rule.require.oversight is not None
        and (rule.when.paths or rule.on_violation == ViolationAction.FAIL)
    ], None


def _path_reasons(paths: list[str], rules: list[PolicyRule]) -> list[ReviewReason]:
    reasons: list[ReviewReason] = []
    for rule in rules:
        if not rule.when.paths:
            reasons.append(ReviewReason(kind=ReviewKind.POLICY_PATH, detail=rule.id))
            continue
        matched = next((p for p in paths if paths_match([p], rule.when.paths)), None)
        if matched is not None:
            detail = f"{rule.id}: {matched}"
            reasons.append(ReviewReason(kind=ReviewKind.POLICY_PATH, detail=detail))
    sensitive = next(
        (
            path
            for path in paths
            if any(fnmatch.fnmatchcase(path.lower(), pattern) for pattern in SENSITIVE_PATHS)
        ),
        None,
    )
    if sensitive is not None:
        reasons.append(ReviewReason(kind=ReviewKind.SENSITIVE_PATH, detail=sensitive))
    return reasons


def asked_at(level: ReviewLevel, reasons: Sequence[ReviewReason]) -> bool:
    """Whether a record awaiting a verdict, with these reasons, is put to a person."""
    if level == ReviewLevel.ALL:
        return True
    if level == ReviewLevel.STANDARD:
        return bool(reasons)
    return any(reason.kind in _ALWAYS_ASKED for reason in reasons)


def _standing_reasons(
    root: Path, records: Sequence[DecisionRecord], waiting: Sequence[DecisionRecord]
) -> dict[str, list[ReviewReason]]:
    """The reasons that hold as soon as a record exists: everything but "built on"."""
    rules, policy_error = _review_rules(root)
    by_id = {record.frontmatter.id: record.frontmatter for record in records}
    conflicts = standing_conflicts(root, records)
    found: dict[str, list[ReviewReason]] = {}
    for record in waiting:
        fm = record.frontmatter
        reasons: list[ReviewReason] = []
        if policy_error is not None:
            reasons.append(ReviewReason(kind=ReviewKind.POLICY_UNREADABLE, detail=policy_error))
        old = by_id.get(fm.supersedes) if fm.supersedes else None
        if old is not None and in_force(old.status, old.oversight):
            reasons.append(ReviewReason(kind=ReviewKind.REPLACES, detail=old.id))
        for target in fm.narrows or []:
            narrowed = by_id.get(target)
            if narrowed is not None and in_force(narrowed.status, narrowed.oversight):
                reasons.append(ReviewReason(kind=ReviewKind.NARROWS, detail=target))
        reasons += _path_reasons([split_locus(locus)[0] for locus in fm.justifies], rules)
        reasons += [
            ReviewReason(kind=ReviewKind.CONFLICT, detail=peer.id)
            for peer in conflicts.get(fm.id, [])
        ]
        if reasons:
            found[fm.id] = reasons
    return found


def review_reasons(root: Path, records: Sequence[DecisionRecord]) -> dict[str, list[ReviewReason]]:
    """Decision id -> why a person is asked about it. A record with no reason is left out."""
    waiting = [record for record in records if awaiting_verdict(record)]
    if not waiting:
        return {}
    found = _standing_reasons(root, records, waiting)
    for decision_id, path in built_on(root, waiting).items():
        reason = ReviewReason(kind=ReviewKind.BUILT_ON, detail=path)
        found.setdefault(decision_id, []).append(reason)
    return found


def reasons_when_recorded(
    root: Path, records: Sequence[DecisionRecord], decision_id: str
) -> list[ReviewReason]:
    """Why a record just written is put to a person. Nothing can have built on it yet."""
    mine = [r for r in records if r.frontmatter.id == decision_id and awaiting_verdict(r)]
    if not mine:
        return []
    return _standing_reasons(root, records, mine).get(decision_id, [])


@dataclass(frozen=True)
class ReviewQueue:
    """One checkout's pending decisions: the ones its person is asked about, and the rest."""

    level: ReviewLevel
    warnings: tuple[str, ...]  # a level or policy file that could not be read
    reasons: dict[str, list[DescribedReason]]
    asked: frozenset[str]
    unreviewed: frozenset[str]


def review_queue(root: Path, records: Sequence[DecisionRecord]) -> ReviewQueue:
    """Split the records awaiting a verdict at the level set here. Reads git history once."""
    level, warning = read_review_level(root)
    reasons = {
        decision_id: [_describe(reason) for reason in found]
        for decision_id, found in review_reasons(root, records).items()
    }
    warnings = [warning] if warning else []
    # Said once here, not once per decision.
    warnings += sorted(
        {
            f"the policy file cannot be read, so every pending decision is asked about: {r.detail}"
            for found in reasons.values()
            for r in found
            if r.kind == ReviewKind.POLICY_UNREADABLE
        }
    )
    waiting = {r.frontmatter.id for r in records if awaiting_verdict(r)}
    asked = frozenset(i for i in waiting if asked_at(level, reasons.get(i, [])))
    return ReviewQueue(level, tuple(warnings), reasons, asked, frozenset(waiting - asked))
