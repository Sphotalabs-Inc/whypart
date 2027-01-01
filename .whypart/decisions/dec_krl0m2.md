---
id: dec_krl0m2
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2027-01-01T22:56:49.682747Z'
justifies:
- packages/core/src/whypart_core/importer/llm.py::http_post_json
- packages/core/src/whypart_core/importer/endpoint.py::is_default_local
watchers: []
context: A model on this machine needs no consent, yet a proxy setting could carry
  its prompt and key away, and a committed config could send any environment variable
  to the default local port. What may a loopback call carry and how is it sent?
choice: Calls to a loopback address skip all proxies, and no API key is sent to the
  default local address, whatever the config names.
alternatives_rejected:
- 'Ask consent for a key even on this machine: adds a prompt to every local setup'
- 'Ask users to set no_proxy: the safe behaviour would depend on each shell'
assumptions:
- A local server that needs a key can listen on another port
---

## Context

A model on this machine needs no consent, yet a proxy setting could carry its prompt and key away, and a committed config could send any environment variable to the default local port. What may a loopback call carry and how is it sent?

## Choice

Calls to a loopback address skip all proxies, and no API key is sent to the default local address, whatever the config names.

## Alternatives rejected

- Ask consent for a key even on this machine: adds a prompt to every local setup
- Ask users to set no_proxy: the safe behaviour would depend on each shell

## Assumptions

- A local server that needs a key can listen on another port
