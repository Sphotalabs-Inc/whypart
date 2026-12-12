"""Mask Rust source so its brackets can be matched safely, with no parser dependency.

Comments, string literals and char literals are blanked to spaces and every newline is kept, so
an index or line number in the masked text is the same one in the source. Rust differs from
TS/JS in ways a copied masker would get wrong: block comments nest, a plain string may span
lines, raw strings close only on a matching run of ``#``, and ``'`` opens either a char literal
or a lifetime. Whenever the text cannot be read with confidence the answer is ``None``, and the
caller reports no symbols rather than wrong ones.
"""

from __future__ import annotations

import re

# A literal prefix glued to an identifier (``abr"..."``) is not a literal: the lookbehinds.
_RAW_STRING = re.compile(r'(?<![\w#])(?:b|c)?r(#*)"')
_PLAIN_STRING = re.compile(r'(?<![\w#])(?:b|c)?"')
_BYTE_CHAR = re.compile(r"(?<![\w#])b'")
# Every place a comment or literal can start, so the scan jumps over plain code in one step.
_START = re.compile(r"""//|/\*|["']|(?<![\w#])(?:[bc]?r#*"|[bc]["'])""")
# The longest char literal is ``'\u{10FFFF}'``; anything longer is not one.
MAX_CHAR_LITERAL = len("'\\u{10FFFF}'")


def _blank(text: str) -> str:
    return "".join(c if c == "\n" else " " for c in text)


def _line_end(source: str, i: int) -> int:
    end = source.find("\n", i)
    return len(source) if end < 0 else end


def _block_comment_end(source: str, i: int) -> int | None:
    """Index just past the ``*/`` closing the comment opened at ``i``; comments nest."""
    depth, j = 0, i
    while j < len(source):
        if source.startswith("/*", j):
            depth, j = depth + 1, j + 2
        elif source.startswith("*/", j):
            depth, j = depth - 1, j + 2
            if depth == 0:
                return j
        else:
            j += 1
    return None


def _string_end(source: str, j: int) -> int | None:
    """Index just past the closing quote of a plain string whose body starts at ``j``."""
    while j < len(source):
        if source[j] == "\\":
            j += 2
        elif source[j] == '"':
            return j + 1
        else:
            j += 1
    return None


def _raw_string_end(source: str, j: int, hashes: int) -> int | None:
    close = '"' + "#" * hashes
    end = source.find(close, j)
    return None if end < 0 else end + len(close)


def _quote_end(source: str, i: int) -> int | None:
    """For the ``'`` at ``i``: past a char literal, ``i`` for a lifetime or label, else None."""
    nxt = source[i + 1 : i + 2]
    if nxt == "\\":
        end = source.find("'", i + 3)
        if end < 0 or end + 1 - i > MAX_CHAR_LITERAL or "\n" in source[i:end]:
            return None
        return end + 1
    if nxt not in ("", "\n", "'") and source[i + 2 : i + 3] == "'":
        return i + 3
    if nxt.isalpha() or nxt == "_":
        return i  # 'a, 'static, 'outer: code, not a literal
    return None


def _literal_end(source: str, i: int) -> int | None:
    """Past the comment or literal at ``i``; ``i`` when none starts there; None if unsure."""
    if source.startswith("//", i):
        return _line_end(source, i)
    if source.startswith("/*", i):
        return _block_comment_end(source, i)
    if raw := _RAW_STRING.match(source, i):
        return _raw_string_end(source, raw.end(), len(raw[1]))
    if plain := _PLAIN_STRING.match(source, i):
        return _string_end(source, plain.end())
    if _BYTE_CHAR.match(source, i):
        end = _quote_end(source, i + 1)
        return None if end == i + 1 else end
    if source[i] == "'":
        return _quote_end(source, i)
    return i


def mask_rust(source: str) -> str | None:
    """``source`` with comments, strings and char literals blanked; None when unsure."""
    out: list[str] = []
    i = 0
    # A shebang is legal on the first line only, and `#![...]` there is an attribute instead.
    if source.startswith("#!") and not source[2:].lstrip(" \t").startswith("["):
        i = _line_end(source, 0)
        out.append(_blank(source[:i]))
    while (found := _START.search(source, i)) is not None:
        start = found.start()
        out.append(source[i:start])
        end = _literal_end(source, start)
        if end is None:
            return None
        if end == start:  # a lifetime: keep its quote as code
            out.append(source[start])
            i = start + 1
        else:
            out.append(_blank(source[start:end]))
            i = end
    out.append(source[i:])
    return "".join(out)
