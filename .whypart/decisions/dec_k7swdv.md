---
id: dec_k7swdv
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-22T19:52:06.164877Z'
justifies:
- packages/core/src/whypart_core/reasoning/built_on.py::built_on
- packages/core/src/whypart_core/reasoning/built_on.py::_search
- packages/core/src/whypart_core/sync/history.py::changes_between
- packages/core/src/whypart_core/sync/history.py::default_branch
watchers: []
context: A decision that touches nothing sensitive may never be asked about, yet starts
  to matter when other code depends on it. When should such a decision come up for
  review?
choice: 'When a later change is built on it: a first-parent change on the default
  branch after the one that added the record, or the current branch''s committed changes,
  adds a use of a top-level function or class the record anchors, outside the anchored
  files and test files, not merely moved, and still there at HEAD. Code arriving with
  the record does not count. The answer is cached by commit as ids and paths only.'
alternatives_rejected:
- Asking when an anchored file next changes, which fired for 17 of 18 decisions older
  than a week
- Using this as the only trigger, which asks late and never asks about code nothing
  calls
- Dating a change by the record's timestamp, which cannot tell the change that made
  the code from a later one
assumptions:
- The ledger is committed; a gitignored or uncommitted record is never found to be
  built on
---

## Context

A decision that touches nothing sensitive may never be asked about, yet starts to matter when other code depends on it. When should such a decision come up for review?

## Choice

When a later change is built on it: a first-parent change on the default branch after the one that added the record, or the current branch's committed changes, adds a use of a top-level function or class the record anchors, outside the anchored files and test files, not merely moved, and still there at HEAD. Code arriving with the record does not count. The answer is cached by commit as ids and paths only.

## Alternatives rejected

- Asking when an anchored file next changes, which fired for 17 of 18 decisions older than a week
- Using this as the only trigger, which asks late and never asks about code nothing calls
- Dating a change by the record's timestamp, which cannot tell the change that made the code from a later one

## Assumptions

- The ledger is committed; a gitignored or uncommitted record is never found to be built on
