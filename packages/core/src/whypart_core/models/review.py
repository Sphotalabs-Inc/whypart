"""Why a pending decision is put to a person."""

from __future__ import annotations

from enum import StrEnum


class ReviewKind(StrEnum):
    POLICY_UNREADABLE = "policy_unreadable"
    REPLACES = "replaces"
    NARROWS = "narrows"
    POLICY_PATH = "policy_path"
    SENSITIVE_PATH = "sensitive_path"
    CONFLICT = "conflict"
    BUILT_ON = "built_on"
