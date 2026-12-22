---
id: dec_do6wyo
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-22T23:05:16.479682Z'
justifies:
- packages/core/src/whypart_core/views/cache.py::_review_stamp
- packages/core/src/whypart_core/sync/history.py::history_tips
- packages/core/src/whypart_core/views/cache.py::build_ledger_view_cached
watchers: []
context: The cached view the local UI serves was rebuilt only when a ledger file changed.
  Who is asked now also depends on the policy file, the personal review level and
  git history, where a new caller arrives in a commit that touches no ledger file.
  How should the cache notice those without reading contents on every poll?
choice: 'Add a review stamp to the cache key and the change stamp the page polls:
  the modified time and size of the policy and level files, each on its own so a removal
  shows, and the default branch and HEAD commit ids asked of git on each request,
  through the same history_tips that built-on uses.'
alternatives_rejected:
- 'Stat files under the git directory: misses worktrees, packed refs and a fetch that
  moves only the remote default branch'
- 'Expire the cache on a timer: rebuilds when nothing changed and shows stale asks
  in between'
- 'Fold the two files into the existing newest-modified-time: removing one of them
  would go unnoticed'
assumptions:
- A few short git calls every few seconds are cheap enough for a local page
- Built-on reads committed content only, so the two commit ids cover its inputs
---

## Context

The cached view the local UI serves was rebuilt only when a ledger file changed. Who is asked now also depends on the policy file, the personal review level and git history, where a new caller arrives in a commit that touches no ledger file. How should the cache notice those without reading contents on every poll?

## Choice

Add a review stamp to the cache key and the change stamp the page polls: the modified time and size of the policy and level files, each on its own so a removal shows, and the default branch and HEAD commit ids asked of git on each request, through the same history_tips that built-on uses.

## Alternatives rejected

- Stat files under the git directory: misses worktrees, packed refs and a fetch that moves only the remote default branch
- Expire the cache on a timer: rebuilds when nothing changed and shows stale asks in between
- Fold the two files into the existing newest-modified-time: removing one of them would go unnoticed

## Assumptions

- A few short git calls every few seconds are cheap enough for a local page
- Built-on reads committed content only, so the two commit ids cover its inputs
