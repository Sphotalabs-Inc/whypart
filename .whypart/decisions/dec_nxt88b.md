---
id: dec_nxt88b
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-31T06:19:42.357807Z'
justifies:
- packages/core/src/whypart_core/repo_files.py::unlinked_path
- packages/core/src/whypart_core/reasoning/cache.py::CachingEmbedder
- packages/core/src/whypart_core/reasoning/built_on.py::_write_cache
- packages/core/src/whypart_core/reasoning/built_on.py::_read_cache
watchers: []
context: whypart's own caches (embeddings and built-on) still followed symlinks that
  stay inside the repository, on read and sometimes on write. Should caches keep the
  general rule that in-repository links are allowed?
choice: 'No, for caches only: unlinked_path skips the cache on both read and write
  when any step below the root is a symlink. Other repository writes keep the existing
  contained_path rule. This narrows dec_kjrc0j, which stays in force.'
alternatives_rejected:
- Keep contained_path, which lets a committed in-repository link overwrite or feed
  another file
- Refuse in-repository links for every repository write, which breaks legitimate linked
  files
assumptions:
- Nobody links the cache folders on purpose; if they do, the only cost is recomputing
---

## Context

whypart's own caches (embeddings and built-on) still followed symlinks that stay inside the repository, on read and sometimes on write. Should caches keep the general rule that in-repository links are allowed?

## Choice

No, for caches only: unlinked_path skips the cache on both read and write when any step below the root is a symlink. Other repository writes keep the existing contained_path rule. This narrows dec_kjrc0j, which stays in force.

## Alternatives rejected

- Keep contained_path, which lets a committed in-repository link overwrite or feed another file
- Refuse in-repository links for every repository write, which breaks legitimate linked files

## Assumptions

- Nobody links the cache folders on purpose; if they do, the only cost is recomputing
