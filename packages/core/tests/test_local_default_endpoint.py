"""A `local` model with no base_url is Ollama on this machine, so nothing needs consent."""

from __future__ import annotations

from pathlib import Path

import pytest
from whypart_core.consent import DataClass, destination, missing_classes
from whypart_core.importer.config import (
    ExtractorConfig,
    ExtractorProvider,
    load_extractor_config,
    parse_extractor_config,
    write_extractor_config,
)
from whypart_core.importer.llm import LlmError, StructuredTask, build_structured_client

LOCAL_DEFAULT = "http://127.0.0.1:11434"
TASK = StructuredTask("s", {}, "n", "s", "d")

pytestmark = pytest.mark.phase_5


@pytest.mark.parametrize("base_url", [None, ""])
def test_local_without_base_url_uses_ollama_on_this_machine(
    tmp_path: Path, base_url: str | None
) -> None:
    config = parse_extractor_config({"provider": "local", "model": "m", "base_url": base_url})

    assert config.base_url == LOCAL_DEFAULT
    assert destination(config) is None
    assert missing_classes(tmp_path, config, [DataClass.DECISION_TEXT]) == []


def test_committed_config_without_base_url_loads_with_the_default(tmp_path: Path) -> None:
    (tmp_path / ".whypart").mkdir()
    (tmp_path / ".whypart" / "config.yml").write_text(
        "extractor:\n  provider: local\n  model: m\n", encoding="utf-8"
    )

    assert load_extractor_config(tmp_path).base_url == LOCAL_DEFAULT


def test_the_default_is_written_so_the_file_names_the_destination(tmp_path: Path) -> None:
    config = ExtractorConfig(provider=ExtractorProvider.LOCAL, model="m")

    path = write_extractor_config(tmp_path, config)

    assert LOCAL_DEFAULT in path.read_text(encoding="utf-8")


def test_an_explicit_local_base_url_is_kept() -> None:
    config = ExtractorConfig(provider=ExtractorProvider.LOCAL, base_url="https://box.test")

    assert destination(config) == "https://box.test"


def test_openai_compatible_without_base_url_reports_that_and_not_consent(tmp_path: Path) -> None:
    config = ExtractorConfig(provider=ExtractorProvider.OPENAI_COMPATIBLE, model="m")

    assert missing_classes(tmp_path, config, [DataClass.DECISION_TEXT]) == []
    with pytest.raises(LlmError, match="requires base_url"):
        build_structured_client(config, TASK)
