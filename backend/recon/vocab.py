"""The fixed vocabulary shared by policy rules and action frames.

Everything Recon matches on is one of these closed lists. Free text from the user can only ever be
mapped onto them; it can never add a new value, field or weight.
"""

from __future__ import annotations

from typing import Literal

Action = Literal["release", "deploy", "merge_to_main", "rollback", "config_change", "other"]
Service = Literal["billing", "web", "api", "auth", "other", "unknown"]
Day = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
PlannedDay = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun", "none"]
ChangeType = Literal["hotfix", "feature", "config", "unknown"]

# Rule effects, ordered from least to most strict. A verdict is the strictest effect matched.
Effect = Literal["allow", "nudge", "warn"]
Verdict = Literal["pass", "nudge", "warn"]
STRICTNESS: dict[str, int] = {"allow": 0, "pass": 0, "nudge": 1, "warn": 2}

WEEKDAYS: tuple[Day, ...] = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def verdict_for(effect: str) -> Verdict:
    return "pass" if effect == "allow" else effect  # type: ignore[return-value]
