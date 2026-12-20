"""Symbol extraction for JSX, a leading shebang line, and .mjs/.cjs files."""

from __future__ import annotations

from pathlib import Path

import pytest
from whypart_core.reasoning.anchors import locus_problem
from whypart_core.reasoning.symbols import declared_names, extract_symbols, supports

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
