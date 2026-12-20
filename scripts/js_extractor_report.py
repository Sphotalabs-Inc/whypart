"""Measure how often the JS/TS masker gives up on real code, and compare runs.

Usage:  uv run python scripts/js_extractor_report.py [ROOT ...] [--out FILE] [--baseline FILE]

The masker returns None when it cannot tell code from strings, comments, regexes or JSX;
the extractor then yields no symbols for that file, so a give-up is a silent miss. This
walks ROOT (default: the home directory), masks each unique own-code file once, and prints
a short summary: totals, the give-up rate per extension, and the failing paths.

--out writes the failing paths, one per line. --baseline reads such a file from an earlier
run and reports which files are now fixed, still failing, or newly failing (exit status 1
if any is new), so a change to the scanner can be judged against the code it must cope
with. Read-only. Not a CI check: the corpus is whatever is on the machine running it.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from whypart_core.reasoning.ts_symbols import NO_JSX_EXTENSIONS, TS_EXTENSIONS, _mask

SKIPPED_DIRS = frozenset(
    {
        "Library",
        ".Trash",
        ".cache",
        "node_modules",
        "dist",
        "build",
        ".next",
        ".venv",
        "site-packages",
        ".git",
    }
)
SKIPPED_SUFFIXES = (".min.js", ".d.ts")
MAX_FILE_BYTES = 300_000
MAX_PATHS_SHOWN = 10


def candidate_files(roots: list[Path]) -> Iterator[Path]:
    for root in roots:
        for directory, subdirs, names in os.walk(root):
            subdirs[:] = [d for d in subdirs if d not in SKIPPED_DIRS]
            for name in names:
                if name.endswith(TS_EXTENSIONS) and not name.endswith(SKIPPED_SUFFIXES):
                    yield Path(directory, name)


def read_source(path: Path) -> str | None:
    try:
        if not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
            return None
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def measure(roots: list[Path]) -> tuple[Counter[str], list[str]]:
    """Count unique files per extension and list the paths the masker gives up on."""
    seen: set[str] = set()
    totals: Counter[str] = Counter()
    failed: list[str] = []
    for path in candidate_files(roots):
        source = read_source(path)
        if source is None:
            continue
        digest = hashlib.sha256(source.encode()).hexdigest()
        if digest in seen:
            continue
        seen.add(digest)
        totals[path.suffix] += 1
        if _mask(source, jsx=path.suffix not in NO_JSX_EXTENSIONS) is None:
            failed.append(str(path))
    return totals, failed


def print_summary(totals: Counter[str], failed: list[str]) -> None:
    by_extension = Counter(Path(p).suffix for p in failed)
    count = sum(totals.values())
    rate = 100 * len(failed) / count if count else 0.0
    print(f"{count} unique files; masker gave up on {len(failed)} ({rate:.1f}%)")
    for extension in sorted(totals):
        print(f"  {extension:5} {by_extension[extension]:5} / {totals[extension]}")
    for path in failed[:MAX_PATHS_SHOWN]:
        print(f"  gave up: {path}")
    if len(failed) > MAX_PATHS_SHOWN:
        print(f"  ... {len(failed) - MAX_PATHS_SHOWN} more (use --out to list them all)")


def compare(baseline: set[str], failed: list[str]) -> int:
    """Print how this run differs from a baseline; return the number of new failures."""
    now = set(failed)
    new = sorted(now - baseline)
    print(
        f"vs baseline: {len(baseline - now)} no longer fail or are gone, "
        f"{len(now & baseline)} still fail, {len(new)} newly fail"
    )
    for path in new[:MAX_PATHS_SHOWN]:
        print(f"  new: {path}")
    return len(new)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("roots", nargs="*", type=Path, default=[Path.home()])
    parser.add_argument("--out", type=Path, help="write failing paths here")
    parser.add_argument("--baseline", type=Path, help="failing paths from an earlier run")
    args = parser.parse_args(argv)

    totals, failed = measure(args.roots)
    print_summary(totals, failed)
    if args.out:
        args.out.write_text("\n".join(failed) + ("\n" if failed else ""))
    if args.baseline:
        return 1 if compare(set(args.baseline.read_text().splitlines()), failed) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
