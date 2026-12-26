---
id: dec_kxrj5r
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-22T20:11:36.018320Z'
justifies:
- packages/core/src/whypart_core/reasoning/built_on.py::_place
- packages/core/src/whypart_core/reasoning/built_on.py::_making_change
watchers: []
context: A record that is gitignored or never staged is in no commit, so history cannot
  say which change made its code, and built-on detection never fired for it. How should
  such a record be placed in history?
choice: 'Take the first default-branch change after recorded_at that touches a file
  the record anchors as the one that made the code, and count uses only in later changes.
  The current branch counts only if it touches none of those files. No recorded_at,
  or no such change, means quiet. A record committed only on a branch is not guessed
  at: it waits for the merge. This extends dec_k7swdv, which rejected dating by timestamp;
  that still holds for committed records.'
alternatives_rejected:
- Leaving built-on dead for uncommitted ledgers
- Counting every change after recorded_at, which flags the callers that arrived with
  the decision
- Dating records by file modification time, which approval and copying reset
- Requiring the ledger to be committed
assumptions:
- A record is usually written before the code it explains is committed
- An unrelated edit to an anchored file rarely lands between recording and committing
---

## Context

A record that is gitignored or never staged is in no commit, so history cannot say which change made its code, and built-on detection never fired for it. How should such a record be placed in history?

## Choice

Take the first default-branch change after recorded_at that touches a file the record anchors as the one that made the code, and count uses only in later changes. The current branch counts only if it touches none of those files. No recorded_at, or no such change, means quiet. A record committed only on a branch is not guessed at: it waits for the merge. This extends dec_k7swdv, which rejected dating by timestamp; that still holds for committed records.

## Alternatives rejected

- Leaving built-on dead for uncommitted ledgers
- Counting every change after recorded_at, which flags the callers that arrived with the decision
- Dating records by file modification time, which approval and copying reset
- Requiring the ledger to be committed

## Assumptions

- A record is usually written before the code it explains is committed
- An unrelated edit to an anchored file rarely lands between recording and committing
