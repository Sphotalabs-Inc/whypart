"""Symbol extraction for JSX, a leading shebang line, and .mjs/.cjs files."""

from __future__ import annotations

from pathlib import Path

import pytest
from whypart_core.reasoning.anchors import locus_problem
from whypart_core.reasoning.symbols import (
    Language,
    declared_names,
    extract_symbols,
    language_for,
    supports,
)

JSX_COMPONENT = """import React from 'react';

export function Card({ items }) {
  const label = items.length < 2 ? 'few' : 'many';
  return (
    <div className="card" title='it'>
      <p>It's {label} // not a comment</p>
      {items.map((item) => <li key={item.id}>{`${item.name}`}</li>)}
      <>{/* a } brace in a comment */}</>
    </div>
  );
}

const Footer = () => <footer>© Don't "quote" me</footer>;

export default class Panel extends React.Component {
  render() {
    return <section>text</section>;
  }
}
"""


def _spans(source: str, path: str) -> dict[str, tuple[int, int]]:
    return {s.name: (s.start, s.end) for s in extract_symbols(source, path)}


@pytest.mark.phase_4
@pytest.mark.parametrize("path", ["card.jsx", "card.tsx", "card.js"])
def test_jsx_does_not_hide_symbols(path: str) -> None:
    spans = _spans(JSX_COMPONENT, path)
    assert spans["Card"] == (3, 12)
    assert spans["Footer"] == (14, 14)
    assert spans["Panel"] == (16, 20)
    assert spans["Panel.render"] == (17, 19)


@pytest.mark.phase_4
def test_jsx_names_are_declared() -> None:
    assert {"Card", "Footer", "Panel"} <= (declared_names(JSX_COMPONENT, "card.jsx") or set())


@pytest.mark.phase_4
def test_ts_generic_arrow_is_not_read_as_jsx() -> None:
    source = "const id = <T>(x: T) => {\n  return x;\n};\n\nfunction after() {\n  return 1;\n}\n"
    assert _spans(source, "id.ts") == {"after": (5, 7)}


@pytest.mark.phase_4
def test_tsx_generic_arrow_falls_back_to_an_operator() -> None:
    source = "const id = <T,>(x: T) => x;\n\nfunction after() {\n  return 1;\n}\n"
    assert _spans(source, "id.tsx") == {"after": (3, 5)}


@pytest.mark.phase_4
@pytest.mark.parametrize(
    "source",
    [
        "function A() {\n  return <div>it's never closed;\n}\n",
        "function A() {\n  return <a></b>;\n}\n",
    ],
)
def test_malformed_jsx_yields_no_symbols_not_wrong_ones(source: str) -> None:
    assert extract_symbols(source, "bad.jsx") == []


@pytest.mark.phase_4
def test_comparison_is_not_read_as_jsx() -> None:
    source = "function f(a, b) {\n  return a <b && b> 1;\n}\n\nfunction g() {\n  return 1;\n}\n"
    assert set(_spans(source, "cmp.js")) == {"f", "g"}


@pytest.mark.phase_4
def test_shebang_line_is_a_comment() -> None:
    source = "#!/usr/bin/env node\n'use strict';\nfunction run() {\n  return 1;\n}\n"
    assert _spans(source, "cli.js") == {"run": (3, 5)}
    assert declared_names(source, "cli.js") == {"run"}


@pytest.mark.phase_4
@pytest.mark.parametrize("path", ["lib.mjs", "lib.cjs"])
def test_module_extensions_are_supported(path: str) -> None:
    assert supports(path)
    assert _spans("export function go() {\n  return 1;\n}\n", path) == {"go": (1, 3)}


@pytest.mark.phase_4
def test_typo_in_a_jsx_file_is_now_reported(tmp_path: Path) -> None:
    (tmp_path / "card.jsx").write_text(JSX_COMPONENT, encoding="utf-8")
    assert locus_problem(tmp_path, "card.jsx::Card") is None
    assert locus_problem(tmp_path, "card.jsx::Crad") == "missing_symbol"


@pytest.mark.phase_4
def test_regex_with_quotes_braces_and_slashes_inside_jsx() -> None:
    source = r"""function Field({ v }) {
  return (
    <form>
      <input pattern={/^https?:\/\/[^'"{}]+$/} title={v.replace(/'/g, "")} />
      <p>it's {v}</p>
    </form>
  );
}

function after() {
  return 1;
}
"""
    assert _spans(source, "field.jsx") == {"Field": (1, 8), "after": (10, 12)}


@pytest.mark.phase_4
def test_division_after_a_regex_in_jsx_is_not_a_second_regex() -> None:
    source = "function A() {\n  return <b n={/x/.source.length / 2} />;\n}\n"
    assert _spans(source, "a.jsx") == {"A": (1, 3)}


@pytest.mark.phase_4
def test_literal_dollar_in_template_text() -> None:
    source = """const fmt = (n) => `$${n.toFixed(2)}`;
const note = `cost: $5, then $${n} and a trailing $`;

function after() {
  return 1;
}
"""
    assert _spans(source, "money.js") == {"fmt": (1, 1), "after": (4, 6)}


@pytest.mark.phase_4
def test_return_after_a_line_with_no_semicolon_starts_an_expression() -> None:
    source = """function Provider({ children }) {
  const Context = context || Fallback

  return <Context.Provider value={v}>{children}</Context.Provider>
}

function Matches(a) {
  const x = a
  return /'/.test(x)
}
"""
    assert _spans(source, "provider.tsx") == {"Provider": (1, 5), "Matches": (7, 10)}


@pytest.mark.phase_4
def test_comments_between_jsx_attributes() -> None:
    source = """function A() {
  return (
    <Box
      title={x}   // "6 of 6": it's kept off the tile
      size={1} /* starts hidden; it's animated */
      href="http://example.com"
    >
      <p>don't</p>
    </Box>
  );
}
"""
    assert _spans(source, "a.jsx") == {"A": (1, 11)}


@pytest.mark.phase_4
def test_double_slash_in_jsx_text_is_not_a_comment() -> None:
    source = "function A() {\n  return <a>see http://example.com it's</a>;\n}\n"
    assert _spans(source, "a.jsx") == {"A": (1, 3)}


@pytest.mark.phase_4
def test_node_shebang_routes_an_extensionless_script_to_the_js_extractor() -> None:
    source = "#!/usr/bin/env node\nfunction run(a, b) {\n  return a < b;\n}\n"
    assert language_for("bin/cli", source) is Language.TYPESCRIPT
    assert _spans(source, "bin/cli") == {"run": (2, 4)}
    assert declared_names(source, "bin/cli") == {"run"}


@pytest.mark.phase_4
def test_other_shebangs_keep_their_routing() -> None:
    assert language_for("bin/tool", "#!/usr/bin/env python3\n") is Language.PYTHON
    assert language_for("bin/tool", "#!/bin/sh\necho hi\n") is None
    assert language_for("bin/tool", "function run() {}\n") is None
