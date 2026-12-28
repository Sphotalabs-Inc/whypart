---
id: dec_g0mip7
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-27T22:08:27.191960Z'
justifies:
- packages/core/src/whypart_core/decisions/service.py::_matches_query
watchers: []
context: query_decisions without semantic matched the whole query as one substring,
  so two words that both appear in a record, but apart, found nothing. What should
  plain matching do?
choice: Split the query on whitespace and keep a record only when every word appears
  in it, case-insensitively, in any order and also inside a longer word. An empty
  query still matches all. Every record the old phrase match returned is still returned.
alternatives_rejected:
- 'Match any word and rank by hits: common words would return most of the ledger'
- 'Match whole words only: drops results the substring match returned, such as a stem
  inside a longer word'
- 'Keep the phrase match and point people to semantic: a plain two-word query keeps
  failing silently'
assumptions: []
---

## Context

query_decisions without semantic matched the whole query as one substring, so two words that both appear in a record, but apart, found nothing. What should plain matching do?

## Choice

Split the query on whitespace and keep a record only when every word appears in it, case-insensitively, in any order and also inside a longer word. An empty query still matches all. Every record the old phrase match returned is still returned.

## Alternatives rejected

- Match any word and rank by hits: common words would return most of the ledger
- Match whole words only: drops results the substring match returned, such as a stem inside a longer word
- Keep the phrase match and point people to semantic: a plain two-word query keeps failing silently
