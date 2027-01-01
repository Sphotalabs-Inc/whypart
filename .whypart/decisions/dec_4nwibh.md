---
id: dec_4nwibh
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2027-01-01T07:10:17.337800Z'
justifies:
- packages/core/src/whypart_core/decisions/narrowing.py::link_decision
- packages/mcp/src/whypart_mcp/links.py::call_link_decision
watchers: []
context: The decisions a new record shares code with are known only once it is written.
  How does an agent add a link the user agrees to afterwards?
choice: A write tool, link_decision, that adds narrows or supersedes to a record that
  is still pending and in force, and refuses one with a verdict.
alternatives_rejected:
- 'Refuse the first record_decision call until the matches are acknowledged: changes
  the contract for every agent and adds a round trip'
- 'Record a second decision carrying the link: ids are never reused, so it duplicates
  the record'
- 'Have the agent edit the decision file: skips validation and the PII linter'
assumptions: []
---

## Context

The decisions a new record shares code with are known only once it is written. How does an agent add a link the user agrees to afterwards?

## Choice

A write tool, link_decision, that adds narrows or supersedes to a record that is still pending and in force, and refuses one with a verdict.

## Alternatives rejected

- Refuse the first record_decision call until the matches are acknowledged: changes the contract for every agent and adds a round trip
- Record a second decision carrying the link: ids are never reused, so it duplicates the record
- Have the agent edit the decision file: skips validation and the PII linter
