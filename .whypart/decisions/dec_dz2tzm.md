---
id: dec_dz2tzm
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-22T19:52:06.219429Z'
justifies:
- packages/core/src/whypart_core/reasoning/code_refs.py::imported_use_lines
- packages/core/src/whypart_core/reasoning/ts_refs.py::ts_use_lines
watchers: []
context: Matching a function name as text in added lines flagged 9 decisions on this
  repository, 4 of them falsely, all names inside strings or docstrings. What counts
  as using a name?
choice: A reference in code by a file that imports the name, or its module, from an
  anchored file or a package that re-exports it. Python is read with ast; JS and TS
  with the existing masker, following relative specifiers only. Anything unparsable,
  unresolved or in another language counts as no use.
alternatives_rejected:
- Matching the name as text
- Requiring only a code reference without an import, which confuses functions that
  share a name
- A button to dismiss a false use, left until false alarms still appear
- Adding a parser dependency for JS and TS
assumptions:
- A missed use costs less than a false ask, because a missed record only stays unreviewed
- Path aliases and package specifiers are rare enough among the code that matters
  to skip
---

## Context

Matching a function name as text in added lines flagged 9 decisions on this repository, 4 of them falsely, all names inside strings or docstrings. What counts as using a name?

## Choice

A reference in code by a file that imports the name, or its module, from an anchored file or a package that re-exports it. Python is read with ast; JS and TS with the existing masker, following relative specifiers only. Anything unparsable, unresolved or in another language counts as no use.

## Alternatives rejected

- Matching the name as text
- Requiring only a code reference without an import, which confuses functions that share a name
- A button to dismiss a false use, left until false alarms still appear
- Adding a parser dependency for JS and TS

## Assumptions

- A missed use costs less than a false ask, because a missed record only stays unreviewed
- Path aliases and package specifiers are rare enough among the code that matters to skip
