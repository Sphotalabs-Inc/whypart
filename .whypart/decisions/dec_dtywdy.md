---
id: dec_dtywdy
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: reviewed
status: active
proposed_by: ai
approved_by: iharpreet
approved_at: '2026-12-22T04:16:46.347719Z'
recorded_at: '2026-12-22T04:09:38.840724Z'
justifies:
- packages/core/src/whypart_core/reasoning/why.py::_line_locus_kind
- packages/core/src/whypart_core/reasoning/symbol_loci.py::symbol_locus_warnings
- packages/core/src/whypart_core/reasoning/symbol_loci.py::_range_warning
- packages/mcp/src/whypart_mcp/tools.py::_supersede_warnings
watchers: []
context: 'Three gaps in anchoring: a path::symbol query returned every line-range
  decision in the file, a range past end of file or a declared name without a line
  span was recorded silently, and recording a successor gave no sign the old decision
  stays in force until approval. How should lookups and record-time feedback close
  them without changing what is saved?'
choice: A symbol query keeps only line ranges that overlap a span of that symbol,
  and keeps all of them when whypart has no span for the name. Recording still saves
  and warns when a range runs past the end of the file or a declared symbol has no
  span. A record with supersedes gets a warning that the old one stays in force, and
  compact hits carry supersedes when set.
alternatives_rejected:
- 'Return no line-range decisions on a symbol query when the symbol has no span: it
  would hide decisions about that constant'
- 'Refuse a locus that is past the end or has no span: an agent mid-session would
  lose the record instead of fixing the anchor'
- 'Mark the old record superseded as soon as a successor is written: an unapproved
  agent record would then retire a decision a person agreed to'
assumptions:
- The existing ledger audit stays silent about past-end ranges; only recording reports
  them
---

## Context

Three gaps in anchoring: a path::symbol query returned every line-range decision in the file, a range past end of file or a declared name without a line span was recorded silently, and recording a successor gave no sign the old decision stays in force until approval. How should lookups and record-time feedback close them without changing what is saved?

## Choice

A symbol query keeps only line ranges that overlap a span of that symbol, and keeps all of them when whypart has no span for the name. Recording still saves and warns when a range runs past the end of the file or a declared symbol has no span. A record with supersedes gets a warning that the old one stays in force, and compact hits carry supersedes when set.

## Alternatives rejected

- Return no line-range decisions on a symbol query when the symbol has no span: it would hide decisions about that constant
- Refuse a locus that is past the end or has no span: an agent mid-session would lose the record instead of fixing the anchor
- Mark the old record superseded as soon as a successor is written: an unapproved agent record would then retire a decision a person agreed to

## Assumptions

- The existing ledger audit stays silent about past-end ranges; only recording reports them
