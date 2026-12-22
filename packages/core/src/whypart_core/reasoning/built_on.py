"""Which decisions later code has been built on.

A pending decision nobody depends on can wait; once a later change uses the function or class it
explains, being wrong starts to cost something, so that is when a person is asked. "Later" means
a later change on the default branch than the one that made the code, or the current branch's
committed changes, which asks before merge. Code arriving with the decision does not count: its
author was there. The use must still be there at HEAD, and must be a real one (see
``code_refs``). Every doubt answers "no": the other review reasons cover the risky records.

The change that made the code is the one that added the record. A record that is in no commit (a
gitignored or unstaged ledger) has no such change, so it is taken to be the first one after the
record was written that touches a file the record anchors. A record committed only on a branch
waits for the merge.

The answer is cached by commit, as decision ids and file paths; no source is written anywhere.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from whypart_core.decisions.format import DECISIONS_DIR, decision_filename
from whypart_core.layout import LEDGER_DIR
from whypart_core.models.decision import DecisionRecord
from whypart_core.reasoning.anchors import split_locus
from whypart_core.reasoning.code_refs import imported_use_lines
from whypart_core.reasoning.symbols import PYTHON_EXTENSIONS, extract_symbols
from whypart_core.reasoning.ts_symbols import TS_EXTENSIONS
from whypart_core.repo_files import RepoBoundaryError, contained_path
from whypart_core.sync.history import (
    Change,
    branch_change,
    changes_between,
    commit_id,
    default_branch,
    files_added_by,
    files_at,
    first_parent_commits,
)
from whypart_core.sync.repo import file_at_ref

CACHE_PATH = LEDGER_DIR / "cache" / "built_on.json"
# Bump when what counts as a use changes, so an older answer is not reused.
_CACHE_VERSION = 1

# Only these can be read for uses, so only their changes are asked of git.
_CODE_EXTENSIONS = (*PYTHON_EXTENSIONS, *TS_EXTENSIONS)
_CODE_PATHS = tuple(f"*{extension}" for extension in _CODE_EXTENSIONS)

TEST_DIRECTORIES = frozenset({"test", "tests", "__tests__"})
TEST_FILE_NAME = re.compile(r"^(test_.*\.py|.*_test\.py|conftest\.py|.*\.(test|spec)\.[^.]+)$")


@dataclass(frozen=True)
class _Wanted:
    """A record that can be built on: its functions and classes, and every file it anchors."""

    decision_id: str
    symbols: tuple[tuple[str, str], ...]  # (file, name)
    anchored: frozenset[str]
    recorded_at: datetime | None

    @property
    def record_file(self) -> str:
        return (DECISIONS_DIR / decision_filename(self.decision_id)).as_posix()


def _whole_seconds(when: datetime | None) -> datetime | None:
    """Comparable with a commit date, which has no fraction; a time with no zone is UTC."""
    if when is None:
        return None
    return when.replace(microsecond=0, tzinfo=when.tzinfo or UTC)


def _is_test_file(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return bool(TEST_DIRECTORIES & set(parts[:-1])) or bool(TEST_FILE_NAME.match(parts[-1]))


def _wanted(root: Path, records: Sequence[DecisionRecord], head: str) -> list[_Wanted]:
    """Records with a ``path::name`` anchor naming a function or class that ``head`` declares."""
    split = {r.frontmatter.id: [split_locus(j) for j in r.frontmatter.justifies] for r in records}
    named = sorted({path for anchors in split.values() for path, name in anchors if name})
    declared = {
        path: frozenset(span.name for span in extract_symbols(source, path))
        for path, source in files_at(root, head, named).items()
    }
    recorded = {r.frontmatter.id: r.frontmatter.recorded_at for r in records}
    found: list[_Wanted] = []
    for decision_id, anchors in split.items():
        symbols = tuple(
            (path, name)
            for path, name in anchors
            # A dotted name is a method: callers reach it through an instance, not an import.
            if name and "." not in name and name in declared.get(path, ())
        )
        if symbols:
            anchored = frozenset(path for path, _ in anchors)
            when = _whole_seconds(recorded[decision_id])
            found.append(_Wanted(decision_id, symbols, anchored, when))
    return found


def _new_lines(change: Change) -> dict[str, frozenset[str]]:
    """Path -> the lines a change added that it did not also remove (a move is not new)."""
    return {
        path: frozenset(text.strip() for text in added.values()) - change.removed
        for path, added in sorted(change.added.items())
        if path.endswith(_CODE_EXTENSIONS) and not _is_test_file(path)
    }


class _Search:
    """Finds uses of wanted names in files as they are at HEAD, parsing each at most once."""

    def __init__(self, root: Path, head: str, paths: Iterable[str]) -> None:
        self.root = root
        self.head = head
        self.sources: dict[str, str | None] = dict(files_at(root, head, sorted(paths)))
        self.found: dict[tuple[str, str, str], frozenset[str]] = {}

    def read(self, path: str) -> str | None:
        if path not in self.sources:  # a package or index file a re-export goes through
            self.sources[path] = file_at_ref(self.root, self.head, path)
        return self.sources[path]

    def use_lines(self, path: str, name: str, anchored: str) -> frozenset[str]:
        """The text of the lines of ``path`` that use ``name`` from ``anchored``."""
        key = (path, name, anchored)
        if key not in self.found:
            self.found[key] = self._parse_use_lines(path, name, anchored)
        return self.found[key]

    def _parse_use_lines(self, path: str, name: str, anchored: str) -> frozenset[str]:
        source = self.read(path)
        # Parsing is the costly part: skip a file that never says the name.
        if source is None or name not in source:
            return frozenset()
        numbers = imported_use_lines(source, path, name=name, anchored={anchored}, read=self.read)
        text = source.split("\n")
        return frozenset(text[number - 1].strip() for number in numbers if number <= len(text))

    def first_use(
        self, wanted: _Wanted, changes: Iterable[dict[str, frozenset[str]]]
    ) -> str | None:
        """The path of the first file a change added a use to, or None."""
        for change in changes:
            for path, new in change.items():
                if path in wanted.anchored or not new:
                    continue
                for anchored, name in wanted.symbols:
                    if new & self.use_lines(path, name, anchored):
                        return path
        return None


@dataclass(frozen=True)
class _Placed:
    """Where each record sits in the default branch's history; positions count back from tip."""

    added: dict[str, int]  # id -> the change that added the record
    written: dict[str, int]  # id of an uncommitted record -> oldest change since it was written

    @property
    def bound(self) -> int:
        """How many of the newest changes any record needs."""
        return max([*self.added.values(), *(oldest + 1 for oldest in self.written.values())])


