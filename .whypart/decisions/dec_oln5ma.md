---
id: dec_oln5ma
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-20T16:04:10.744844Z'
justifies:
- packages/core/src/whypart_core/reasoning/why.py::_matches_symbol
- packages/mcp/tests/test_mcp_decisions_for.py::test_decisions_for_whole_file_finds_symbol_anchored_decisions
watchers: []
context: A whole-file lookup (decisions_for with no line, or why on a bare path) returned
  nothing for decisions anchored to a function, because symbol anchors only matched
  when the query carried a line or an explicit symbol. How should a query that names
  neither treat symbol anchors in that file?
choice: When the query has no line and no symbol, every path::symbol anchor in that
  file matches and is reported as a symbol match, the same way every line anchor already
  matches a whole-file query. Queries with a line or symbol still narrow to that symbol.
alternatives_rejected:
- Resolve every symbol in the file and return only matches for symbols that still
  exist, which reads and parses the file on every lookup and would hide decisions
  whose symbol moved or was renamed
- Leave matching alone and have decisions_for list the nearby decisions on a miss,
  which keeps the primary result empty for the exact lookup agents are told to run
  before editing
- Report whole-file symbol matches as file-level, which would blur them with decisions
  that are anchored to the whole file
assumptions:
- Over-returning decisions for a whole-file query is safer than missing one, because
  the caller is about to edit the file and can narrow with a line
---

## Context

A whole-file lookup (decisions_for with no line, or why on a bare path) returned nothing for decisions anchored to a function, because symbol anchors only matched when the query carried a line or an explicit symbol. How should a query that names neither treat symbol anchors in that file?

## Choice

When the query has no line and no symbol, every path::symbol anchor in that file matches and is reported as a symbol match, the same way every line anchor already matches a whole-file query. Queries with a line or symbol still narrow to that symbol.

## Alternatives rejected

- Resolve every symbol in the file and return only matches for symbols that still exist, which reads and parses the file on every lookup and would hide decisions whose symbol moved or was renamed
- Leave matching alone and have decisions_for list the nearby decisions on a miss, which keeps the primary result empty for the exact lookup agents are told to run before editing
- Report whole-file symbol matches as file-level, which would blur them with decisions that are anchored to the whole file

## Assumptions

- Over-returning decisions for a whole-file query is safer than missing one, because the caller is about to edit the file and can narrow with a line
