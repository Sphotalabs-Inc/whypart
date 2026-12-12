---
id: dec_7vv5dg
ai_tool: claude-code
model: claude-opus-5-5
oversight: pending
status: active
proposed_by: human
recorded_at: '2026-12-07T11:02:31.425091Z'
justifies:
- packages/core/src/reasonledger_core/reasoning/rust_lex.py::mask_rust
- packages/core/src/reasonledger_core/reasoning/rust_symbols.py::extract_rust_symbols
- packages/core/src/reasonledger_core/reasoning/rust_symbols.py::_impl_owner
- packages/core/src/reasonledger_core/reasoning/rust_symbols.py::_without_ambiguous
- packages/core/src/reasonledger_core/reasoning/rust_symbols.py::declared_rust_names
watchers: []
context: Rust files had no symbol support, so a path.rs::name locus was never returned
  by `why` on a line or file query and a renamed Rust symbol was never flagged. How
  should Rust symbols be extracted, and how are impl methods, inline modules and duplicate
  names handled, without adding a parser dependency?
choice: 'A stdlib extractor: mask comments, strings and char literals (nested block
  comments, multi-line and raw strings, char literals told apart from lifetimes),
  pair every bracket in one pass, then walk items. Spans for module-level fn/struct/enum/union/trait,
  inline mod blocks (items prefixed mod.name), trait default methods (Trait.method),
  and impl methods named Type.method or Type.Trait.method using the last path segment
  with generics dropped. An impl whose self type is not a plain path, is a trait object,
  or is one of its own generic parameters gets no spans. A name defined twice is dropped
  unless every definition sits behind #[cfg(...)], in which case each variant keeps
  its span. Anything unsure yields no span.'
alternatives_rejected:
- 'tree-sitter or a syn-based Rust extension: a parser dependency and a Rust toolchain
  for a Python tool'
- 'Type.method for trait impls too, dropping collisions: adding impl Debug later would
  silently break an existing Foo.fmt anchor'
- 'rust-analyzer style <Foo as Display>::fmt names: brackets, spaces and :: inside
  a locus already split on ::'
- 'Dropping every duplicate name including cfg variants: leaves every platform-specific
  function on line ranges only'
- 'Copying the TS extractor''s per-item bracket rescans: work grows per item on large
  files'
assumptions:
- A wrong symbol is worse than none, so unsure items get no span and their loci stay
  fingerprinted line ranges
- Functions nested in function bodies, closures, const/static/type items and macro_rules!
  get no span but count as declared names
- 'Checked on 1,904 files of locally cached public crates: every span started on a
  line declaring that name, about 90% of fn items with a body at module, impl, trait
  or mod level got a span, and no file took over 0.5 s'
---

## Context

Rust files had no symbol support, so a path.rs::name locus was never returned by `why` on a line or file query and a renamed Rust symbol was never flagged. How should Rust symbols be extracted, and how are impl methods, inline modules and duplicate names handled, without adding a parser dependency?

## Choice

A stdlib extractor: mask comments, strings and char literals (nested block comments, multi-line and raw strings, char literals told apart from lifetimes), pair every bracket in one pass, then walk items. Spans for module-level fn/struct/enum/union/trait, inline mod blocks (items prefixed mod.name), trait default methods (Trait.method), and impl methods named Type.method or Type.Trait.method using the last path segment with generics dropped. An impl whose self type is not a plain path, is a trait object, or is one of its own generic parameters gets no spans. A name defined twice is dropped unless every definition sits behind #[cfg(...)], in which case each variant keeps its span. Anything unsure yields no span.

## Alternatives rejected

- tree-sitter or a syn-based Rust extension: a parser dependency and a Rust toolchain for a Python tool
- Type.method for trait impls too, dropping collisions: adding impl Debug later would silently break an existing Foo.fmt anchor
- rust-analyzer style <Foo as Display>::fmt names: brackets, spaces and :: inside a locus already split on ::
- Dropping every duplicate name including cfg variants: leaves every platform-specific function on line ranges only
- Copying the TS extractor's per-item bracket rescans: work grows per item on large files

## Assumptions

- A wrong symbol is worse than none, so unsure items get no span and their loci stay fingerprinted line ranges
- Functions nested in function bodies, closures, const/static/type items and macro_rules! get no span but count as declared names
- Checked on 1,904 files of locally cached public crates: every span started on a line declaring that name, about 90% of fn items with a body at module, impl, trait or mod level got a span, and no file took over 0.5 s
