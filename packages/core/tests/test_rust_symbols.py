"""S74 — conservative Rust symbol spans, and dispatch by file type."""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from reasonledger_core.reasoning.rust_symbols import declared_rust_names, extract_rust_symbols
from reasonledger_core.reasoning.symbols import extract_symbols, symbol_at_line

FIXTURE = """//! Crate docs with a } brace
use std::fmt;

/// Parses a thing.
#[inline]
pub(crate) async fn parse<'a>(x: &'a str) -> Result<Vec<u8>, ()> where 'a: 'static {
    let s = "}";
    Ok(vec![])
}

pub struct Point { x: i32, y: i32 }
struct Meters(f64);
struct Unit;
pub(in crate::geo) enum Shape { Circle, Square }

impl Point {
    pub fn new(x: i32, y: i32) -> Self { Self { x, y } }
    const ORIGIN: i32 = 0;
}

impl fmt::Display for Point {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result { write!(f, "({})", self.x) }
}

impl<T: Clone> From<T> for Meters
where
    T: Into<f64>,
{
    fn from(value: T) -> Self { Meters(value.into()) }
}

pub unsafe trait Area {
    fn area(&self) -> f64;
    fn double(&self) -> f64 {
        self.area() * 2.0
    }
}

pub const unsafe extern "C" fn callback() {}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn round_trip() {
        fn nested() {}
    }
}
"""


def _spans(source: str) -> dict[str, tuple[int, int]]:
    return {s.name: (s.start, s.end) for s in extract_rust_symbols(source)}


@pytest.mark.phase_4
def test_rust_symbol_extraction() -> None:
    assert _spans(FIXTURE) == {
        "parse": (6, 9),
        "Point": (11, 11),
        "Meters": (12, 12),
        "Unit": (13, 13),
        "Shape": (14, 14),
        "Point.new": (17, 17),
        "Point.Display.fmt": (22, 22),
        "Meters.From.from": (29, 29),
        "Area": (32, 37),
        "Area.double": (34, 36),
        "callback": (39, 39),
        "tests": (42, 48),
        "tests.round_trip": (45, 47),
    }


@pytest.mark.phase_4
@pytest.mark.parametrize(
    "noise",
    [
        "/* outer /* inner } */ still a comment { */",
        'const S: &str = "a\n}\nb";',
        'const R: &str = r##"a "# } "##;',
        "const C: char = '}'; const Q: char = '\\''; const U: char = '\\u{7D}';",
        "fn lifetimes<'a>(x: &'a str) -> &'static str { 'outer: loop { break 'outer; } }",
        "fn r#fn() {} const B: &[u8] = br\"}\"; const BC: u8 = b'{';",
    ],
)
def test_rust_masking(noise: str) -> None:
    source = f"fn before() {{}}\n{noise}\nfn after() {{\n}}\n"
    spans = _spans(source)
    assert spans["before"] == (1, 1)
    assert spans["after"] == (source.count("\n") - 1, source.count("\n"))


@pytest.mark.phase_4
@pytest.mark.parametrize(
    "source",
    [
        "fn a() {}\n/* never closed\n",
        'fn a() {}\nconst R: &str = r#"never closed";\n',
        "fn a() {\n",
        "fn a() { let c = '\\u{1F600; }\n",
    ],
)
def test_rust_unsure_returns_none(source: str) -> None:
    assert extract_rust_symbols(source) == []


@pytest.mark.phase_4
def test_rust_const_generic_brace_makes_only_that_item_unsure() -> None:
    source = "impl Foo<{ N }> {\n    fn get(&self) {}\n}\nfn after() {}\n"
    assert _spans(source) == {"after": (4, 4)}


@pytest.mark.phase_4
def test_rust_duplicate_names_dropped() -> None:
    source = (
        "impl From<u8> for W { fn from(v: u8) -> Self { W } }\n"
        "impl From<String> for W { fn from(v: String) -> Self { W } }\n"
        "fn kept() {}\n"
    )
    assert _spans(source) == {"kept": (3, 3)}


