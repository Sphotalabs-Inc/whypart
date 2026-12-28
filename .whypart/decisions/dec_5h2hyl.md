---
id: dec_5h2hyl
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-28T05:26:50.920263Z'
justifies:
- packages/core/src/whypart_core/importer/endpoint.py::is_loopback
watchers: []
context: Which host names count as a model on this machine, needing no consent and
  allowed to use plain http?
choice: Only the literal names localhost, 127.0.0.1 and ::1. A name ending in .localhost
  is treated like any other host.
alternatives_rejected:
- 'Keep accepting .localhost names: whether they stay on this machine depends on the
  resolver'
- 'Resolve the name and check the address: it needs a lookup at check time and the
  answer can differ when the call is made'
assumptions:
- Few local model servers are reached by a .localhost subdomain
---

## Context

Which host names count as a model on this machine, needing no consent and allowed to use plain http?

## Choice

Only the literal names localhost, 127.0.0.1 and ::1. A name ending in .localhost is treated like any other host.

## Alternatives rejected

- Keep accepting .localhost names: whether they stay on this machine depends on the resolver
- Resolve the name and check the address: it needs a lookup at check time and the answer can differ when the call is made

## Assumptions

- Few local model servers are reached by a .localhost subdomain
