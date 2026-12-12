---
id: dec_udzy3n
ai_tool: claude-code
model: claude-opus-5-5
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-07T11:02:31.558153Z'
justifies:
- packages/core/src/reasonledger_core/reasoning/symbols.py::language_for
- packages/core/src/reasonledger_core/reasoning/symbols.py::extract_symbols
- packages/core/src/reasonledger_core/reasoning/symbols.py::declared_names
- packages/core/src/reasonledger_core/reasoning/symbols.py::supports
watchers: []
context: extract_symbols read any file that was not TS/JS as Python, so a .go, .rs
  or .txt file whose text happened to parse as Python yielded wrong symbols, and each
  caller decided support with its own extension check. How should a file be routed
  to a symbol extractor?
choice: One table from extension to language (Python for .py and .pyi, TypeScript
  for .ts/.tsx/.js/.jsx, Rust for .rs) used by extract_symbols, declared_names and
  supports. A file with no extension is Python only when its first line is a shebang
  naming python. Any other file yields no symbols and declared_names returns None.
  path is now a required argument.
alternatives_rejected:
- 'Keep the Python fallback and add .rs beside it: a file that happens to parse as
  Python keeps yielding wrong symbols'
- 'Drop the fallback without .pyi and shebang scripts: removes correct symbols that
  stub files and extensionless Python scripts get today'
assumptions:
- supports() returns True for extensionless paths so callers read them; language_for
  then decides from the shebang and rejects the rest
- .mjs, .cjs and .mts got no symbols before and still get none
---

## Context

extract_symbols read any file that was not TS/JS as Python, so a .go, .rs or .txt file whose text happened to parse as Python yielded wrong symbols, and each caller decided support with its own extension check. How should a file be routed to a symbol extractor?

## Choice

One table from extension to language (Python for .py and .pyi, TypeScript for .ts/.tsx/.js/.jsx, Rust for .rs) used by extract_symbols, declared_names and supports. A file with no extension is Python only when its first line is a shebang naming python. Any other file yields no symbols and declared_names returns None. path is now a required argument.

## Alternatives rejected

- Keep the Python fallback and add .rs beside it: a file that happens to parse as Python keeps yielding wrong symbols
- Drop the fallback without .pyi and shebang scripts: removes correct symbols that stub files and extensionless Python scripts get today

## Assumptions

- supports() returns True for extensionless paths so callers read them; language_for then decides from the shebang and rejects the rest
- .mjs, .cjs and .mts got no symbols before and still get none
