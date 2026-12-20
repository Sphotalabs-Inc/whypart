---
id: dec_7ciml9
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: ai
recorded_at: '2026-12-20T16:42:54.208418Z'
justifies:
- packages/core/src/whypart_core/reasoning/jsx_scan.py::skip_element
- packages/core/src/whypart_core/reasoning/jsx_scan.py::skip_braces
- packages/core/src/whypart_core/reasoning/ts_symbols.py::_mask
- packages/core/src/whypart_core/reasoning/ts_symbols.py::TS_EXTENSIONS
- packages/core/src/whypart_core/reasoning/symbols.py::_may_hold_jsx
watchers: []
context: Function anchors resolved to nothing in files with JSX, a leading shebang
  line, or a .mjs/.cjs extension, because the masker read JSX text and closing tags
  as strings and regexes, and the extension table left the two module extensions out.
  How should the conservative TS/JS extractor cover them without a parser dependency?
choice: 'Add .mjs and .cjs to the extension table, mask a first-line #! as a comment,
  and skip each JSX element whole with a small tag-and-brace balancer in its own module,
  used wherever an expression may start. JSX is recognised in every TS/JS extension
  except plain .ts, where a leading < is a generic. When the balancer is unsure, the
  < is read as an operator exactly as before, so a file it cannot handle still yields
  no symbols rather than wrong ones.'
alternatives_rejected:
- Add a real JS/TS parser dependency, which the charter bars without justification
  and which would make a conservative best-effort extractor depend on a grammar that
  moves
- Return no symbols for any file containing a < that could start JSX, which keeps
  the old failure for every React component, the case that was reported
- Recognise JSX only in .jsx and .tsx, which misses components written in .js files
  and .mjs/.cjs modules, common in projects without a TypeScript build
- Treat an unbalanced element as a hard failure of the whole file, which would regress
  .tsx files that use generic arrows such as <T,>(x) => x and worked before
assumptions:
- A skipped element body is never itself a top-level symbol, so blanking it loses
  no spans the extractor reports
- Stray text that the balancer cannot parse is rare enough that falling back to the
  old operator reading is an acceptable failure mode
---

## Context

Function anchors resolved to nothing in files with JSX, a leading shebang line, or a .mjs/.cjs extension, because the masker read JSX text and closing tags as strings and regexes, and the extension table left the two module extensions out. How should the conservative TS/JS extractor cover them without a parser dependency?

## Choice

Add .mjs and .cjs to the extension table, mask a first-line #! as a comment, and skip each JSX element whole with a small tag-and-brace balancer in its own module, used wherever an expression may start. JSX is recognised in every TS/JS extension except plain .ts, where a leading < is a generic. When the balancer is unsure, the < is read as an operator exactly as before, so a file it cannot handle still yields no symbols rather than wrong ones.

## Alternatives rejected

- Add a real JS/TS parser dependency, which the charter bars without justification and which would make a conservative best-effort extractor depend on a grammar that moves
- Return no symbols for any file containing a < that could start JSX, which keeps the old failure for every React component, the case that was reported
- Recognise JSX only in .jsx and .tsx, which misses components written in .js files and .mjs/.cjs modules, common in projects without a TypeScript build
- Treat an unbalanced element as a hard failure of the whole file, which would regress .tsx files that use generic arrows such as <T,>(x) => x and worked before

## Assumptions

- A skipped element body is never itself a top-level symbol, so blanking it loses no spans the extractor reports
- Stray text that the balancer cannot parse is rare enough that falling back to the old operator reading is an acceptable failure mode
