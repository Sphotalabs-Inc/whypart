"""`whypart init` — scaffold Decision record layout in an application repo."""

from __future__ import annotations

import argparse
from pathlib import Path

from whypart_core.decisions.format import DECISIONS_DIR
from whypart_core.gitignore import GITIGNORE, append_ignore_rule
from whypart_core.importer.scan import commit_sources, count_scannable_docs
from whypart_core.layout import CACHE_IGNORE_RULE, LEDGER_DIR
from whypart_core.reasoning.conflict_config import (
    CONFLICT_CONFIG_PATH,
    ConflictConfig,
    write_conflict_config,
)
from whypart_core.reasoning.embeddings import local_embedder_available
from whypart_core.repo_files import contained_path
from whypart_core.sync import is_git_repo, recent_commit_messages

from whypart_cli.agent_targets import (
    ALL_AGENTS,
    TARGET_KEYS,
    TARGETS,
    AgentTarget,
    detection_reasons,
    parse_agents,
    write_mcp_config,
    write_rule,
)
from whypart_cli.init_output import ScanReport, format_dry_run, format_init_output
from whypart_cli.install_env import shared_environment_warning

POLICY_REL_PATH = LEDGER_DIR / "policy.yml"
GITKEEP = ".gitkeep"
DEFAULT_SCAN_MAX_COMMITS = 200

# Matches fixtures/sandbox/pr-workflows/policy.yml with an explicit version field.
POLICY_STUB = """\
version: "1"
rules:
  - id: payments-need-owner-review
    when:
      provenance: ai_assisted
      paths:
        - "payments/**"
    require:
      oversight: reviewed
      approver: codeowner
      approver_not: author
    on_violation: fail
  - id: ai-should-be-reviewed
    when:
      provenance: ai_assisted
    require:
      oversight: reviewed
    on_violation: warn
"""


def scan_candidates(*, root: Path, max_commits: int = DEFAULT_SCAN_MAX_COMMITS) -> ScanReport:
    """Count decision candidates without a model, a network call, or a write.

    Never raises: a repo that is not a git checkout still yields a doc count.
    """
    try:
        doc_count = count_scannable_docs(root)
    except OSError:
        doc_count = 0

    commit_count = 0
    try:
        if is_git_repo(root):
            commit_count = len(commit_sources(recent_commit_messages(root, limit=max_commits)))
    except OSError:
        commit_count = 0
    return ScanReport(doc_count=doc_count, commit_count=commit_count)


def scaffold_repo(*, root: Path, policy: bool = False, dry_run: bool = False) -> list[str]:
    """Create whypart layout when missing. Returns human-readable actions taken.

    The CI policy stub is written only on request (``init --policy``): most repos never use it.
    """
    actions: list[str] = []
    rl_dir = contained_path(root, root / LEDGER_DIR)
    decisions_dir = contained_path(root, root / DECISIONS_DIR)
    policy_path = contained_path(root, root / POLICY_REL_PATH)

    if not dry_run:
        rl_dir.mkdir(parents=True, exist_ok=True)
        decisions_dir.mkdir(parents=True, exist_ok=True)

    has_decision_files = any(decisions_dir.glob("*.md"))
    gitkeep_path = contained_path(root, decisions_dir / GITKEEP)
    if not has_decision_files and not gitkeep_path.exists():
        if not dry_run:
            gitkeep_path.write_text("", encoding="utf-8")
        actions.append(f"created {decisions_dir.relative_to(root)}/{GITKEEP}")

    if policy and not policy_path.is_file():
        if not dry_run:
            policy_path.write_text(POLICY_STUB, encoding="utf-8")
        actions.append(f"created {policy_path.relative_to(root)}")

    _ensure_local_embedder(root, actions, dry_run=dry_run)
    _ensure_ignored(root, CACHE_IGNORE_RULE, actions, dry_run=dry_run)
    return actions


def _ensure_local_embedder(root: Path, actions: list[str], *, dry_run: bool) -> None:
    """Start a new repo on the semantic embedder when it is installed.

    Only when no conflict.yml exists: an existing one is the team's choice. Without
    the extra, nothing is written — saving `local` would just degrade on every run;
    `format_init_output` tells the user how to install it instead.
    """
    if (root / CONFLICT_CONFIG_PATH).exists() or not local_embedder_available():
        return
    if not dry_run:
        write_conflict_config(root, ConflictConfig(embedding_provider="local"))
    actions.append(f"created {CONFLICT_CONFIG_PATH} (local embedding model)")


def _ensure_ignored(root: Path, line: str, actions: list[str], *, dry_run: bool) -> None:
    """Append `line` to .gitignore when missing, leaving other rules alone."""
    note = append_ignore_rule(root, line, dry_run=dry_run)
    if note is not None and note not in actions and f"created {GITIGNORE}" not in actions:
        actions.append(note)


