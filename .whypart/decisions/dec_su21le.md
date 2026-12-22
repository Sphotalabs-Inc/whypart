---
id: dec_su21le
ai_tool: claude-code
model: claude-sonnet-5-6
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-22T19:52:06.258401Z'
justifies:
- packages/core/src/whypart_core/reasoning/ts_symbols.py::_jsx_blanked
- packages/core/src/whypart_core/reasoning/ts_symbols.py::mask_ts
- packages/core/src/whypart_core/reasoning/jsx_scan.py::skip_element
watchers: []
context: 'The JS and TS masker blanks each JSX element whole, so calls inside its
  braces were invisible when looking for uses: on local React code 92 of 1596 imported
  functions showed none. How should uses read the code inside JSX?'
choice: Have the element skipper also collect the span inside each brace container,
  and mask those spans as code when the caller asks for it. Symbol extraction still
  blanks elements whole. Component tags are matched separately in the source. The
  same check then found 1590 uses, the other 6 being imports never called.
alternatives_rejected:
- Masking with JSX turned off, where apostrophes and closing tags in element text
  make the masker give up
- Searching the original source for the name, which counts element text and strings
- Leaving JSX uses undetected
assumptions: []
---

## Context

The JS and TS masker blanks each JSX element whole, so calls inside its braces were invisible when looking for uses: on local React code 92 of 1596 imported functions showed none. How should uses read the code inside JSX?

## Choice

Have the element skipper also collect the span inside each brace container, and mask those spans as code when the caller asks for it. Symbol extraction still blanks elements whole. Component tags are matched separately in the source. The same check then found 1590 uses, the other 6 being imports never called.

## Alternatives rejected

- Masking with JSX turned off, where apostrophes and closing tags in element text make the masker give up
- Searching the original source for the name, which counts element text and strings
- Leaving JSX uses undetected
