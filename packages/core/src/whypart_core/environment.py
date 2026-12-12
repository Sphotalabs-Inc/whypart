"""Environment variables: the current name first, then the name an earlier release used.

Every variable is ``WHYPART_*`` now; before the rename it was ``RL_*``. A person's shell profile or
editor config may still set the old one, so it keeps working until the fallback is removed.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

CURRENT_PREFIX = "WHYPART_"
LEGACY_PREFIX = "RL_"


def env_value(name: str, environ: Mapping[str, str] | None = None) -> str | None:
    """The value of ``name`` (a ``WHYPART_*`` variable), else of its ``RL_*`` predecessor."""
    source = os.environ if environ is None else environ
    value = source.get(name)
    if value is None and name.startswith(CURRENT_PREFIX):
        value = source.get(LEGACY_PREFIX + name.removeprefix(CURRENT_PREFIX))
    return value