def _ensure_agent_files(
    root: Path,
    whypart_root: Path | None,
    targets: tuple[AgentTarget, ...],
    *,
    rules: bool,
    actions: list[str],
    notes: list[str],
    dry_run: bool,
) -> list[AgentTarget]:
    """Write each chosen agent's MCP config and rule file; returns the agents that changed.

    A config holds an absolute path, so it is git-ignored; a rule file holds none and is
    meant to be committed.
    """
    changed: list[AgentTarget] = []
    # Agents can share a rule file, directly or through a symlink: handle each file once.
    ruled: set[Path] = set()
    for target in targets:
        before = len(actions)
        if write_mcp_config(
            root,
            target,
            whypart_root=whypart_root,
            actions=actions,
            notes=notes,
            dry_run=dry_run,
        ):
            _ensure_ignored(root, target.mcp_path or "", actions, dry_run=dry_run)
        rule_file = (root / target.rule_path).resolve()
        if rules and rule_file not in ruled:
            write_rule(root, target, actions, dry_run=dry_run)
            ruled.add(rule_file)
        if len(actions) > before:
            changed.append(target)
    return changed


def add_init_parser(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    init = sub.add_parser(
        "init",
        help="Set up .whypart/ and every coding agent's MCP config and rule in this repo",
    )
    init.add_argument(
        "--root", type=Path, default=Path.cwd(), help="Repo root to set up (default: cwd)"
    )
    init.add_argument(
        "--whypart-root",
        type=Path,
        default=None,
        help="whypart checkout to wrap the MCP command in (default: the installed executable)",
    )
    init.add_argument("--no-scan", action="store_true", help="Skip the candidate scan")
    init.add_argument(
        "--dry-run", action="store_true", help="List what would be written, and write nothing"
    )
    init.add_argument(
        "--agents",
        default=None,
        help=(
            f"Comma-separated agents to set up, or '{ALL_AGENTS}' "
            f"(default: the ones this repo uses; choose from {', '.join(TARGET_KEYS)})"
        ),
    )
    init.add_argument(
        "--policy",
        action="store_true",
        help="Also write a starter .whypart/policy.yml for `whypart check --policy`",
    )
    init.add_argument(
        "--no-rules", action="store_true", help="Write MCP configs only, not the rule files"
    )


def _select_agents(root: Path, agents: str | None) -> tuple[tuple[AgentTarget, ...], list[str]]:
    """The agents to set up, and the lines that say what was skipped and why.

    Raises ValueError for an unknown key.
    """
    if agents:
        return parse_agents(agents), []
    reasons = detection_reasons(root)
    detected = tuple(t for t in TARGETS if t.key in reasons)
    if not detected:
        return TARGETS, [
            "No coding agent detected, so this covers all of them "
            f"(`whypart init --agents <{'|'.join(TARGET_KEYS)}>` to choose)."
        ]
    # A target that is only a rule file is covered when a detected agent writes that file.
    covered = {t.rule_path for t in detected}
    skipped = [
        t
        for t in TARGETS
        if t not in detected and not (t.mcp_path is None and t.rule_path in covered)
    ]
    notes = [
        "Set up for: " + ", ".join(f"{t.label} ({reasons[t.key]})" for t in detected) + ".",
    ]
    if skipped:
        notes.append("Skipped (not detected); add one with:")
        notes.extend(f"  whypart init --agents {t.key}   # {t.label}" for t in skipped)
    return detected, notes


def run_init(
    *,
    root: Path,
    whypart_root: Path | None = None,
    scan: bool = True,
    agents: str | None = None,
    rules: bool = True,
    policy: bool = False,
    dry_run: bool = False,
) -> str:
    """Scaffold the target repo and return stdout text (always idempotent).

    Raises ValueError for an unknown ``agents`` key.
    """
    resolved_root = root.resolve()
    targets, agent_notes = _select_agents(resolved_root, agents)
    # Scan first: the rule files written below are prose too, and are not the repo's decisions.
    report = scan_candidates(root=resolved_root) if scan and not dry_run else None
    actions = scaffold_repo(root=resolved_root, policy=policy, dry_run=dry_run)
    warning = shared_environment_warning()
    notes: list[str] = [warning] if warning else []
    changed = _ensure_agent_files(
        resolved_root,
        whypart_root,
        targets,
        rules=rules,
        actions=actions,
        notes=notes,
        dry_run=dry_run,
    )
    if dry_run:
        return format_dry_run(
            root=resolved_root, actions=actions, notes=notes, agent_notes=agent_notes
        )
    return format_init_output(
        root=resolved_root,
        actions=actions,
        changed=changed,
        notes=notes,
        report=report,
        show_user_level=len(targets) == len(TARGETS),
        agent_notes=agent_notes,
        embedder_available=local_embedder_available(),
    )