def _place(
    root: Path, wanted: list[_Wanted], tip: str, head: str, history: list[tuple[str, datetime]]
) -> _Placed:
    position = {commit: index for index, (commit, _) in enumerate(history)}
    added = files_added_by(root, tip, DECISIONS_DIR)
    on_default = {
        item.decision_id: position[commit]
        for item in wanted
        if (commit := added.get(decision_filename(item.decision_id))) in position
    }
    others = [item for item in wanted if item.decision_id not in on_default]
    # In HEAD but not on the default branch: it waits for the merge.
    on_branch = files_at(root, head, [item.record_file for item in others])
    written: dict[str, int] = {}
    for item in others:
        if item.record_file in on_branch or item.recorded_at is None:
            continue
        since = [index for index, (_, when) in enumerate(history) if when >= item.recorded_at]
        if since:
            written[item.decision_id] = since[-1]
    return _Placed(on_default, written)


def _making_change(
    item: _Wanted,
    oldest: int,
    changes: list[Change],
    history: list[tuple[str, datetime]],
    position: dict[str, int],
) -> int | None:
    """The position of the first change after an uncommitted record to touch its files."""
    touched = [
        position[change.commit]
        for change in changes
        if position[change.commit] <= oldest
        and item.recorded_at is not None
        and history[position[change.commit]][1] >= item.recorded_at
        and item.anchored & change.added.keys()
    ]
    return max(touched, default=None)


def _search(root: Path, wanted: list[_Wanted], tip: str, head: str) -> dict[str, str]:
    history = first_parent_commits(root, tip)
    placed = _place(root, wanted, tip, head, history)
    if not placed.added and not placed.written:
        return {}
    older = history[placed.bound][0] if placed.bound < len(history) else None
    changes = changes_between(root, older, tip, _CODE_PATHS)
    branch = branch_change(root, tip, head, (*_CODE_PATHS, DECISIONS_DIR.as_posix()))
    new = {change.commit: _new_lines(change) for change in changes}
    on_branch = _new_lines(branch)
    paths = {path for lines in (*new.values(), on_branch) for path in lines}
    search = _Search(root, head, paths)
    position = {commit: index for index, (commit, _) in enumerate(history)}
    found: dict[str, str] = {}
    for item in wanted:
        made: int | None
        # A branch that carries what made the code is not a later change (squash merged).
        if item.decision_id in placed.added:
            made = placed.added[item.decision_id]
            own_branch = item.record_file in branch.added
        elif item.decision_id in placed.written:
            oldest = placed.written[item.decision_id]
            made = _making_change(item, oldest, changes, history, position)
            own_branch = bool(item.anchored & branch.added.keys())
        else:
            continue
        if made is None:
            continue
        later = [new[c.commit] for c in changes if position[c.commit] < made]
        if not own_branch:
            later.append(on_branch)
        path = search.first_use(item, later)
        if path is not None:
            found[item.decision_id] = path
    return found


def _read_cache(path: Path, key: str) -> dict[str, str] | None:
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
        if stored["key"] != key:
            return None
        return {str(k): str(v) for k, v in stored["found"].items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def _write_cache(root: Path, key: str, found: dict[str, str]) -> None:
    try:
        path = contained_path(root, root / CACHE_PATH)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"key": key, "found": found}), encoding="utf-8")
    except (OSError, RepoBoundaryError):
        return  # a cache that cannot be written costs time, not correctness


def built_on(root: Path, records: Sequence[DecisionRecord]) -> dict[str, str]:
    """Decision id -> a file whose later change uses what the decision explains."""
    branch = default_branch(root) if records else None
    tip = commit_id(root, branch) if branch else None
    head = commit_id(root, "HEAD") if tip else None
    if tip is None or head is None:
        return {}
    asked = sorted(
        (r.frontmatter.id, sorted(r.frontmatter.justifies), str(r.frontmatter.recorded_at))
        for r in records
    )
    material = json.dumps([_CACHE_VERSION, tip, head, asked])
    key = hashlib.sha256(material.encode("utf-8")).hexdigest()
    cached = _read_cache(root / CACHE_PATH, key)
    if cached is not None:
        return cached
    wanted = _wanted(root, records, head)
    found = _search(root, wanted, tip, head) if wanted else {}
    _write_cache(root, key, found)
    return found
