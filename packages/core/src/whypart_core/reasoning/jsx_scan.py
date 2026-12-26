"""Lexical scanning shared by the TS/JS masker: find where a JSX element, regex or template ends.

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
# Words after which an expression starts although the last character is a letter.
EXPRESSION_KEYWORDS = frozenset({"return", "typeof", "case", "in", "of", "delete", "void", "throw"})
_OPEN_TAG = re.compile(r"<[ \t\r\n]*(?P<name>[A-Za-z_$][\w.:$-]*)?")
_CLOSE_TAG = re.compile(r"</[ \t\r\n]*(?P<name>[A-Za-z_$][\w.:$-]*)?[ \t\r\n]*>")
_ATTRIBUTE_CHARS = frozenset("=:-_$.")
_QUOTES = "'\""


def starts_element(source: str, i: int) -> bool:
    """Whether the ``<`` at ``i`` begins an element or fragment (``<Name`` or ``<>``)."""
    following = source[i + 1 : i + 2]
    return bool(following) and (following.isalpha() or following in "_$>")


def extend_word(source: str, i: int, word: str) -> str:
    """The identifier being read once the non-space ``source[i]`` is consumed.

    ``word`` continues only when the character just before was part of it, so two words split by a
    space or newline (``Foo⏎return``) are not read as one.
    """
    c = source[i]
    if not (c.isalnum() or c in "_$"):
        return ""
    previous = source[i - 1] if i else ""
    return word + c if previous.isalnum() or previous in ("_", "$") else c


def starts_expression(last: str, word: str) -> bool:
    """Whether what follows ``last`` (the last code character) and ``word`` begins an expression."""
    return last == "" or last in EXPRESSION_PRECEDERS or word in EXPRESSION_KEYWORDS


def skip_regex(source: str, i: int) -> int | None:
    """Index just past the regex literal, flags included, opening at ``source[i]``; None if open."""
    j, in_class = i + 1, False
    while j < len(source) and source[j] != "\n" and (in_class or source[j] != "/"):
        in_class = source[j] == "[" or (in_class and source[j] != "]")
        j += 2 if source[j] == "\\" else 1
    if j >= len(source) or source[j] != "/":
        return None
    j += 1
    while j < len(source) and source[j].isalpha():
        j += 1
    return j


def template_text_end(source: str, i: int) -> tuple[int, bool] | None:
    """Scan template text from ``i`` to its closing backtick or the next ``${``.

    Returns the index just past that delimiter and whether it opened an expression; None when the
    template never closes. A ``$`` not followed by ``{`` is ordinary text, as in `` `$${price}` ``.
    """
    j = i
    while j < len(source):
        if source[j] == "\\":
            j += 2
        elif source[j] == "`":
            return j + 1, False
        elif source.startswith("${", j):
            return j + 2, True
        else:
            j += 1
    return None


def skip_element(
    source: str, i: int, expressions: list[tuple[int, int]] | None = None
) -> int | None:
    """Index just past the element or fragment opening at ``source[i]``; None when unsure.

    ``expressions`` collects the span inside each ``{ }`` of the element's tags and children.
    """
    open_names: list[str] = []
    found = [] if expressions is None else expressions
    while True:
        after_tag = _skip_tag(source, i, open_names, found)
        if after_tag is None:
            return None
        if not open_names:
            return after_tag
        next_tag = _skip_children(source, after_tag, found)
        if next_tag is None:
            return None
        i = next_tag


def _skip_container(source: str, i: int, expressions: list[tuple[int, int]]) -> int | None:
    after = skip_braces(source, i)
    if after is not None:
        expressions.append((i + 1, after - 1))
    return after


def _skip_tag(
    source: str, i: int, open_names: list[str], expressions: list[tuple[int, int]]
) -> int | None:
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
            after = _skip_container(source, i, expressions)
        elif c == "/" and source[i + 1 : i + 2] in ("/", "*"):
            after = _skip_comment(source, i)  # comments are legal between attributes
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


def _skip_children(source: str, i: int, expressions: list[tuple[int, int]]) -> int | None:
    """Past JSX text and expression containers, to the ``<`` of the next tag."""
    while i < len(source):
        c = source[i]
        if c == "<":
            return i
        after = _skip_container(source, i, expressions) if c == "{" else i + 1
        if after is None:
            return None
        i = after
    return None


def skip_braces(source: str, i: int) -> int | None:
    """Index just past the ``}`` matching the ``{`` at ``i``; None when unsure."""
    depth, previous, word = 0, "", ""
    while i < len(source):
        atom = _atom(source, i, previous, word)
        if atom is not None:
            last, end = atom
            if end is None:
                return None
            i, previous, word = end, last or previous, word if not last else ""
            continue
        c = source[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        if not c.isspace():
            previous, word = c, extend_word(source, i, word)
        i += 1
    return None


def _atom(source: str, i: int, previous: str, word: str) -> tuple[str, int | None] | None:
    """The comment, literal or element starting at ``i``, as (last code character, end index).

    The end is None when it never closes; the result is None when nothing starts here, or when an
    element cannot be scanned, so its ``<`` is read as an operator. A comment has no last
    character, so the one before it stays.
    """
    c = source[i]
    if c == "/" and source[i + 1 : i + 2] in ("/", "*"):
        return "", _skip_comment(source, i)
    if c == "/" and starts_expression(previous, word):
        return "/", skip_regex(source, i)
    if c in _QUOTES:
        return c, _skip_quoted(source, i)
    if c == "`":
        return c, _skip_template(source, i)
    if c == "<" and starts_expression(previous, word) and starts_element(source, i):
        end = skip_element(source, i)
        return None if end is None else (")", end)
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
    scanned = template_text_end(source, i + 1)
    while scanned is not None:
        j, opens_expression = scanned
        if not opens_expression:
            return j
        after_expression = skip_braces(source, j - 1)
        if after_expression is None:
            return None
        scanned = template_text_end(source, after_expression)
    return None
