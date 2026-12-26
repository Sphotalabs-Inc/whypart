"""Opt-in local pilot metrics. Metrics never leave the local machine."""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from collections.abc import Iterable, Mapping
from enum import StrEnum
from pathlib import Path

import yaml

from whypart_core.layout import LEDGER_DIR
from whypart_core.models.decision import DecisionOversight
from whypart_core.models.review import ReviewKind
from whypart_core.repo_files import RepoBoundaryError, contained_path
from whypart_core.review_level import ReviewLevel

METRICS_PATH = LEDGER_DIR / "metrics.jsonl"
METRICS_CONFIG_PATH = LEDGER_DIR / "config.yml"
METRICS_ENV_VAR = "WHYPART_METRICS"
type MetricValue = str | int
_ALLOWED_VALUES = {
    "source": frozenset({"recorded", "harvested", "doc-import", "commit-import"}),
    "match": frozenset({"symbol", "line", "moved", "file", "lost", "near", "miss"}),
    "severity": frozenset({"low", "medium", "high"}),
    "reason": frozenset(ReviewKind),
    "verdict": frozenset(DecisionOversight) - {DecisionOversight.PENDING},
    "level": frozenset(ReviewLevel),
}
# Ids cannot be an enumerated allow-list, so they are shape-constrained instead: a
# decision id, or for `pair` two of them, and nothing else. Ids are generated hashes,
# never user text, so this stays inside the "no free text in metrics" rule.
_ID_RES = {
    "pair": re.compile(r"^dec_[a-z0-9]+::dec_[a-z0-9]+$"),
    "decision": re.compile(r"^dec_[a-z0-9_]+$"),
}


class MetricEvent(StrEnum):
    DECISION_RECORDED = "decision_recorded"
    WHY_INVOKED = "why_invoked"
    CONFLICT_SURFACED = "conflict_surfaced"
    CONFLICT_DISMISSED = "conflict_dismissed"
    REVIEW_FLAGGED = "review_flagged"
    VERDICT_GIVEN = "verdict_given"


def metrics_enabled_in_repo(root: Path) -> bool:
    """Whether ``.whypart/config.yml`` opts this repo into local metrics.

    Never raises and never propagates a parse error: a malformed config must not take
    down the command a developer was actually running.
    """
    path = root / METRICS_CONFIG_PATH
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return False
    return isinstance(data, dict) and data.get("metrics") is True


def metrics_enabled(root: Path | None = None) -> bool:
    """Whether this process may write local pilot metrics.

    Two ways in, because one was not enough. The env var alone required
    ``WHYPART_METRICS=1`` to be set in *every* process that emits — the developer's shell for
    `why`/`status`, and separately the environment an editor spawns the MCP server in.
    Miss the second and `record_decision` silently records nothing, which reads as "the
    agent never captures anything" rather than "the meter is off". The repo-level flag is
    committed, shared with the team, and independent of how a process was launched.

    Metrics stay opt-in either way: absent config and unset env means off, and nothing
    written here ever leaves the machine.
    """
    if os.environ.get(METRICS_ENV_VAR) == "1":
        return True
    return root is not None and metrics_enabled_in_repo(root)


def _payload(event: MetricEvent, fields: Mapping[str, MetricValue]) -> dict[str, MetricValue]:
    """The allow-listed subset of ``fields``; everything else is dropped, never logged."""
    payload: dict[str, MetricValue] = {"event": event.value}
    for key, value in fields.items():
        allowed_value = key in _ALLOWED_VALUES and value in _ALLOWED_VALUES[key]
        is_count = key == "count" and isinstance(value, int) and not isinstance(value, bool)
        is_id = key in _ID_RES and isinstance(value, str) and bool(_ID_RES[key].match(value))
        if allowed_value or is_count or is_id:
            payload[key] = value
    return payload


def _append(root: Path, payloads: list[dict[str, MetricValue]]) -> None:
    """Append every payload in one write, so a batch costs one open and stays line-atomic."""
    chunk = "".join(json.dumps(payload, sort_keys=True) + "\n" for payload in payloads)
    try:
        path = contained_path(root, root / METRICS_PATH)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as stream:
            stream.write(chunk)
    except (OSError, RepoBoundaryError):
        return


def emit(root: Path, event: MetricEvent, **fields: MetricValue) -> None:
    """Append one allow-listed event, or silently no-op when disabled or unwritable."""
    if not metrics_enabled(root):
        return
    _append(root, [_payload(event, fields)])


def load_metrics(root: Path) -> list[dict[str, MetricValue]]:
    """Read valid local metric events; corrupt lines are ignored."""
    try:
        # A line of junk bytes must fail its own parse, not the whole read.
        lines = (root / METRICS_PATH).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    events: list[dict[str, MetricValue]] = []
    for line in lines:
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict) and isinstance(payload.get("event"), str):
            events.append(
                {
                    key: value
                    for key, value in payload.items()
                    if key in {"event", "count"} or key in _ID_RES or key in _ALLOWED_VALUES
                }
            )
    return events


def emit_once(root: Path, event: MetricEvent, *, pair: str, **fields: MetricValue) -> None:
    """Emit an event at most once per pair, ever.

    Some events describe a *thing* rather than an *action*: a surfaced conflict is
    the same conflict whether the view is built once or fifty times. Counting it per
    build inflates the denominator of the dismissal rate without bound, which would
    make a noisy detector look quiet — the exact failure the pilot exists to catch.
    """
    emit_once_many(root, event, [(pair, fields)])


def emit_once_many(
    root: Path, event: MetricEvent, entries: Iterable[tuple[str, Mapping[str, MetricValue]]]
) -> None:
    """`emit_once` for many ``(pair, fields)`` entries, reading the log once."""
    emit_new(root, event, ("pair",), [{**fields, "pair": pair} for pair, fields in entries])


def emit_new(
    root: Path,
    event: MetricEvent,
    key: tuple[str, ...],
    entries: Iterable[Mapping[str, MetricValue]],
) -> None:
    """Emit each entry unless one with the same values for ``key`` was already logged.

    The log is the source of truth for "already emitted", so a one-off scan per call
    was the original design. Called once per surfaced pair from a view build, that scan
    re-parsed the whole file every time and made a build quadratic in its own output
    (500 decisions took 13s). Reading it once and tracking what this batch adds keeps
    the log authoritative across processes while making a build linear. The scan is
    skipped altogether when there is nothing to emit.
    """
    pending = list(entries)
    if not pending or not metrics_enabled(root):
        return
    seen = {
        tuple(existing.get(name) for name in key)
        for existing in load_metrics(root)
        if existing["event"] == event.value
    }
    payloads: list[dict[str, MetricValue]] = []
    for fields in pending:
        identity = tuple(fields.get(name) for name in key)
        if identity in seen:
            continue
        seen.add(identity)
        payloads.append(_payload(event, fields))
    if payloads:
        _append(root, payloads)


def metric_counts(events: list[dict[str, MetricValue]]) -> Counter[str]:
    """Aggregate event counts, respecting a conflict event's optional count."""
    counts: Counter[str] = Counter()
    for event in events:
        name = event["event"]
        if not isinstance(name, str):
            continue
        raw_count = event.get("count", 1)
        count = raw_count if isinstance(raw_count, int) and not isinstance(raw_count, bool) else 1
        counts[name] += count
    return counts
