"""The JS and TS half of ``code_refs``: imports by relative path, then uses in masked source.

Only relative specifiers are followed. A path alias or a package name cannot be resolved without
the project's build settings, so it gives no lines.
"""

from __future__ import annotations

import posixpath
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import PurePosixPath

from whypart_core.reasoning.ts_symbols import NO_JSX_EXTENSIONS, TS_EXTENSIONS, mask_ts

# How many index files a re-export may be followed through.
REEXPORT_DEPTH = 3
# TypeScript sources are imported under the extension they compile to.
_COMPILED_EXTENSIONS = (".js", ".jsx", ".mjs", ".cjs")
_SOURCE_EXTENSIONS = (".ts", ".tsx")
_IDENT = r"[A-Za-z_$][\w$]*"
_STATEMENT = re.compile(
    r"(?<![\w$.])(?P<kind>import|export)(?![\w$])(?P<clause>[\w$\s{},*]*?)(?<![\w$])from(?![\w$])"
)
_REQUIRE = re.compile(
    rf"(?<![\w$.])(?:const|let|var)\s+(?P<clause>\{{[\w$\s,:]*\}}|{_IDENT})\s*=\s*require\s*\("
)
_SPECIFIER = re.compile(r"""\s*(?P<quote>['"])(?P<path>[^'"\n]+)(?P=quote)(?:\s*\))?""")
_COMMENT_STARTS = ("//", "/*", "*", "{/*")


@dataclass(frozen=True)
class _Statement:
    exports: bool
    clause: str
    specifier: str
    start: int
    end: int


def _statements(source: str, masked: str) -> Iterator[_Statement]:
    """Imports, re-exports and requires: found in code, their specifiers read from the source."""
    for pattern in (_STATEMENT, _REQUIRE):
        for match in pattern.finditer(masked):
            found = _SPECIFIER.match(source, match.end())
            if found is None:
                continue
            exports = match.groupdict().get("kind") == "export"
            yield _Statement(exports, match["clause"], found["path"], match.start(), found.end())


def _candidates(user: str, specifier: str) -> list[str]:
    """The files a relative specifier may name, in the order a bundler would try them."""
    if not specifier.startswith("."):
        return []
    base = posixpath.normpath(posixpath.join(posixpath.dirname(user), specifier))
    if base.startswith(".."):
        return []
    found = [base, *(base + extension for extension in TS_EXTENSIONS)]
    found += [posixpath.join(base, f"index{extension}") for extension in TS_EXTENSIONS]
    stem, extension = posixpath.splitext(base)
    if extension in _COMPILED_EXTENSIONS:
        found += [stem + source for source in _SOURCE_EXTENSIONS]
    return found


def _named(clause: str) -> Iterator[tuple[str, str]]:
    """``(imported, local)`` for each name in the braces of an import or export clause."""
    braces = re.search(r"\{(?P<names>[^}]*)\}", clause)
    for item in braces["names"].split(",") if braces else []:
        words = re.findall(_IDENT, item)
        if len(words) > 1 and words[0] == "type":
            words = words[1:]
        if words:
            yield words[0], words[-1]


class _Exports:
    def __init__(self, name: str, anchored: set[str], read: Callable[[str], str | None]) -> None:
        self.name = name
        self.anchored = anchored
        self.read = read

    def reaches(self, user: str, specifier: str, depth: int = REEXPORT_DEPTH) -> bool:
        """Whether importing ``name`` from ``specifier`` gets the anchored one."""
        for path in _candidates(user, specifier):
            if path in self.anchored:
                return True
            source = self.read(path)
            if source is None:
                continue
            masked = mask_ts(source, jsx=_may_hold_jsx(path))
            if not depth or masked is None:
                return False
            return any(
                statement.exports
                and (
                    statement.clause.strip() == "*"
                    or (self.name, self.name) in _named(statement.clause)
                )
                and self.reaches(path, statement.specifier, depth - 1)
                for statement in _statements(source, masked)
            )
        return False


def _may_hold_jsx(path: str) -> bool:
    return PurePosixPath(path).suffix.lower() not in (*NO_JSX_EXTENSIONS, "")


def _bindings(
    statements: list[_Statement], user: str, exports: _Exports
) -> tuple[set[str], set[str]]:
    """``(local names for the function or class, namespaces that hold it)``."""
    direct: set[str] = set()
    namespaces: set[str] = set()
    name = exports.name
    for statement in statements:
        if statement.exports or not exports.reaches(user, statement.specifier):
            continue
        clause = statement.clause.strip()
        direct |= {local for imported, local in _named(clause) if imported == name}
        star = re.search(rf"\*\s*as\s+({_IDENT})", clause)
        if star:
            namespaces.add(star[1])
        head = re.match(rf"(?:type\s+)?({_IDENT})\s*(?:,|$)", clause)
        if head:
            # A default import or a whole `require`: the module itself may be the function.
            if head[1] == name:
                direct.add(name)
            namespaces.add(head[1])
    return direct, namespaces


def ts_use_lines(
    source: str,
    path: str,
    *,
    name: str,
    anchored: set[str],
    read: Callable[[str], str | None],
) -> set[int]:
    """One-based lines of ``source`` that use ``name`` imported from one of ``anchored``."""
    jsx = _may_hold_jsx(path)
    masked = mask_ts(source, jsx=jsx)
    if masked is None:
        return set()
    statements = list(_statements(source, masked))
    direct, namespaces = _bindings(statements, path, _Exports(name, anchored, read))
    # Words as they are written where they are used: `total`, or `pricing.total`.
    words = [re.escape(local) for local in direct]
    words += [rf"{re.escape(space)}\s*\.\s*{re.escape(name)}" for space in namespaces]
    if not words:
        return set()
    body = masked
    for statement in statements:
        blank = re.sub(r"[^\n]", " ", body[statement.start : statement.end])
        body = body[: statement.start] + blank + body[statement.end :]
    either = "|".join(words)
    # Not after a single dot (another object's property); after a spread is still a use.
    used = re.compile(rf"(?<![\w$])(?:(?<=\.\.\.)|(?<!\.))(?:{either})(?![\w$])")
    starts = [match.start() for match in used.finditer(body)]
    if jsx:
        starts += _tag_starts(source, masked, either)
    return {source.count("\n", 0, start) + 1 for start in starts}


def _tag_starts(source: str, masked: str, either: str) -> list[int]:
    """Component tags: the masker blanks JSX elements whole, so they are read from the source."""
    found: list[int] = []
    for match in re.finditer(rf"<(?:{either})(?=[\s/>.])", source):
        start = match.start()
        line = source[source.rfind("\n", 0, start) + 1 : start].lstrip()
        quoted = start > 0 and source[start - 1] in "'\"`"
        commented = line.startswith(_COMMENT_STARTS) or "//" in line
        if masked[start] == " " and not quoted and not commented:
            found.append(start)
    return found
