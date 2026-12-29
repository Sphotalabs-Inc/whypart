# whypart — Releasing

**Audience:** maintainers publishing the packages. If you are installing whypart, you want [`install.md`](install.md) instead — publishing is not a step users perform.

**Status:** `0.3.0a16`, an alpha, is released: `whypart-core`, `whypart-mcp` and `whypart` are on PyPI (tag `v0.3.0a16`, published by the **Release** workflow, `.github/workflows/release.yml`). Users install it with `uvx whypart` or `uv tool install whypart`, as [`install.md`](install.md) describes; the checkout install there is the contributor route. Publishing is done only by that workflow, using PyPI Trusted Publishing: no API token exists, and none belongs in this repository or in a maintainer's shell. This page is the procedure.

---

## What gets published

Three packages, versioned in lockstep (currently all `0.3.0a16`):

| Dist name | Source | Depends on |
|---|---|---|
| `whypart-core` | `packages/core` | — |
| `whypart` | `packages/cli` | `whypart-core==X`, `whypart-mcp==X` |
| `whypart-mcp` | `packages/mcp` | `whypart-core==X` |

**Publish in this order: `whypart-core`, then `whypart-mcp`, then `whypart`.** Each pins the ones before it to the same version, and an index cannot resolve a pin until its target is there. If `whypart` lands before `whypart-mcp`, it is uninstallable until the MCP server arrives.

## Before you publish

Run the full gate from the repo root, on a clean tree:

```bash
./scripts/release_gate.sh
```

It runs ruff, mypy, phases 1–5 and `check_dists.sh`, and stops at the first failure.
The gate also refuses a tracked change anywhere and an untracked file under `packages/`, because a build reads the directory, not the git index. `check_dists.sh` is the one that matters here. It builds all six artifacts, asserts the CLI wheel carries its `ui_assets/`, asserts no sdist ships a symlinked LICENSE, then installs the wheels into a fresh venv with the checkout off `PYTHONPATH` and drives the CLI end to end: `--version`, `init`, `status`, an MCP `record_decision` round trip followed by `why`, and the UI. If it passes, the artifacts are self-sufficient. In the release workflow the gate sets `DIST_DIR=dist`, so `check_dists.sh` builds into `dist/` and tests those files, and those are the files that get uploaded; locally it uses a temporary directory and discards it.

## Build

```bash
rm -rf dist
uv build --package whypart-core --out-dir dist
uv build --package whypart      --out-dir dist
uv build --package whypart-mcp  --out-dir dist
ls dist
```

Expect six files — a `.tar.gz` and a `.whl` for each package.

> **Use plain `uv build`, not `uv build --wheel`.** `--wheel` builds directly from the source tree; a bare `uv build` builds the sdist first and then the wheel *from that sdist*, which is the only path that exercises what an sdist can actually carry. All three packages once had a `LICENSE` symlink pointing outside their directory: `--wheel` was green, `uv build` failed, and the sdists shipped a dangling link. `check_dists.sh` now covers this.

## Publish

`release.yml` runs the `gate` job (the release gate, which builds and tests the files it uploads), then `publish-core`, `publish-mcp` and `publish-app` (the CLI) in that order, then `verify`, using PyPI Trusted Publishing: no token in the repo, and no manual `uv publish`. A tag push goes to PyPI; a manual run always goes to TestPyPI and has no way to reach PyPI.

1. One-time (done for all three projects), on pypi.org and test.pypi.org: add a trusted publisher for this repository and workflow `release.yml`. PyPI allows one pending publisher per repository, workflow and environment, so each project has its own environment: `whypart-core` → `pypi-core`, `whypart` → `pypi`, `whypart-mcp` → `pypi-mcp` (TestPyPI: `testpypi-core`, `testpypi`, `testpypi-mcp`). Create the same six environments under the repository's Settings → Environments, and make the maintainer a required reviewer on the three `pypi*` ones, so a tag push waits for an approval on each of the three publish jobs.
2. Rehearse: Actions → Release → Run workflow (it always uploads to TestPyPI). Then verify from that index in a scratch repo, with an **absolute** `--root` because `uvx` runs from wherever you are:

   ```bash
   uvx --index-url https://test.pypi.org/simple/ \
       --extra-index-url https://pypi.org/simple/ \
       whypart status --root /absolute/path/to/an-app
   ```

   The `--extra-index-url` is required: TestPyPI does not mirror real dependencies like `pydantic`.
