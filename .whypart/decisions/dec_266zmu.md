---
id: dec_266zmu
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-30T02:58:35.756462Z'
justifies:
- packages/core/src/whypart_core/importer/config.py::ExtractorConfig
- packages/core/src/whypart_core/importer/endpoint.py:19-20
- packages/core/src/whypart_core/consent.py::missing_classes
watchers: []
context: '`config --provider local` without a base_url was accepted, and the next
  model call asked for consent to send data off the machine to an unset address. What
  should a local provider with no base_url mean?'
choice: 'It means Ollama at http://127.0.0.1:11434. The config model fills the address
  in, so config writes it and configs already committed without one load with it;
  being loopback, it needs no consent. openai_compatible gets no default: with no
  base_url it skips the consent question, sends nothing and reports that base_url
  is required.'
alternatives_rejected:
- 'Refuse a local provider without base_url: every local user has to type the usual
  address, and committed configs without one stop working'
- 'Default the address only where the request is built: consent and the module mapper
  would still read the missing address as off this machine'
- 'Refuse openai_compatible without base_url at config load: a wider change than correcting
  the message'
assumptions:
- The local provider speaks Ollama's /api/chat, so a server on another port or host
  is named with base_url
---

## Context

`config --provider local` without a base_url was accepted, and the next model call asked for consent to send data off the machine to an unset address. What should a local provider with no base_url mean?

## Choice

It means Ollama at http://127.0.0.1:11434. The config model fills the address in, so config writes it and configs already committed without one load with it; being loopback, it needs no consent. openai_compatible gets no default: with no base_url it skips the consent question, sends nothing and reports that base_url is required.

## Alternatives rejected

- Refuse a local provider without base_url: every local user has to type the usual address, and committed configs without one stop working
- Default the address only where the request is built: consent and the module mapper would still read the missing address as off this machine
- Refuse openai_compatible without base_url at config load: a wider change than correcting the message

## Assumptions

- The local provider speaks Ollama's /api/chat, so a server on another port or host is named with base_url
