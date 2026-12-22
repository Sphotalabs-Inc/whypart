---
id: dec_olid5f
ai_tool: claude-code
model: claude-sonnet-5-5
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-20T17:10:35.495496Z'
justifies:
- packages/core/src/whypart_core/reasoning/symbols.py::language_for
- packages/core/src/whypart_core/reasoning/symbols.py::_may_hold_jsx
- packages/core/tests/test_js_extractor_coverage.py::test_node_shebang_routes_an_extensionless_script_to_the_js_extractor
watchers: []
context: An extensionless script with a node shebang, such as a bin/ entry point,
  had no extractor, so its function anchors never resolved, while a python shebang
  already did. How should a shebang-only file be routed, and should JSX be recognised
  in it?
choice: Extend the existing shebang rule into a small ordered table of interpreter
  words, python then node, matched against the first line of an extensionless file;
  a node match routes to the JS/TS extractor. A file with no extension is never scanned
  for JSX, since a script run directly by node cannot contain it. The python rule's
  behaviour is unchanged, so this builds on the earlier extension-and-shebang routing
  decision rather than replacing it.
alternatives_rejected:
- Parse the shebang into an interpreter name (follow env, skip flags and VAR=value)
  and match it exactly, which is more precise but adds a parser for a first line,
  and would have to change the existing python rule to stay consistent
- Treat an extensionless node script like a .js file including JSX, which opens the
  JSX path for files that cannot hold it and risks reading a comparison as an element
- Leave node scripts unsupported and rely on a file extension, which keeps bin/ entry
  points, the usual place for a shebang, without symbol anchors
assumptions:
- 'A substring match on the interpreter word is good enough: a first line naming both
  python and node in one path is rare, and python is checked first'
- Extensionless files that begin with a shebang naming node are JavaScript, not TypeScript
  with JSX
---

## Context

An extensionless script with a node shebang, such as a bin/ entry point, had no extractor, so its function anchors never resolved, while a python shebang already did. How should a shebang-only file be routed, and should JSX be recognised in it?

## Choice

Extend the existing shebang rule into a small ordered table of interpreter words, python then node, matched against the first line of an extensionless file; a node match routes to the JS/TS extractor. A file with no extension is never scanned for JSX, since a script run directly by node cannot contain it. The python rule's behaviour is unchanged, so this builds on the earlier extension-and-shebang routing decision rather than replacing it.

## Alternatives rejected

- Parse the shebang into an interpreter name (follow env, skip flags and VAR=value) and match it exactly, which is more precise but adds a parser for a first line, and would have to change the existing python rule to stay consistent
- Treat an extensionless node script like a .js file including JSX, which opens the JSX path for files that cannot hold it and risks reading a comparison as an element
- Leave node scripts unsupported and rely on a file extension, which keeps bin/ entry points, the usual place for a shebang, without symbol anchors

## Assumptions

- A substring match on the interpreter word is good enough: a first line naming both python and node in one path is rare, and python is checked first
- Extensionless files that begin with a shebang naming node are JavaScript, not TypeScript with JSX
