"""Where a file uses a function or class it imported from another: the base of "built on"."""

from __future__ import annotations

import pytest
from whypart_core.reasoning.code_refs import imported_use_lines

pytestmark = pytest.mark.phase_5

ANCHOR = "src/shop/pricing.py"


def _lines(
    source: str,
    *,
    path: str = "src/shop/checkout.py",
    anchor: str = ANCHOR,
    files: dict[str, str] | None = None,
) -> set[int]:
    return imported_use_lines(source, path, name="total", anchored={anchor}, read=(files or {}).get)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("from shop.pricing import total\n\nprint(total(1))\n", {3}),
        ("from shop.pricing import total as add_up\nx = add_up(1)\n", {2}),
        ("from .pricing import total\nx = total(1)\n", {2}),
        ("from . import pricing\nx = pricing.total(1)\n", {2}),
        ("from shop import pricing as p\nx = p.total(1)\n", {2}),
        ("import shop.pricing\nx = shop.pricing.total(1)\n", {2}),
        ("import shop.pricing as p\ndef f():\n    return p.total\n", {3}),
        ("def f():\n    from shop.pricing import total\n    return total(1)\n", {3}),
    ],
)
def test_python_uses_of_an_imported_name_are_found(source: str, expected: set[int]) -> None:
    assert _lines(source) == expected


@pytest.mark.parametrize(
    "source",
    [
        'from shop.pricing import total\nx = "the total"\n',
        'from shop.pricing import total\ndef f():\n    """Return the total."""\n',
        "from shop.pricing import total\n# total(1)\n",
        "from shop.pricing import total\n__all__ = ['total']\n",
        "from shop.reports import total\nx = total(1)\n",
        "def total(a):\n    return a\nx = total(1)\n",
        "import shop.pricing\nx = order.total\n",
        "from shop.pricing import total\nx = total(\n",
    ],
)
def test_python_mentions_that_are_not_uses_stay_quiet(source: str) -> None:
    assert _lines(source) == set()


def test_python_a_standard_library_module_is_not_a_repo_file_of_the_same_name() -> None:
    source = "from logging import total\nx = total(1)\n"
    assert _lines(source, anchor="app/logging.py") == set()


def test_python_a_package_that_re_exports_the_name_counts() -> None:
    files = {"src/shop/__init__.py": "from shop.pricing import total\n"}
    source = "from shop import total\nx = total(1)\n"
    assert _lines(source, path="tools/report.py", files=files) == {2}
    assert _lines("import shop\nx = shop.total(1)\n", path="tools/r.py", files=files) == {2}


def test_python_a_package_that_exports_another_name_like_it_does_not() -> None:
    files = {"src/shop/__init__.py": "from shop.reports import total\n"}
    source = "from shop import total\nx = total(1)\n"
    assert _lines(source, path="tools/report.py", files=files) == set()


def _ts(
    source: str, *, path: str = "web/cart.tsx", files: dict[str, str] | None = None
) -> set[int]:
    return _lines(source, path=path, anchor="web/pricing.ts", files=files)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("import { total } from './pricing'\nconst x = total(1)\n", {2}),
        ('import {\n  other,\n  total as addUp,\n} from "./pricing.js"\naddUp(1)\n', {5}),
        ("import total from './pricing'\ntotal(1)\n", {2}),
        ("import * as p from './pricing'\nconst x = p.total(1)\n", {2}),
        ("const { total } = require('./pricing')\ntotal(1)\n", {2}),
        ("const p = require('./pricing')\np.total(1)\n", {2}),
        ("import { total } from './pricing'\nconst all = [...total]\n", {2}),
        ("import { total } from './pricing'\nconst s = `sum ${total(1)}`\n", {2}),
    ],
)
def test_js_uses_of_an_imported_name_are_found(source: str, expected: set[int]) -> None:
    assert _ts(source) == expected


@pytest.mark.parametrize(
    "source",
    [
        "import { total } from './pricing'\nconst s = 'total'\n",
        "import { total } from './pricing'\n// total(1)\n/* total */\n",
        "import { total } from './pricing'\nconst x = order.total\n",
        "import { total } from './reports'\ntotal(1)\n",
        "import { total } from '@/pricing'\ntotal(1)\n",
        "import { total } from 'pricing'\ntotal(1)\n",
        "function total() {}\ntotal()\n",
        "import { total } from './pricing'\nexport { total }\nconst s = '\n",
    ],
)
def test_js_mentions_that_are_not_uses_stay_quiet(source: str) -> None:
    assert _ts(source) == set()


def test_js_uses_inside_jsx_braces_count_and_jsx_text_does_not() -> None:
    source = (
        "import { total } from './pricing'\n"
        "export const Cart = () => (\n"
        "  <div title={total(1)}>\n"
        "    <p>total</p>\n"
        "    {/* total */}\n"
        "    {'total'}\n"
        "    {ok ? <b>{total(2)}</b> : null}\n"
        "  </div>\n"
        ")\n"
    )
    assert _ts(source) == {3, 7}


def test_js_a_component_used_as_a_tag_counts() -> None:
    source = (
        "import { total } from './pricing'\n"
        "export const Cart = () => (\n"
        "  <div>\n"
        "    <total value={1} />\n"
        "  </div>\n"
        ")\n"
    )
    assert _ts(source) == {4}


def test_js_an_index_that_re_exports_the_name_counts() -> None:
    source = "import { total } from './money'\ntotal(1)\n"
    for index in ("export { total } from '../pricing'\n", "export * from '../pricing'\n"):
        assert _ts(source, files={"web/money/index.ts": index}) == {2}
    other = {"web/money/index.ts": "export { total } from './reports'\n"}
    assert _ts(source, files=other) == set()


def test_a_language_without_a_reader_stays_quiet() -> None:
    assert _lines("use crate::pricing::total;\ntotal();\n", path="src/main.rs") == set()
