"""Symbol extraction for durable code loci, one extractor per language.

Python uses the stdlib ``ast``; TS/JS and Rust use conservative extractors that mask comments and
strings and return nothing when unsure. A file is routed by its extension: a file
with no extractor yields no symbols rather than being read as Python, so a ``.go`` or ``.txt``
file that happens to parse as Python never yields wrong ones.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from enum import Enum
from pathlib import PurePosixPath

from whypart_core.reasoning.rust_symbols import (
    RUST_EXTENSIONS,
    declared_rust_names,
    extract_rust_symbols,
)
from whypart_core.reasoning.ts_symbols import (
    NO_JSX_EXTENSIONS,
    TS_EXTENSIONS,
    declared_ts_names,
    extract_ts_symbols,
)


class Language(Enum):
    PYTHON = "python"
    TYPESCRIPT = "typescript"
    RUST = "rust"


PYTHON_EXTENSIONS = (".py", ".pyi")
_BY_EXTENSION: dict[str, Language] = {
    **dict.fromkeys(PYTHON_EXTENSIONS, Language.PYTHON),
    **dict.fromkeys(TS_EXTENSIONS, Language.TYPESCRIPT),
    **dict.fromkeys(RUST_EXTENSIONS, Language.RUST),
}
# A script with no extension is read by its shebang: `#!/usr/bin/env python3`, `... node`.
_SHEBANG = "#!"
_SHEBANG_LANGUAGES = (("python", Language.PYTHON), ("node", Language.TYPESCRIPT))


def _extension(path: str) -> str:
    return PurePosixPath(path).suffix.lower()


def _may_hold_jsx(path: str) -> bool:
    """A script run directly by node has no extension and cannot hold JSX; nor can plain .ts."""
    extension = _extension(path)
    return bool(extension) and extension not in NO_JSX_EXTENSIONS


def language_for(path: str, source: str) -> Language | None:
    """The extractor for ``path``: by extension, or by a python or node shebang when it has none."""
    extension = _extension(path)
    if extension:
        return _BY_EXTENSION.get(extension)
    first_line = source.split("\n", 1)[0]
    if not first_line.startswith(_SHEBANG):
        return None
    return next((language for word, language in _SHEBANG_LANGUAGES if word in first_line), None)


@dataclass(frozen=True)
class SymbolSpan:
    """A qualified symbol and its inclusive, one-based line span."""

    name: str
    start: int
    end: int


class _SymbolVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.symbols: list[SymbolSpan] = []
        self._prefix: list[str] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802
        self._visit_symbol(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:  # noqa: N802
        self._visit_symbol(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:  # noqa: N802
        self._visit_symbol(node)

    def _visit_symbol(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef,
    ) -> None:
        name = ".".join([*self._prefix, node.name])
        self.symbols.append(
            SymbolSpan(name=name, start=node.lineno, end=node.end_lineno or node.lineno)
        )
        self._prefix.append(node.name)
        self.generic_visit(node)
        self._prefix.pop()


def _python_symbols(source: str) -> list[SymbolSpan]:
    """Never raises: ``ast.parse`` signals bad input as ``SyntaxError`` or, for null bytes (which
    read back cleanly as UTF-8, so the file read upstream cannot screen them out), ``ValueError``.
    Unparseable source yields no symbols, which degrades `why` to a file-level match.
    """
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return []
    visitor = _SymbolVisitor()
    visitor.visit(tree)
    return visitor.symbols


def extract_symbols(source: str, path: str) -> list[SymbolSpan]:
    """Return all symbol spans for ``path``'s language, nested symbols after parents; [] if none.

    Never raises. Rust may return several spans under one name: ``cfg`` variants.
    """
    language = language_for(path, source)
    if language is Language.PYTHON:
        return _python_symbols(source)
    if language is Language.TYPESCRIPT:
        return [
            SymbolSpan(t.name, t.start, t.end)
            for t in extract_ts_symbols(source, jsx=_may_hold_jsx(path))
        ]
    if language is Language.RUST:
        return [SymbolSpan(r.name, r.start, r.end) for r in extract_rust_symbols(source)]
    return []


def _declared_python_names(source: str) -> set[str] | None:
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            names.update(t.id for t in node.targets if isinstance(t, ast.Name))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
    return names


def declared_names(source: str, path: str) -> set[str] | None:
    """Names declared anywhere in ``source`` (nested functions, module constants); None if unsure.

    Looser than `extract_symbols`, which gives spans for `why` and so stays conservative: this
    only answers whether a name still exists, where being unsure must not read as "gone".
    """
    language = language_for(path, source)
    if language is Language.PYTHON:
        return _declared_python_names(source)
    if language is Language.TYPESCRIPT:
        return declared_ts_names(source, jsx=_may_hold_jsx(path))
    if language is Language.RUST:
        return declared_rust_names(source)
    return None


def symbol_at_line(source: str, line: int, path: str) -> str | None:
    """Return the innermost symbol containing ``line``, or ``None``."""
    matches = [span for span in extract_symbols(source, path) if span.start <= line <= span.end]
    if not matches:
        return None
    return min(matches, key=lambda span: span.end - span.start).name


def symbol_exists(source: str, symbol: str, path: str) -> bool:
    """Return whether a qualified symbol is present in ``source`` (any of its variants)."""
    return any(span.name == symbol for span in extract_symbols(source, path))


def supports(path: str) -> bool:
    """Whether ``path`` may have an extractor, so it is worth reading.

    True for a known extension, and for a file with no extension, which may be a Python script:
    `language_for` decides once the text is read, and a file it rejects simply yields nothing.
    """
    extension = _extension(path)
    return extension in _BY_EXTENSION if extension else True
