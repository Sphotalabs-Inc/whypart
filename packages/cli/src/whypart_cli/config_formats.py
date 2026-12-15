"""The two MCP config formats agents read: JSON, and TOML for Codex."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

TOML_SUFFIX = ".toml"


def server_config_text(path: Path, root_key: str, name: str, entry: dict[str, object]) -> str:
    """A config file holding one server, in the format ``path``'s suffix names."""
    if path.suffix != TOML_SUFFIX:
        return json.dumps({root_key: {name: entry}}, indent=2) + "\n"
    # Entry values are strings and lists of strings, which JSON and TOML write the same way
    # as long as non-ASCII text is left unescaped.
    lines = [f"[{root_key}.{name}]"]
    lines.extend(f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in entry.items())
    return "\n".join(lines) + "\n"


def has_server(path: Path, root_key: str, name: str) -> bool:
    """Whether the config at ``path`` already names this server; False when it cannot be read."""
    parse = tomllib.loads if path.suffix == TOML_SUFFIX else json.loads
    try:
        servers = parse(path.read_text(encoding="utf-8")).get(root_key, {})
    except (OSError, ValueError, AttributeError):
        return False
    return isinstance(servers, dict) and name in servers
