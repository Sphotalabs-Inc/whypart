"""Find where a JSX element ends, for the TS/JS masker.

JSX text may hold quotes, apostrophes and ``</`` that the masker would read as a string or a regex,
so an element is skipped whole instead. This is not a JSX parser: it only balances tags and
``{...}`` expression containers. Whenever the text is ambiguous it answers None, and the masker then
reads the ``<`` as an ordinary operator, exactly as it did before JSX was recognised.
"""

from __future__ import annotations

import re

# Characters after which an expression may start: a `/` there opens a regex and a `<` an element
# (after a name or `)` they are division and comparison).
EXPRESSION_PRECEDERS = frozenset("(,=:[!&|?{};+-*%<>~^")
_OPEN_TAG = re.compile(r"<[ \t\r\n]*(?P<name>[A-Za-z_$][\w.:$-]*)?")
_CLOSE_TAG = re.compile(r"</[ \t\r\n]*(?P<name>[A-Za-z_$][\w.:$-]*)?[ \t\r\n]*>")
_ATTRIBUTE_CHARS = frozenset("=:-_$.")
_QUOTES = "'\""


def starts_element(source: str, i: int) -> bool:
    """Whether the ``<`` at ``i`` begins an element or fragment (``<Name`` or ``<>``)."""
    following = source[i + 1 : i + 2]
    return bool(following) and (following.isalpha() or following in "_$>")


def skip_element(source: str, i: int) -> int | None:
    """Index just past the element or fragment opening at ``source[i]``; None when unsure."""
    open_names: list[str] = []
    while True:
        after_tag = _skip_tag(source, i, open_names)
        if after_tag is None:
            return None
        if not open_names:
            return after_tag
        next_tag = _skip_children(source, after_tag)
        if next_tag is None:
            return None
        i = next_tag


def _skip_tag(source: str, i: int, open_names: list[str]) -> int | None:
    closing = _CLOSE_TAG.match(source, i)
    if closing is not None:
        if not open_names or open_names.pop() != (closing["name"] or ""):
            return None
        return closing.end()
    opening = _OPEN_TAG.match(source, i)
    if opening is None:
        return None
    name, i = opening["name"] or "", opening.end()
    while i < len(source):
        c = source[i]
        if source.startswith("/>", i):
            return i + 2
        if c == ">":
            open_names.append(name)
            return i + 1
        if c == "{":
            after = skip_braces(source, i)
        elif c in _QUOTES:
            close = source.find(c, i + 1)
            after = None if close < 0 else close + 1
        elif c.isspace() or c.isalnum() or c in _ATTRIBUTE_CHARS:
            after = i + 1
        else:
            return None
        if after is None:
            return None
        i = after
    return None


def _skip_children(source: str, i: int) -> int | None:
    """Past JSX text and expression containers, to the ``<`` of the next tag."""
    while i < len(source):
        c = source[i]
        if c == "<":
            return i
        after = skip_braces(source, i) if c == "{" else i + 1
        if after is None:
            return None
        i = after
    return None


def skip_braces(source: str, i: int) -> int | None:
    """Index just past the ``}`` matching the ``{`` at ``i``; None when unsure."""
    depth, previous = 0, ""
    while i < len(source):
        c, nxt = source[i], source[i + 1 : i + 2]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        elif c == "/" and nxt in ("/", "*"):
            after = _skip_comment(source, i)
            if after is None:
                return None
            i = after
            continue
        elif c in _QUOTES:
            end = _skip_quoted(source, i)
            if end is None:
                return None
            i, previous = end, c
            continue
        elif c == "`":
            end = _skip_template(source, i)
            if end is None:
                return None
            i, previous = end, c
            continue
        elif c == "<" and previous in EXPRESSION_PRECEDERS and starts_element(source, i):
            end = skip_element(source, i)
            if end is not None:
                i, previous = end, ")"
                continue
        if not c.isspace():
            previous = c
        i += 1
    return None


def _skip_comment(source: str, i: int) -> int | None:
    if source[i + 1] == "/":
        end = source.find("\n", i)
        return len(source) if end < 0 else end
    end = source.find("*/", i + 2)
    return None if end < 0 else end + 2


def _skip_quoted(source: str, i: int) -> int | None:
    quote, j = source[i], i + 1
    while j < len(source) and source[j] != quote:
        if source[j] == "\n":
            return None
        j += 2 if source[j] == "\\" else 1
    return j + 1 if j < len(source) else None


def _skip_template(source: str, i: int) -> int | None:
    j = i + 1
    while j < len(source) and source[j] != "`":
        if source.startswith("${", j):
            end = skip_braces(source, j + 1)
            if end is None:
                return None
            j = end
        else:
            j += 2 if source[j] == "\\" else 1
    return j + 1 if j < len(source) else None
