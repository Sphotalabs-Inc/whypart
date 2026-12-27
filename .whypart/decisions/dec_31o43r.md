---
id: dec_31o43r
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-27T22:08:26.614446Z'
justifies:
- packages/core/src/whypart_core/reasoning/why.py::_record_kind
- packages/core/src/whypart_core/reasoning/why.py::_gone_symbols
- packages/core/src/whypart_core/reasoning/anchors.py::missing_symbols
watchers: []
context: A whole-file lookup returned anchors to symbols the file does not declare
  with the same 'symbol' match label as real ones, so an agent could not discount
  them. How should symbol anchors be labelled, including those in a lookup that names
  no line or symbol?
choice: A lookup with no line and no symbol still returns every path::symbol anchor
  in the file. Each is labelled 'symbol', except one naming a symbol the extractor
  is sure the file no longer declares, which gets the existing 'lost' label and so
  sorts last. Unsure cases keep 'symbol'. Lookups with a line or symbol narrow as
  before, and the file is parsed once per lookup.
alternatives_rejected:
- 'Hide anchors to missing symbols from the lookup: a renamed function would silently
  lose its decision'
- 'Add a new match value for a missing symbol: widens the public set of labels when
  ''lost'' already means the anchored code cannot be found'
assumptions:
- A false 'lost' is worse than a false 'symbol', so only the sure case changes
supersedes: dec_oln5ma
---

## Context

A whole-file lookup returned anchors to symbols the file does not declare with the same 'symbol' match label as real ones, so an agent could not discount them. How should symbol anchors be labelled, including those in a lookup that names no line or symbol?

## Choice

A lookup with no line and no symbol still returns every path::symbol anchor in the file. Each is labelled 'symbol', except one naming a symbol the extractor is sure the file no longer declares, which gets the existing 'lost' label and so sorts last. Unsure cases keep 'symbol'. Lookups with a line or symbol narrow as before, and the file is parsed once per lookup.

## Alternatives rejected

- Hide anchors to missing symbols from the lookup: a renamed function would silently lose its decision
- Add a new match value for a missing symbol: widens the public set of labels when 'lost' already means the anchored code cannot be found

## Assumptions

- A false 'lost' is worse than a false 'symbol', so only the sure case changes
