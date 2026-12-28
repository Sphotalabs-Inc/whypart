"""Appending one rule to a repo's .gitignore without touching any other line."""

from __future__ import annotations

from pathlib import Path

from whypart_core.repo_files import contained_path

GITIGNORE = ".gitignore"


def has_ignore_rule(root: Path, rule: str) -> bool:
    path = root / GITIGNORE
    return path.is_file() and rule in path.read_text(encoding="utf-8").splitlines()


def append_ignore_rule(root: Path, rule: str, *, dry_run: bool = False) -> str | None:
    """Add ``rule`` to ``root``/.gitignore when absent; say what was done, else None.

    ``dry_run`` says what would be done and writes nothing.
    """
    path = contained_path(root, root / GITIGNORE)
    if path.is_file():
        contents = path.read_text(encoding="utf-8")
        if rule in contents.splitlines():
            return None
        separator = "" if not contents or contents.endswith("\n") else "\n"
        if not dry_run:
            path.write_text(f"{contents}{separator}{rule}\n", encoding="utf-8")
        return f"updated {GITIGNORE}"
    if not dry_run:
        path.write_text(f"{rule}\n", encoding="utf-8")
    return f"created {GITIGNORE}"
