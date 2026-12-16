---
id: dec_bco51r
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: reviewed
status: active
proposed_by: ai
approved_by: iharpreet
approved_at: '2026-12-15T05:07:21.129828Z'
recorded_at: '2026-12-15T02:31:22.458809Z'
justifies:
- packages/core/src/whypart_core/sync/repo.py::changed_paths_since
- packages/core/src/whypart_core/sync/repo.py::recent_commit_changes
- packages/core/src/whypart_core/sync/repo.py::file_at_ref
watchers: []
context: whypart's root can be one folder of a larger git repository, but several
  git queries answer with paths relative to the repository top level. Should a subfolder
  root be supported, and if so where should paths be reconciled?
choice: 'Support a subfolder root: every path the git helpers take or return is relative
  to the whypart root, and listings and history are limited to that folder, using
  git''s own --relative option, a ''.'' pathspec and ''./'' in ref:path. Uncommitted
  work is read with diff HEAD plus ls-files --others in place of status --porcelain,
  which always reports top-level paths.'
alternatives_rejected:
- 'Strip the folder prefix from rev-parse --show-prefix off each output: an extra
  git call and string handling in every helper, and status quoting and rename arrows
  would still need parsing'
- 'Resolve the root up to the git top level: ignores the folder the user chose and
  moves where records are read and written'
- 'Refuse init below the top level: blocks a project that lives in one folder of a
  larger repository'
assumptions:
- Paths in decision records are relative to the whypart root
- 'Commit messages stay repository-wide: they are prose, not paths'
---

## Context

whypart's root can be one folder of a larger git repository, but several git queries answer with paths relative to the repository top level. Should a subfolder root be supported, and if so where should paths be reconciled?

## Choice

Support a subfolder root: every path the git helpers take or return is relative to the whypart root, and listings and history are limited to that folder, using git's own --relative option, a '.' pathspec and './' in ref:path. Uncommitted work is read with diff HEAD plus ls-files --others in place of status --porcelain, which always reports top-level paths.

## Alternatives rejected

- Strip the folder prefix from rev-parse --show-prefix off each output: an extra git call and string handling in every helper, and status quoting and rename arrows would still need parsing
- Resolve the root up to the git top level: ignores the folder the user chose and moves where records are read and written
- Refuse init below the top level: blocks a project that lives in one folder of a larger repository

## Assumptions

- Paths in decision records are relative to the whypart root
- Commit messages stay repository-wide: they are prose, not paths
