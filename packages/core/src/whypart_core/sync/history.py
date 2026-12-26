"""What each change on the default branch added, for decisions that later code builds on.

Read-only and never fatal, like the rest of ``sync``. A "change" is one first-parent commit, so a
merged pull request is one change however many commits it holds. Paths are relative to the
whypart root. Source lines are returned to the caller and never stored.
"""

from __future__ import annotations

import contextlib
import re
import subprocess
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from whypart_core.sync.repo import _GIT_TIMEOUT_SECONDS, _git

_REMOTE_HEAD = "refs/remotes/origin/HEAD"
_FALLBACK_BRANCHES = ("refs/heads/main", "refs/heads/master")
_MARK = "\x1e"
# No rename detection and no external diff or textconv program, whatever the config says.
_PATCH_OPTIONS = ("--unified=0", "--no-renames", "--no-ext-diff", "--no-textconv", "--relative")
_HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
_NEW_FILE = "+++ b/"


@dataclass
class Change:
    """The lines one change added, by file and line number, and the lines it took away."""

    commit: str
    added: dict[str, dict[int, str]] = field(default_factory=dict)
    removed: set[str] = field(default_factory=set)


def commit_id(root: Path, ref: str) -> str | None:
    out = _git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{ref}^{{commit}}")
    return (out or "").strip() or None


def default_branch(root: Path) -> str | None:
    """The full ref of the branch changes are merged into, or None when none can be found."""
    remote = (_git(root, "symbolic-ref", "--quiet", _REMOTE_HEAD) or "").strip()
    candidates = [remote, *_FALLBACK_BRANCHES] if remote else list(_FALLBACK_BRANCHES)
    return next((ref for ref in candidates if commit_id(root, ref)), None)


def history_tips(root: Path) -> tuple[str, str] | None:
    """The commit ids of the default branch and HEAD, or None when either cannot be found."""
    branch = default_branch(root)
    tip = commit_id(root, branch) if branch else None
    head = commit_id(root, "HEAD") if tip else None
    return (tip, head) if tip and head else None


def first_parent_commits(root: Path, tip: str) -> list[tuple[str, datetime]]:
    """``(id, committer date)`` along the first parent from ``tip``, newest first."""
    out = _git(root, "log", "--first-parent", "--format=%H %cI", tip, "--")
    pairs = (line.partition(" ") for line in (out or "").splitlines())
    return [(commit, datetime.fromisoformat(when)) for commit, _, when in pairs]


def files_added_by(root: Path, tip: str, directory: Path) -> dict[str, str]:
    """File name -> the first first-parent commit that added it under ``directory``."""
    out = _git(
        root,
        "log",
        "--first-parent",
        "--diff-merges=first-parent",
        "--no-renames",
        "--diff-filter=A",
        "--name-only",
        "--relative",
        f"--format={_MARK}%H",
        tip,
        "--",
        directory.as_posix(),
    )
    added: dict[str, str] = {}
    for record in (out or "").split(_MARK):
        commit, _, names = record.partition("\n")
        for name in names.splitlines():
            if name:
                # Newest first, so the last write per file is its earliest add.
                added[Path(name).name] = commit
    return added


def _parse_patch(commit: str, patch: str) -> Change:
    change = Change(commit)
    lines: Iterator[str] = iter(patch.split("\n"))
    added: dict[int, str] | None = None
    for line in lines:
        if line.startswith("diff --git "):
            added = None
        elif line.startswith(_NEW_FILE):
            path = line[len(_NEW_FILE) :].removesuffix("\t")
            added = change.added.setdefault(path, {})
        elif hunk := _HUNK.match(line):
            gone, start, new = (int(v) if v is not None else 1 for v in hunk.groups())
            # With no context a hunk is exactly its removed lines and then its added ones.
            for _ in range(gone):
                removed = next(lines, "")
                if removed.startswith("\\"):  # "\ No newline at end of file"
                    removed = next(lines, "")
                change.removed.add(removed[1:].strip())
            number = start
            while number < start + new:
                text = next(lines, None)
                if text is None:
                    break
                if text.startswith("+") and added is not None:
                    added[number] = text[1:]
                if not text.startswith("\\"):
                    number += 1
    return change


def changes_between(root: Path, older: str | None, tip: str, paths: Sequence[str]) -> list[Change]:
    """Each first-parent change to ``paths`` after ``older`` up to ``tip``, newest first.

    ``older`` of None reads from the first commit.
    """
    out = _git(
        root,
        "-c",
        "core.quotepath=off",
        "log",
        "--first-parent",
        "--diff-merges=first-parent",
        "--root",
        "-p",
        *_PATCH_OPTIONS,
        f"--format={_MARK}%H",
        f"{older}..{tip}" if older else tip,
        "--",
        *paths,
    )
    changes: list[Change] = []
    for record in (out or "").split(_MARK):
        commit, _, patch = record.partition("\n")
        if commit:
            changes.append(_parse_patch(commit, patch))
    return changes


def branch_change(root: Path, base: str, tip: str, paths: Sequence[str]) -> Change:
    """What the commits of ``tip`` add to ``paths`` since it left ``base``, as one change."""
    span = f"{base}...{tip}"
    out = _git(root, "-c", "core.quotepath=off", "diff", *_PATCH_OPTIONS, span, "--", *paths)
    return _parse_patch(tip, out or "")


def files_at(root: Path, commit: str, paths: Sequence[str]) -> dict[str, str]:
    """The text of each of ``paths`` as of ``commit``, from one git process.

    A path that is not a file there, or is not UTF-8 text, is left out.
    """
    asked = [path for path in paths if "\n" not in path]
    # "./" makes git read the path from ``root``, not from the top level.
    request = "".join(f"{commit}:./{path}\n" for path in asked)
    try:
        completed = subprocess.run(  # noqa: S603
            ["git", "-C", str(root), "cat-file", "--batch"],  # noqa: S607
            input=request.encode("utf-8"),
            capture_output=True,
            timeout=_GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    out, at = completed.stdout, 0
    found: dict[str, str] = {}
    for path in asked:
        end = out.find(b"\n", at)
        if end < 0:
            break
        header = out[at:end].split()
        at = end + 1
        if len(header) != 3 or not header[2].isdigit():
            continue  # "<name> missing"
        size = int(header[2])
        if header[1] == b"blob":
            with contextlib.suppress(UnicodeError):
                found[path] = out[at : at + size].decode("utf-8")
        at += size + 1
    return found