@pytest.mark.phase_4
def test_rust_cfg_variants() -> None:
    functions = "#[cfg(unix)]\n#[inline]\nfn open() {}\n#[cfg(windows)]\nfn open() {}\n"
    assert [(s.name, s.start) for s in extract_rust_symbols(functions)] == [
        ("open", 3),
        ("open", 5),
    ]
    impls = "#[cfg(unix)]\nimpl Foo { fn open() {} }\n#[cfg(windows)]\nimpl Foo { fn open() {} }\n"
    assert [s.name for s in extract_rust_symbols(impls)] == ["Foo.open", "Foo.open"]
    mixed = "#[cfg(test)]\nfn helper() {}\nfn helper() {}\n"
    assert extract_rust_symbols(mixed) == []
    cfg_attr = "#[cfg_attr(unix, inline)]\nfn f() {}\n#[cfg_attr(windows, inline)]\nfn f() {}\n"
    assert extract_rust_symbols(cfg_attr) == []


@pytest.mark.phase_4
def test_rust_trait_and_type_paths_use_last_segment() -> None:
    assert _spans("impl fmt::Display for Foo { fn fmt(&self) {} }\n") == _spans(
        "impl std::fmt::Display for crate::Foo<'_> { fn fmt(&self) {} }\n"
    )
    assert "Foo.Display.fmt" in _spans("impl fmt::Display for Foo { fn fmt(&self) {} }\n")


@pytest.mark.phase_4
@pytest.mark.parametrize(
    "header",
    [
        "impl Trait for &Foo",
        "impl Trait for [u8]",
        "impl Trait for (A, B)",
        "impl Trait for Box<dyn Other>",
        "impl<T: Bound> Trait for T",
        "impl !Send for Foo",
    ],
)
def test_rust_impl_without_plain_self_type_gets_no_methods(header: str) -> None:
    assert extract_rust_symbols(f"{header} {{\n    fn method(&self) {{}}\n}}\n") == []


@pytest.mark.phase_4
def test_rust_declared_names() -> None:
    source = (
        "fn outer() { fn nested() {} }\nconst LIMIT: u8 = 1;\nmacro_rules! shout { () => {} }\n"
        '// fn commented() {}\nconst S: &str = "fn quoted() {}";\n'
    )
    declared = declared_rust_names(source)
    assert declared is not None
    assert {"outer", "nested", "LIMIT", "shout"} <= declared
    assert not {"commented", "quoted"} & declared
    assert declared_rust_names("/* never closed") is None


@pytest.mark.phase_4
@settings(max_examples=300, deadline=None)
@given(
    st.lists(
        st.sampled_from(
            [
                "fn a() {",
                "}",
                "{",
                "impl X {",
                "mod m {",
                "trait T {",
                "#[cfg(x)]",
                '"',
                "'",
                "'a",
                "/*",
                "*/",
                "//",
                'r#"',
                '"#',
                "struct S;",
                "<",
                ">",
                "(",
                ")",
                "\n",
                " ",
            ]
        )
    ).map("".join)
    | st.text(max_size=200)
)
def test_rust_extractor_never_raises(source: str) -> None:
    spans = extract_rust_symbols(source)
    line_count = source.count("\n") + 1
    for span in spans:
        assert 1 <= span.start <= span.end <= line_count
    containers = {s.name: s for s in spans}
    for span in spans:
        parent = containers.get(span.name.rpartition(".")[0])
        if parent is not None and parent.name.split(".")[-1] in {"m", "T"}:
            assert parent.start <= span.start <= span.end <= parent.end


@pytest.mark.phase_4
def test_unknown_file_types_are_not_read_as_python() -> None:
    assert extract_symbols("def f():\n    pass\n", "notes.txt") == []
    assert symbol_at_line("def f():\n    ...\n", 2, "stubs.pyi") == "f"
    assert (
        symbol_at_line("#!/usr/bin/env python3\ndef main():\n    pass\n", 3, "bin/tool") == "main"
    )
    assert symbol_at_line("def main():\n    pass\n", 2, "bin/tool") is None
    assert symbol_at_line("fn main() {\n}\n", 2, "src/main.rs") == "main"
