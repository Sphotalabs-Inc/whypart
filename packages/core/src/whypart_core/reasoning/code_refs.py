"""Lines where a file uses a function or class that it imported from a given file.

A name appearing in a file says little: it may sit in a string or belong to another function. A
use counts only when the file imports the name (or its module) from one of the given files, or
from a package that re-exports it, and then refers to it in code. Python is read with ``ast``;
JS and TS in ``ts_refs``. Anything that cannot be read or resolved gives no lines: a missed use
costs little here, a wrong one costs trust.
"""

from __future__ import annotations

import ast
import sys
from collections.abc import Callable, Iterator
from pathlib import PurePosixPath

from whypart_core.reasoning.symbols import Language, language_for
from whypart_core.reasoning.ts_refs import ts_use_lines

# How many packages a re-export may be followed through.
REEXPORT_DEPTH = 3
_PACKAGE_FILE = "__init__"

# Returns a repository file's text, or None when it cannot be read.
Reader = Callable[[str], str | None]


def _module_parts(path: str) -> tuple[str, ...]:
    parts = PurePosixPath(path).with_suffix("").parts
    return parts[:-1] if parts and parts[-1] == _PACKAGE_FILE else parts


class _Imports:
    """Whether an import written in one file reaches ``name`` in one of the anchored files."""

    def __init__(self, name: str, anchored: set[str], read: Reader) -> None:
        self.name = name
        self.read = read
        self.targets = [_module_parts(path) for path in anchored]

    def _dotted(self, module: str, level: int, user: str) -> tuple[tuple[str, ...], bool]:
        """``(parts, exact)``: a relative import names one path, an absolute one a path's tail."""
        words = tuple(module.split(".")) if module else ()
        if not level:
            stdlib = bool(words) and words[0] in sys.stdlib_module_names
            return (() if stdlib else words), False
        folder = PurePosixPath(user).parent.parts
        kept = len(folder) - (level - 1)
        return ((*folder[:kept], *words) if kept >= 0 else ()), True

    def is_anchored(self, module: str, level: int, user: str) -> bool:
        parts, exact = self._dotted(module, level, user)
        if not parts:
            return False
        return any(
            target == parts if exact else target[-len(parts) :] == parts for target in self.targets
        )

    def _packages(self, parts: tuple[str, ...], exact: bool) -> Iterator[str]:
        """``__init__.py`` paths the module could be, among the folders above an anchored file."""
        for target in self.targets:
            for end in range(len(parts), len(target)):
                head = target[:end]
                if head == parts if exact else head[-len(parts) :] == parts:
                    yield str(PurePosixPath(*head, f"{_PACKAGE_FILE}.py"))

    def reaches(self, module: str, level: int, user: str, depth: int = REEXPORT_DEPTH) -> bool:
        """Whether importing ``name`` from ``module`` gets the anchored one."""
        if self.is_anchored(module, level, user):
            return True
        parts, exact = self._dotted(module, level, user)
        if not depth or not parts:
            return False
        for package in self._packages(parts, exact):
            tree = _parse(self.read(package))
            if tree is None:
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.ImportFrom):
                    continue
                exports = any(
                    alias.name == "*" or (alias.asname or alias.name) == alias.name == self.name
                    for alias in node.names
                )
                if exports and self.reaches(node.module or "", node.level, package, depth - 1):
                    return True
        return False


def _parse(source: str | None) -> ast.Module | None:
    if source is None:
        return None
    try:
        return ast.parse(source)
    except (SyntaxError, ValueError):
        return None


def _bindings(tree: ast.Module, imports: _Imports, user: str) -> tuple[set[str], set[str]]:
    """``(local names for the function or class, dotted prefixes that hold it)``."""
    direct: set[str] = set()
    modules: set[str] = set()
    name = imports.name
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules |= {a.asname or a.name for a in node.names if imports.reaches(a.name, 0, user)}
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            for alias in node.names:
                if alias.name == name:
                    if imports.reaches(base, node.level, user):
                        direct.add(alias.asname or name)
                    continue
                submodule = f"{base}.{alias.name}" if base else alias.name
                if imports.reaches(submodule, node.level, user):
                    modules.add(alias.asname or alias.name)
    return direct, modules


def _dotted_name(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _dotted_name(node.value)
        return None if base is None else f"{base}.{node.attr}"
    return None


def _python_use_lines(source: str, user: str, imports: _Imports) -> set[int]:
    tree = _parse(source)
    if tree is None:
        return set()
    direct, modules = _bindings(tree, imports, user)
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            if node.id in direct and isinstance(node.ctx, ast.Load):
                lines.add(node.lineno)
        elif (
            isinstance(node, ast.Attribute)
            and node.attr == imports.name
            and _dotted_name(node.value) in modules
        ):
            lines.add(node.end_lineno or node.lineno)
    return lines


def imported_use_lines(
    source: str, path: str, *, name: str, anchored: set[str], read: Reader
) -> set[int]:
    """One-based lines of ``source`` (the file at ``path``) that use ``name`` from ``anchored``."""
    language = language_for(path, source)
    if language is Language.PYTHON:
        return _python_use_lines(source, path, _Imports(name, anchored, read))
    if language is Language.TYPESCRIPT:
        return ts_use_lines(source, path, name=name, anchored=anchored, read=read)
    return set()
