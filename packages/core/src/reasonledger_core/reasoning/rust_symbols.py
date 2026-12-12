"""Conservative symbol spans for Rust, with no parser dependency.

Spans cover module-level ``fn``, ``struct``, ``enum``, ``union`` and ``trait`` items, methods with
bodies in ``impl`` blocks (``Type.method``, or ``Type.Trait.method`` for a trait impl) and in
``trait`` bodies (``Trait.method``), and inline ``mod`` blocks, whose items are prefixed with the
module name. The source is masked first (``rust_lex``), then every bracket is paired in one pass,
so walking an item never rescans the file. Whenever an item is ambiguous it gets no span: a wrong
symbol is worse than none, and a locus without one stays a fingerprinted line range.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass

from reasonledger_core.reasoning.rust_lex import mask_rust

RUST_EXTENSIONS = (".rs",)
_IDENT = r"(?:r\#)?[A-Za-z_]\w*"
_VISIBILITY = r"(?:pub(?:\s*\([^)]*\))?\s+)?"
_FN = re.compile(
    rf"{_VISIBILITY}(?:(?:default|const|async|unsafe|safe|extern)\s+)*fn\s+(?P<name>{_IDENT})"
)
_TYPE_ITEM = re.compile(
    rf"{_VISIBILITY}(?:(?:unsafe|auto)\s+)*(?P<kind>struct|enum|union|trait|mod)\s+(?P<name>{_IDENT})"
)
_IMPL = re.compile(r"(?:(?:unsafe|default)\s+)*impl\b\s*")
_CFG = re.compile(r"\[\s*cfg\s*\(")
_WHERE = re.compile(r"\bwhere\b")
# `Box<dyn Trait>` is a plain path, but its methods belong to the trait object, not to `Box`.
_TRAIT_OBJECT = re.compile(r"\b(?:dyn|impl)\b")
_FOR = re.compile(r"\bfor\b(?!\s*<)")  # `for<'a>` is a higher-ranked bound, not `Trait for Type`
_PATH = re.compile(rf"(?:::)?(?:{_IDENT}\s*::\s*)*(?P<name>{_IDENT})\s*(?:<.*>)?", re.DOTALL)
_GENERIC_PARAM = re.compile(rf"(?:^|,)\s*(?:const\s+)?(?P<name>{_IDENT})")
_DECLARED = re.compile(
    rf"\b(?:fn|struct|enum|union|trait|type|mod|const|static)\s+(?P<name>{_IDENT})"
    rf"|\bmacro_rules!\s*(?P<macro>{_IDENT})"
)
_OPENERS, _CLOSERS = "([{", ")]}"


@dataclass(frozen=True)
class RustSpan:
    name: str
    start: int
    end: int


@dataclass(frozen=True)
class _Item:
    name: str
    start: int
    end: int
    gated: bool  # behind #[cfg(...)], itself or through an enclosing impl, trait or mod


def _bare(name: str) -> str:
    return name.removeprefix("r#")


def _pairs(text: str) -> list[int] | None:
    """For each opening bracket, the index of its closing one; None when unbalanced."""
    pairs = [-1] * len(text)
    stack: list[int] = []
    for i, c in enumerate(text):
        if c in _OPENERS:
            stack.append(i)
        elif c in _CLOSERS:
            if not stack or _OPENERS.index(text[stack[-1]]) != _CLOSERS.index(c):
                return None
            pairs[stack.pop()] = i
    return None if stack else pairs


def _angle_depth(text: str) -> int:
    """Open ``<`` minus ``>`` in ``text``, ignoring the arrows ``->`` and ``=>``."""
    depth = 0
    for i, c in enumerate(text):
        if c == "<":
            depth += 1
        elif c == ">" and text[i - 1 : i] not in ("-", "="):
            depth = max(depth - 1, 0)
    return depth


def _plain_path(text: str) -> str | None:
    found = _PATH.fullmatch(text.strip())
    return _bare(found["name"]) if found else None


def _impl_owner(header: str) -> tuple[str, ...] | None:
    """``(Type,)`` or ``(Type, Trait)`` for an impl header; None when the self type is not plain."""
    rest = header[_IMPL.match(header).end() :]  # type: ignore[union-attr]
    generics: set[str] = set()
    if rest.startswith("<"):
        close = next((j for j in range(1, len(rest) + 1) if _angle_depth(rest[:j]) == 0), None)
        if close is None:
            return None
        inner = rest[1 : close - 1]
        generics = {_bare(g["name"]) for g in _GENERIC_PARAM.finditer(inner) if g["name"]}
        rest = rest[close:]
    rest = _WHERE.split(rest, maxsplit=1)[0]
    split = next((f for f in _FOR.finditer(rest) if _angle_depth(rest[: f.start()]) == 0), None)
    trait_text, self_text = (rest[: split.start()], rest[split.end() :]) if split else ("", rest)
    self_name = _plain_path(self_text) if not _TRAIT_OBJECT.search(self_text) else None
    if self_name is None or self_name in generics:
        return None
    if not split:
        return (self_name,)
    trait_name = _plain_path(trait_text) if not trait_text.strip().startswith("!") else None
    return (self_name, trait_name) if trait_name else None


class _Scanner:
    def __init__(self, text: str, pairs: list[int]) -> None:
        self.text, self.pairs = text, pairs
        self.line_starts = [0] + [i + 1 for i, c in enumerate(text) if c == "\n"]

    def line(self, index: int) -> int:
        return bisect_right(self.line_starts, index)

    def skip_space(self, i: int, end: int) -> int:
        while i < end and self.text[i].isspace():
            i += 1
        return i

    def header_end(self, i: int, end: int) -> tuple[int | None, bool]:
        """Index of the ``{`` or ``;`` ending the item header at ``i``, and whether it is unsure.

        A ``{`` inside angle brackets is a const-generic argument, not a body: it is stepped
        over and the item is marked unsure, so the scan stays aligned with the next item.
        """
        angle, unsure, j = 0, False, i
        while j < end:
            c = self.text[j]
            if c in "([" or (c == "{" and angle > 0):
                unsure = unsure or c == "{"
                j = self.pairs[j] + 1
                continue
            if c in ";{":
                return j, unsure
            if c == "<":
                angle += 1
            elif c == ">" and self.text[j - 1] not in "-=":
                angle = max(angle - 1, 0)
            j += 1
        return None, unsure

    def items(self, start: int, end: int, prefix: tuple[str, ...], gated: bool) -> Iterator[_Item]:
        i = self.skip_space(start, end)
        while i < end:
            item_gated = gated
            while self.text.startswith("#", i):
                j = self.skip_space(i + 1, end)
                j = self.skip_space(j + 1, end) if self.text.startswith("!", j) else j
                if j >= end or self.text[j] != "[":
                    return  # not an attribute: the rest of this block is unsure
                item_gated = item_gated or bool(_CFG.match(self.text, j))
                i = self.skip_space(self.pairs[j] + 1, end)
            stop, unsure = self.header_end(i, end)
            if stop is None:
                return
            if not unsure:
                yield from self.item(i, stop, prefix, item_gated)
            i = self.skip_space((self.pairs[stop] if self.text[stop] == "{" else stop) + 1, end)

    def item(self, start: int, stop: int, prefix: tuple[str, ...], gated: bool) -> Iterator[_Item]:
        header = self.text[start:stop]
        body = self.text[stop] == "{"
        close = self.pairs[stop] if body else stop
        lines = (self.line(start), self.line(close))
        if found := _FN.match(header):
            if body:
                yield _Item(".".join((*prefix, _bare(found["name"]))), *lines, gated)
        elif found := _TYPE_ITEM.match(header):
            name = (*prefix, _bare(found["name"]))
            if found["kind"] in ("mod", "trait") and not body:
                return  # `mod x;` lives in another file; `trait A = B;` is an alias
            yield _Item(".".join(name), *lines, gated)
            if found["kind"] in ("mod", "trait"):
                yield from self.items(stop + 1, close, name, gated)
        elif body and _IMPL.match(header) and (owner := _impl_owner(header)) is not None:
            yield from self.items(stop + 1, close, (*prefix, *owner), gated)


def _without_ambiguous(items: list[_Item]) -> list[RustSpan]:
    """Drop every span of a repeated name, unless each one is a ``cfg`` variant."""
    by_name: dict[str, list[_Item]] = defaultdict(list)
    for item in items:
        by_name[item.name].append(item)
    return [
        RustSpan(item.name, item.start, item.end)
        for item in items
        if len(by_name[item.name]) == 1 or all(other.gated for other in by_name[item.name])
    ]


def extract_rust_symbols(source: str) -> list[RustSpan]:
    """Item spans as described in the module docstring; [] when the file cannot be read."""
    text = mask_rust(source)
    pairs = _pairs(text) if text is not None else None
    if text is None or pairs is None:
        return []
    return _without_ambiguous(list(_Scanner(text, pairs).items(0, len(text), (), False)))


def declared_rust_names(source: str) -> set[str] | None:
    """Every item or macro name declared at any depth; None when unsure.

    For asking whether a name still exists, not where it is (decision dec_g2ib1g): nested
    functions, constants and ``macro_rules!`` count here though they get no span.
    """
    text = mask_rust(source)
    if text is None:
        return None
    return {_bare(found["name"] or found["macro"]) for found in _DECLARED.finditer(text)}
