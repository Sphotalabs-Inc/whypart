---
id: dec_6bsxmy
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-12T20:53:02.318335Z'
justifies:
- packages/core/src/whypart_core/layout.py::LEDGER_DIR
- packages/core/src/whypart_core/legacy.py::migrate_ledger
- packages/core/src/whypart_core/consent.py::migrate_consent_dir
- packages/core/src/whypart_core/importer/scan.py::RULE_BLOCK
watchers: []
context: Existing projects hold their ledger in a directory named after the old product,
  plus a user-level consent directory, environment variables and marker comments written
  into agent rule files. What should happen to them when the name changes, and what
  should happen to this repository's own records?
choice: The ledger directory becomes .whypart. On first run the tool moves the old
  directory to the new name, never copies it, and does nothing when both exist. The
  user-level consent directory moves the same way. The old environment variable names
  and rule-file markers are still read for one or two releases and replaced with the
  new ones when found. In this repository's own records only the path loci that name
  moved source files are rewritten, so that why still resolves; the prose of existing
  records is left as written.
alternatives_rejected:
- Keep the old directory name as the data directory indefinitely, which leaves the
  old name in every user project
- Copy the old directory to the new one, which leaves two ledgers that drift apart
- A hard break with manual migration instructions, which strands every existing ledger
  until its owner reads them
- Rewrite the prose of existing records to the new name, which alters evidence that
  is meant to be append-only
assumptions:
- Old and new directories sit on the same filesystem, so a rename is atomic
- Projects that track the ledger in git will see the move as a delete plus an untracked
  directory and commit it themselves
---

## Context

Existing projects hold their ledger in a directory named after the old product, plus a user-level consent directory, environment variables and marker comments written into agent rule files. What should happen to them when the name changes, and what should happen to this repository's own records?

## Choice

The ledger directory becomes .whypart. On first run the tool moves the old directory to the new name, never copies it, and does nothing when both exist. The user-level consent directory moves the same way. The old environment variable names and rule-file markers are still read for one or two releases and replaced with the new ones when found. In this repository's own records only the path loci that name moved source files are rewritten, so that why still resolves; the prose of existing records is left as written.

## Alternatives rejected

- Keep the old directory name as the data directory indefinitely, which leaves the old name in every user project
- Copy the old directory to the new one, which leaves two ledgers that drift apart
- A hard break with manual migration instructions, which strands every existing ledger until its owner reads them
- Rewrite the prose of existing records to the new name, which alters evidence that is meant to be append-only

## Assumptions

- Old and new directories sit on the same filesystem, so a rename is atomic
- Projects that track the ledger in git will see the move as a delete plus an untracked directory and commit it themselves
