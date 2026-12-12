---
id: dec_741uoz
ai_tool: claude-code
model: claude-opus-5-5
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-07T11:02:31.605949Z'
justifies:
- packages/core/src/reasonledger_core/reasoning/symbol_loci.py::anchor_line_loci
- packages/core/src/reasonledger_core/reasoning/symbol_loci.py::symbol_locus_warnings
- packages/core/src/reasonledger_core/reasoning/symbol_loci.py::LocusSources
- packages/mcp/src/reasonledger_mcp/tools.py::call_record_decision
watchers: []
context: record_decision upgraded any supported path:line locus to path::symbol, and
  accepted a path::symbol locus with no check. With cfg variants a name can have several
  spans (and a Python getter and setter already share one), so the upgrade could widen
  a locus to code it did not point at. When should a line become a symbol, and when
  should a symbol locus be warned about?
choice: Upgrade path:line to path::symbol only when the innermost symbol at that line
  has exactly one span in the file; otherwise keep the line range and its fingerprint.
  An explicit path::symbol is saved as given but warned about when its file type has
  no extractor (why path:line will not find it) or when it names more than one span
  (it covers every variant). The checks live in core (symbol_loci.py) and read each
  file once per call; the MCP tool only calls them.
alternatives_rejected:
- 'Keep upgrading to the shared name: a line in the Unix variant would also cover
  the Windows variant'
- 'Reject a symbol locus that names several spans: a person may mean the function
  wherever it is compiled'
- 'Qualify variants by their cfg predicate: free-text predicates need normalising
  and a reordered one reads as a rename'
assumptions:
- The rule reads the span list, not the extension, so Python property getter/setter
  lines now keep their line ranges; that is intended
- A symbol locus naming a missing file gets no symbol warning here; locus_problem
  reports it later
---

## Context

record_decision upgraded any supported path:line locus to path::symbol, and accepted a path::symbol locus with no check. With cfg variants a name can have several spans (and a Python getter and setter already share one), so the upgrade could widen a locus to code it did not point at. When should a line become a symbol, and when should a symbol locus be warned about?

## Choice

Upgrade path:line to path::symbol only when the innermost symbol at that line has exactly one span in the file; otherwise keep the line range and its fingerprint. An explicit path::symbol is saved as given but warned about when its file type has no extractor (why path:line will not find it) or when it names more than one span (it covers every variant). The checks live in core (symbol_loci.py) and read each file once per call; the MCP tool only calls them.

## Alternatives rejected

- Keep upgrading to the shared name: a line in the Unix variant would also cover the Windows variant
- Reject a symbol locus that names several spans: a person may mean the function wherever it is compiled
- Qualify variants by their cfg predicate: free-text predicates need normalising and a reordered one reads as a rename

## Assumptions

- The rule reads the span list, not the extension, so Python property getter/setter lines now keep their line ranges; that is intended
- A symbol locus naming a missing file gets no symbol warning here; locus_problem reports it later
