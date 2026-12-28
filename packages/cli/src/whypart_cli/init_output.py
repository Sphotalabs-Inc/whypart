"""The text `whypart init` prints: what it did, or what a dry run would do."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from whypart_core.links import INSTALL_DOCS_URL

from whypart_cli.agent_targets import USER_LEVEL_CONFIGS, AgentTarget, installed_cli

# Leads with developer value (S29): what the tool does for the person running `init`.
EMBEDDINGS_LABEL = "Optional real embeddings for related decisions:"
EMBEDDINGS_TOOL_COMMAND = 'uv tool install --force "whypart[embeddings]"'
EMBEDDINGS_DOCS_POINTER = f"see {INSTALL_DOCS_URL}"
HEADLINE = (
    "Decision memory for AI-assisted codebases — "
    "never lose the why behind a line, function, or file."
)


@dataclass(frozen=True)
class ScanReport:
    doc_count: int
    commit_count: int

    @property
    def total(self) -> int:
        return self.doc_count + self.commit_count


def embeddings_command() -> str:
    """One thing to do, for the way this process was installed: a command, or the docs."""
    return EMBEDDINGS_TOOL_COMMAND if installed_cli() else EMBEDDINGS_DOCS_POINTER


def _scan_lines(report: ScanReport) -> list[str]:
    if report.total == 0:
        return [
            "No decision candidates found. Records will accrue as your agent "
            "calls `record_decision`."
        ]
    return [
        f"Found {report.total} decision candidates in this repo "
        f"({report.doc_count} documents, {report.commit_count} commit messages). "
        "They were read on this machine; nothing was sent anywhere.",
        "",
        "To turn them into decisions (needs a model; a local one keeps it all here):",
        "  whypart config --provider anthropic --model claude-sonnet-5   # one-time",
        "  whypart import --extracted-by anthropic/claude-sonnet-5       # propose them",
        "  whypart confirm --all                                         # review, accept",
    ]


# Cursor reads .cursor/mcp.json only from the folder it has open. Opened one level up, it never sees
# this file, and a hand-written "." entry then points the server at the wrong repo.
CURSOR_MCP_HINT = (
    "Cursor reads .cursor/mcp.json only from the folder you open, so open {root} itself "
    "(`cursor {root}`), not a parent folder. Then check Settings > MCP shows whypart "
    "switched on."
)


# Codex ignores a project's config until the project is trusted, and says nothing about it.
CODEX_TRUST_HINT = (
    "Codex reads .codex/config.toml only in a project you have trusted, so open {root} in "
    "Codex and accept the trust prompt. `codex mcp list` should then show whypart."
)


def format_init_output(
    *,
    root: Path,
    actions: list[str],
    changed: list[AgentTarget],
    notes: list[str],
    report: ScanReport | None = None,
    show_user_level: bool = True,
    agent_notes: list[str] | None = None,
    embedder_available: bool,
) -> str:
    lines = [HEADLINE, "", f"whypart initialized in {root.resolve()}", ""]
    lines.append("Decision records live in .whypart/decisions/")
    lines.extend(f"  + {action}" for action in actions)
    if not actions:
        lines.append("  No changes: everything was already set up.")
    lines.extend(["", *agent_notes] if agent_notes else [])
    if changed:
        names = ", ".join(t.label for t in changed if t.mcp_path) or "your agent"
        lines.extend(["", f"Restart {names} to pick up the MCP server and the rule."])
        if any(t.key == "cursor" for t in changed):
            lines.append(CURSOR_MCP_HINT.format(root=root.resolve()))
        if any(t.key == "codex" for t in changed):
            lines.append(CODEX_TRUST_HINT.format(root=root.resolve()))
    for note in notes:
        lines.extend(["", note])
    if show_user_level:
        lines.extend(["", "Other agents keep their MCP config in your home directory:"])
        lines.extend(f"  {name}: {where}" for name, where in USER_LEVEL_CONFIGS)
    if report is not None:
        lines.extend(["", *_scan_lines(report)])
    if not embedder_available:
        lines.extend(["", f"{EMBEDDINGS_LABEL} {embeddings_command()}"])
    lines.extend(
        [
            "",
            "Next:",
            "  whypart ui     # a checklist walks you through the rest",
            "",
            "What shows up when:",
            "  Review     after your agent records its first decision",
            "  Map        after `whypart map --scan` (no model needed), or your agent maps it",
            "  Conflicts  once related decisions are judged (optional; your agent can do it)",
        ]
    )
    return "\n".join(lines) + "\n"


def format_dry_run(
    *, root: Path, actions: list[str], notes: list[str], agent_notes: list[str]
) -> str:
    """What `init` would do, in the words of its own action list."""
    lines = [f"Dry run: nothing was written. In {root.resolve()}, `whypart init` would:"]
    for action in actions:
        verb, _, rest = action.partition(" ")
        lines.append(f"  + would {verb.removesuffix('d')} {rest}")
    if not actions:
        lines.append("  change nothing: everything is already set up.")
    lines.extend(["", *agent_notes] if agent_notes else [])
    for note in notes:
        lines.extend(["", note])
    lines.extend(["", "Run the same command without --dry-run to apply."])
    return "\n".join(lines) + "\n"
