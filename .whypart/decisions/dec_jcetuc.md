---
id: dec_jcetuc
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-15T03:28:01.367951Z'
justifies:
- packages/core/src/whypart_core/sync/repo.py::_git
watchers: []
context: Git output was decoded with the locale's code page, which garbles non-ASCII
  names on Windows, and a byte invalid in that encoding raises out of helpers that
  promise not to. Which decoding should git output use, and what should happen to
  invalid bytes?
choice: Decode as UTF-8 in the single git runner, replacing bytes that are not valid
  UTF-8.
alternatives_rejected:
- 'Keep the locale''s encoding: wrong for git''s output on a Windows code page'
- 'UTF-8 with surrogateescape: preserves odd POSIX file names, but the surrogates
  fail later when written to JSON or a UTF-8 file'
- 'Strict UTF-8: one old file or latin-1 config value would crash a command'
assumptions:
- Git emits paths and log messages as UTF-8 by default
- A file whose name is not valid UTF-8 is rare enough that showing it with a replacement
  character is acceptable
---

## Context

Git output was decoded with the locale's code page, which garbles non-ASCII names on Windows, and a byte invalid in that encoding raises out of helpers that promise not to. Which decoding should git output use, and what should happen to invalid bytes?

## Choice

Decode as UTF-8 in the single git runner, replacing bytes that are not valid UTF-8.

## Alternatives rejected

- Keep the locale's encoding: wrong for git's output on a Windows code page
- UTF-8 with surrogateescape: preserves odd POSIX file names, but the surrogates fail later when written to JSON or a UTF-8 file
- Strict UTF-8: one old file or latin-1 config value would crash a command

## Assumptions

- Git emits paths and log messages as UTF-8 by default
- A file whose name is not valid UTF-8 is rare enough that showing it with a replacement character is acceptable
