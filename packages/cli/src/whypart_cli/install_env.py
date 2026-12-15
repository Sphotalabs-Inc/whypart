"""Whether this whypart shares its environment with other software, such as the app itself.

Installing into an app's environment can replace the app's libraries with the versions whypart
needs. That cannot be undone from here (only the app's lock file knows what it had), so this
only detects it. It judges by what else is installed, not by where the environment is: a
virtual environment may sit inside the repo, beside it or in a cache directory.
"""

from __future__ import annotations

import json
import re
from importlib import metadata
from pathlib import Path

from whypart_core.links import INSTALL_DOCS_URL

DISTRIBUTION = "whypart"
REPAIR_DOCS_URL = f"{INSTALL_DOCS_URL}#repair-an-app-environment"
# Present in many environments without being anyone's application.
_TOOLING = frozenset({"pip", "setuptools", "wheel", "uv"})
_NAMED_IN_WARNING = 3
_REQUIREMENT_NAME = re.compile(r"[A-Za-z0-9._-]+")


def _normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _own_site() -> Path | None:
    """The directory this whypart is installed in, or None when it is not installed."""
    try:
        return Path(str(metadata.distribution(DISTRIBUTION).locate_file("")))
    except metadata.PackageNotFoundError:
        return None


def _installed(site: Path) -> dict[str, metadata.Distribution]:
    found: dict[str, metadata.Distribution] = {}
    for dist in metadata.distributions(path=[str(site)]):
        name = dist.metadata["Name"]
        if name:  # a half-removed install leaves metadata with no name
            found.setdefault(_normalize(name), dist)
    return found


def _is_editable(dist: metadata.Distribution) -> bool:
    text = dist.read_text("direct_url.json")
    if text is None:
        return False
    return bool(json.loads(text).get("dir_info", {}).get("editable"))


def unrelated_packages(site: Path) -> list[str]:
    """Packages beside whypart in ``site`` that nothing in whypart's requirements names.

    Empty for an editable install (a contributor's checkout, with its development tools) and
    when whypart is not installed there. Extras and environment markers are all followed, which
    errs towards saying nothing.
    """
    installed = _installed(site)
    own = installed.get(DISTRIBUTION)
    if own is None or _is_editable(own):
        return []
    needed: set[str] = set()
    queue = [DISTRIBUTION]
    while queue:
        name = queue.pop()
        if name in needed or name not in installed:
            continue
        needed.add(name)
        for requirement in installed[name].requires or []:
            match = _REQUIREMENT_NAME.match(requirement)
            if match:
                queue.append(_normalize(match.group()))
    return sorted(set(installed) - needed - _TOOLING)


def shared_environment_warning(site: Path | None = None) -> str | None:
    """What to tell the person when whypart's environment holds other software, else None."""
    site = site or _own_site()
    others = unrelated_packages(site) if site is not None else []
    if not others:
        return None
    named = ", ".join(others[:_NAMED_IN_WARNING])
    remaining = len(others) - _NAMED_IN_WARNING
    if remaining > 0:
        named = f"{named} and {remaining} more"
    return (
        f"Warning: whypart is installed beside packages it does not need ({named}) in {site}. "
        "If that is your app's environment, installing whypart may have changed your app's "
        f"libraries, PyJWT among them. whypart cannot undo this: see {REPAIR_DOCS_URL}"
    )
