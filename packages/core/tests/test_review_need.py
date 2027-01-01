"""Which pending decisions a person is asked about, and why."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from whypart_core.models.decision import (
    AiTool,
    DecisionFrontmatter,
    DecisionOversight,
    DecisionRecord,
    DecisionStatus,
)
from whypart_core.models.reasoning import Severity
from whypart_core.reasoning.dismissals import add_dismissal, pair_fingerprint, pair_key
from whypart_core.reasoning.verdicts import StoredVerdict, write_verdicts
from whypart_core.review_level import ReviewLevel
from whypart_core.views.review_need import (
    SENSITIVE_PATHS,
    ReviewKind,
    ReviewReason,
    asked_at,
    reasons_when_recorded,
    review_reasons,
)

pytestmark = pytest.mark.phase_5

WHEN = datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)


def _record(decision_id: str, *justifies: str, **extra: object) -> DecisionRecord:
    fields: dict[str, object] = {
        "oversight": DecisionOversight.PENDING,
        "context": f"question {decision_id}",
        "choice": f"choice {decision_id}",
        **extra,
    }
    return DecisionRecord(
        frontmatter=DecisionFrontmatter(
            id=decision_id,
            ai_tool=AiTool.NONE,
            justifies=list(justifies),
            **fields,  # type: ignore[arg-type]
        ),
        body="",
    )


def _policy(root: Path, text: str) -> None:
    path = root / ".whypart" / "policy.yml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _kinds(root: Path, records: list[DecisionRecord]) -> dict[str, list[ReviewKind]]:
    return {
        decision_id: [reason.kind for reason in reasons]
        for decision_id, reasons in review_reasons(root, records).items()
    }


def test_a_plain_pending_decision_needs_no_review(tmp_path: Path) -> None:
    assert review_reasons(tmp_path, [_record("dec_a", "app/orders.py::total")]) == {}


@pytest.mark.parametrize(
    "locus",
    [
        "app/auth/session.py::open_session",
        "app/Billing.py:3-9",
        "db/migrations/0001.sql",
        ".github/workflows/ci.yml:1-4",
    ],
)
def test_a_sensitive_path_needs_review_whatever_its_case(tmp_path: Path, locus: str) -> None:
    reasons = review_reasons(tmp_path, [_record("dec_a", locus)])["dec_a"]
    assert [reason.kind for reason in reasons] == [ReviewKind.SENSITIVE_PATH]
    assert reasons[0].detail == locus.partition("::")[0].split(":")[0]


def test_only_the_path_of_an_anchor_is_matched_not_its_symbol(tmp_path: Path) -> None:
    assert review_reasons(tmp_path, [_record("dec_a", "app/orders.py::refresh_token")]) == {}


@pytest.mark.parametrize(
    "fields",
    [
        {"oversight": DecisionOversight.REVIEWED},
        {"oversight": DecisionOversight.REJECTED},
        {"status": DecisionStatus.RETIRED},
        {"status": DecisionStatus.SUPERSEDED},
        {"status": DecisionStatus.PROPOSED},
        {"status": DecisionStatus.CONFIRMED},
    ],
)
def test_only_pending_records_in_the_ledger_are_asked_about(
    tmp_path: Path, fields: dict[str, object]
) -> None:
    assert review_reasons(tmp_path, [_record("dec_a", "app/auth.py::login", **fields)]) == {}


def test_replacing_a_decision_still_in_force_needs_review(tmp_path: Path) -> None:
    old = _record("dec_old", oversight=DecisionOversight.REVIEWED)
    new = _record("dec_new", supersedes="dec_old")
    reasons = review_reasons(tmp_path, [old, new])["dec_new"]
    assert [(reason.kind, reason.detail) for reason in reasons] == [
        (ReviewKind.REPLACES, "dec_old")
    ]


def test_replacing_a_decision_already_out_of_force_needs_none(tmp_path: Path) -> None:
    old = _record("dec_old", status=DecisionStatus.RETIRED)
    assert review_reasons(tmp_path, [old, _record("dec_new", supersedes="dec_old")]) == {}


def test_a_team_rule_that_names_paths_flags_a_matching_decision(tmp_path: Path) -> None:
    _policy(
        tmp_path,
        "rules:\n"
        "  - id: money\n"
        "    when: { provenance: ai_assisted, paths: ['app/ledger/**'] }\n"
        "    require: { oversight: reviewed }\n",
    )
    records = [_record("dec_a", "app/ledger/post.py::post"), _record("dec_b", "app/ui.py::draw")]
    reasons = review_reasons(tmp_path, records)
    assert list(reasons) == ["dec_a"]
    assert [(r.kind, r.detail) for r in reasons["dec_a"]] == [
        (ReviewKind.POLICY_PATH, "money: app/ledger/post.py")
    ]


def test_a_catch_all_warning_is_ignored_and_a_catch_all_failure_flags_all(tmp_path: Path) -> None:
    rule = "rules:\n  - id: all\n    require: { oversight: reviewed }\n    on_violation: "
    records = [_record("dec_a", "app/ui.py::draw"), _record("dec_b")]
    _policy(tmp_path, rule + "warn\n")
    assert review_reasons(tmp_path, records) == {}
    _policy(tmp_path, rule + "fail\n")
    assert _kinds(tmp_path, records) == {
        "dec_a": [ReviewKind.POLICY_PATH],
        "dec_b": [ReviewKind.POLICY_PATH],
    }


def test_a_rule_that_requires_no_oversight_is_not_a_review_rule(tmp_path: Path) -> None:
    _policy(
        tmp_path,
        "rules:\n  - id: owners\n    when: { paths: ['app/**'] }\n"
        "    require: { approver: codeowner }\n    on_violation: fail\n",
    )
    assert review_reasons(tmp_path, [_record("dec_a", "app/ui.py::draw")]) == {}


@pytest.mark.parametrize("text", ["rules: [", "review: {}\n"])
def test_a_policy_that_cannot_be_read_flags_every_pending_decision(
    tmp_path: Path, text: str
) -> None:
    _policy(tmp_path, text)
    records = [_record("dec_a"), _record("dec_b", oversight=DecisionOversight.REVIEWED)]
    reasons = review_reasons(tmp_path, records)
    assert list(reasons) == ["dec_a"]
    assert reasons["dec_a"][0].kind == ReviewKind.POLICY_UNREADABLE
    assert reasons["dec_a"][0].detail


def test_a_policy_linked_outside_the_repository_is_unreadable(tmp_path: Path) -> None:
    outside = tmp_path / "outside.yml"
    outside.write_text("rules: []\n", encoding="utf-8")
    root = tmp_path / "repo"
    (root / ".whypart").mkdir(parents=True)
    (root / ".whypart" / "policy.yml").symlink_to(outside)
    assert _kinds(root, [_record("dec_a")]) == {"dec_a": [ReviewKind.POLICY_UNREADABLE]}


def test_a_judged_conflict_flags_the_pending_side_until_dismissed(tmp_path: Path) -> None:
    mine = _record("dec_a")
    other = _record("dec_b", oversight=DecisionOversight.REVIEWED)
    write_verdicts(
        tmp_path,
        {
            pair_key("dec_a", "dec_b"): StoredVerdict(
                decision_a="dec_a",
                decision_b="dec_b",
                fingerprint=pair_fingerprint(mine, other),
                question="should it?",
                same_question=True,
                compatible=False,
                severity=Severity.HIGH,
                reason="one says yes, the other no",
                model="test-model",
                judged_at=WHEN,
            )
        },
    )
    reasons = review_reasons(tmp_path, [mine, other])
    assert [(r.kind, r.detail) for r in reasons["dec_a"]] == [(ReviewKind.CONFLICT, "dec_b")]
    assert list(reasons) == ["dec_a"]

    add_dismissal(
        tmp_path,
        decision_a="dec_a",
        decision_b="dec_b",
        reason="they cover different things",
        fingerprint=pair_fingerprint(mine, other),
    )
    assert review_reasons(tmp_path, [mine, other]) == {}


_PARTS = st.sampled_from(["app", "auth", "ui", "billing", "orders.py", "token.ts"])
_PATHS = st.lists(_PARTS, min_size=1, max_size=3).map("/".join)


# Each example writes files, so its time says nothing about the rule.
@settings(deadline=None)
@given(paths=st.lists(_PATHS, max_size=3), rule_path=_PATHS)
def test_adding_a_rule_never_removes_a_reason(
    tmp_path_factory: pytest.TempPathFactory, paths: list[str], rule_path: str
) -> None:
    root = tmp_path_factory.mktemp("repo")
    records = [_record("dec_a", *paths)]
    before = review_reasons(root, records).get("dec_a", [])
    _policy(
        root,
        f"rules:\n  - id: r\n    when: {{ paths: ['{rule_path}'] }}\n"
        "    require: { oversight: reviewed }\n",
    )
    after = review_reasons(root, records).get("dec_a", [])
    assert all(reason in after for reason in before)


# Each example writes files, so its time says nothing about the rule.
@settings(deadline=None)
@given(
    oversight=st.sampled_from(list(DecisionOversight)),
    status=st.sampled_from(list(DecisionStatus)),
    path=_PATHS,
)
def test_a_record_that_is_not_pending_never_has_a_reason(
    tmp_path_factory: pytest.TempPathFactory,
    oversight: DecisionOversight,
    status: DecisionStatus,
    path: str,
) -> None:
    root = tmp_path_factory.mktemp("repo")
    record = _record("dec_a", path, oversight=oversight, status=status)
    if oversight != DecisionOversight.PENDING:
        assert review_reasons(root, [record]) == {}


def test_the_built_in_list_is_pinned() -> None:
    assert SENSITIVE_PATHS == (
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


_ALL_REASONS = [ReviewReason(kind=kind, detail="x") for kind in ReviewKind]


@pytest.mark.parametrize(
    ("level", "asked"),
    [
        (ReviewLevel.ALL, set(ReviewKind) | {None}),
        (ReviewLevel.STANDARD, set(ReviewKind)),
        (
            ReviewLevel.MINIMAL,
            {
                ReviewKind.POLICY_UNREADABLE,
                ReviewKind.REPLACES,
                ReviewKind.NARROWS,
                ReviewKind.POLICY_PATH,
                ReviewKind.CONFLICT,
            },
        ),
    ],
)
def test_each_level_asks_about_its_own_reasons(
    level: ReviewLevel, asked: set[ReviewKind | None]
) -> None:
    assert asked_at(level, []) == (None in asked)
    for reason in _ALL_REASONS:
        assert asked_at(level, [reason]) == (reason.kind in asked), reason.kind


@given(reasons=st.lists(st.sampled_from(_ALL_REASONS), unique_by=lambda r: r.kind))
def test_a_higher_level_asks_about_all_that_a_lower_one_does(
    reasons: list[ReviewReason],
) -> None:
    minimal, standard, everything = (
        asked_at(level, reasons)
        for level in (ReviewLevel.MINIMAL, ReviewLevel.STANDARD, ReviewLevel.ALL)
    )
    assert minimal <= standard <= everything


def test_the_reasons_at_record_time_do_not_read_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*args: object) -> dict[str, str]:
        raise AssertionError("a record just written cannot have been built on")

    monkeypatch.setattr("whypart_core.views.review_need.built_on", refuse)
    records = [_record("dec_a", "app/auth.py::login"), _record("dec_b", "app/auth.py::logout")]
    reasons = reasons_when_recorded(tmp_path, records, "dec_b")
    assert [reason.kind for reason in reasons] == [ReviewKind.SENSITIVE_PATH]
    assert reasons_when_recorded(tmp_path, records, "dec_missing") == []