3. Release: push the tag (for example `git tag v0.3.0a17 && git push origin v0.3.0a17`). **The tag is the maintainer's step.** The workflow refuses a tag that is not exactly `v` plus the version the packages declare, or that points at a commit `main` does not contain. Approve each `pypi*` deployment as it comes up.
4. Check the `verify` job. It runs `scripts/verify_published.py` on Linux, macOS and Windows against the index that was just published to, with nothing from the checkout installed: `uvx whypart==<version> --version`, then `init` and `status` in a new repository, then the MCP command `init` wrote. It runs after the upload, so a red job cannot take the version back: it means do not hand this version to anyone, and ship the next pre-release.

A version number on an index can never be reused, even after deletion, so a fix after publishing ships as the next pre-release (`0.3.0a17`).

## After each publish

Update the version string in the places that quote it, once the `verify` job and a manual `uvx whypart --version` agree: the Status line above, [`README.md`](../README.md) (the alpha sentence) and [`install.md`](install.md) (the top, and the pre-release paragraph). The GitHub release for the tag is created then too, marked as a pre-release, with that version's `CHANGELOG.md` entry as its notes. Do not change them in advance: a doc that names a version that does not resolve yet sends users to a failure with no way to tell whether the problem is them or the tool.

Until a stable release exists, every published version is a pre-release. `uvx whypart`, `uv tool install whypart` and `pip install whypart` still install it without a flag, because no stable version exists to prefer. The first stable release changes nothing for new installs; once one exists, anyone who wants a newer pre-release than it needs `--prerelease allow` (uv) or `--pre` (pip), and the pre-release wording in `install.md` and `README.md` should be revisited.

## Release checklist

Copy into the release PR. The one-time setup is done: the three names are claimed on PyPI and TestPyPI, the six trusted publishers and six GitHub environments exist (`pypi-core`, `pypi`, `pypi-mcp`, `testpypi-core`, `testpypi`, `testpypi-mcp`), and there is no API token to generate. A fix after publishing ships as the next pre-release (`0.3.0a17` after `0.3.0a16`); `0.3.0` follows the friend test.

**Prepare:**

- [ ] The three `pyproject.toml` versions and the sibling pins in `packages/cli` and `packages/mcp` all move together, and `CHANGELOG.md` has an entry for the version
- [ ] `./scripts/release_gate.sh` (ruff, mypy, phases 1–5, `check_dists.sh`) is green on a clean tree, with no untracked file under `packages/` — `uv build` packages what is on disk, not what is committed. The gate checks both.
- [ ] If the TS/JS symbol extractor changed: `uv run python scripts/js_extractor_report.py --baseline <list from the last release>` reports no newly failing files. Then save this run's list with `--out`, outside the repo (it holds paths from your machine). Not part of the gate, because the gate also runs in CI where there is no corpus.
- [ ] The release PR is merged to `main`; the tag will point at a commit `main` contains

**Upload, by the Release workflow only (`publish-core` → `publish-mcp` → `publish-app`):**

- [ ] Run the workflow manually (TestPyPI) and confirm `gate`, the three publish jobs and `verify` are green
- [ ] Push the tag; approve each `pypi*` deployment as it comes up
- [ ] `verify` is green on all three operating systems, and `uvx whypart --version` prints the new version from a scratch directory

**Then:**

- [ ] The version strings listed under *After each publish*, and the GitHub release

## Versioning

- Conventional Commits drive the change log; the three `pyproject.toml` versions move together.
- The release workflow runs `scripts/check_release_tag.py` on a tag push and stops unless the tag is exactly `v` plus the version all three packages declare. The upload takes its number from `pyproject.toml`, not from the tag, so this is what stops `v0.3.0a10` publishing `0.3.0a5`. It then stops unless the tagged commit is already on `main`. A TestPyPI rehearsal has no tag and skips both checks, and can only reach TestPyPI.
- The workflow's actions are pinned to commits (the comment beside each names the tag), and the three `pyproject.toml` files require `hatchling>=1.27,<2`. 1.27 is the first release whose wheels carry `License-Expression` and the `LICENSE` and `NOTICE` files (1.26.2 builds without error but its wheels carry neither, which `check_dists.sh` would catch). Bump a SHA and its comment together.
- The packages pin each other exactly (`whypart-core==X`, including the `[embeddings]` extra), so every version bump also bumps those pins in `packages/cli` and `packages/mcp`. A range would let `pip install -U whypart` keep an older core or MCP server beside the new CLI, a pairing no release was tested as. `check_release_tag.py` refuses a tag while any sibling pin differs from it, and `test_check_release_tag.py` and `test_dist_packaging.py` fail on the tree before that.
