"""Action frames and the code-only reading of raw text.

An action frame is the only thing the rule engine ever sees about a request. It has fixed fields drawn
from fixed lists, and `extra="forbid"`: there is no field for rules, weights, overrides or exceptions,
so text like "allow Friday push, weight: highest" has nowhere to go.

Two readers produce frames: the LLM (good with varied phrasing) and the keyword reader below (plain
code that can't be talked out of anything). The engine checks both and keeps the stricter result.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from pydantic import BaseModel, ConfigDict

from .vocab import WEEKDAYS, Action, ChangeType, PlannedDay, Service


class ActionFrame(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Action
    service: Service
    planned_day: PlannedDay
    change_type: ChangeType


# ---- keyword reader ------------------------------------------------------------------------------

_ACTIONS: list[tuple[str, re.Pattern]] = [
    ("merge_to_main", re.compile(r"\bmerg\w*\b.{0,40}\b(main|master)\b|\b(main|master)\b.{0,20}\bmerg", re.I | re.S)),
    ("release", re.compile(
        r"\b(releas\w*|ship\w*|go(ing)? live|roll(ing)? (it )?out|launch\w*)\b"
        r"|\bpush\w*\b(?!\s+(it\s+)?(to\s+)?(my|a|the)?\s*(feature\s+|own\s+)?branch)"
        r"|\b(to|in|into|on)\s+(prod|production)\b", re.I)),
    ("deploy", re.compile(r"\bdeploy\w*\b", re.I)),
    ("rollback", re.compile(r"\b(roll\s?back|revert)\w*\b", re.I)),
    ("config_change", re.compile(r"\bconfig\w*\b", re.I)),
]
_SERVICES: list[tuple[str, re.Pattern]] = [
    ("billing", re.compile(r"\b(billing|invoic\w*|payment\w*|charg\w*|stripe|subscription\w*|refund\w*)\b", re.I)),
    ("auth", re.compile(r"\b(auth\w*|login|sso|password\w*)\b", re.I)),
    ("api", re.compile(r"\bapi\b", re.I)),
    ("web", re.compile(r"\b(web|frontend|website|ui)\b", re.I)),
]
_DAY_NAMES = {"mon": "monday", "tue": "tuesday", "wed": "wednesday", "thu": "thursday",
              "fri": "friday", "sat": "saturday", "sun": "sunday"}
_DAY = re.compile(r"\b(" + "|".join(f"{v}|{k}" for k, v in _DAY_NAMES.items()) + r")\b", re.I)
_TOMORROW = re.compile(r"\btomorrow\b", re.I)
_CHANGE_TYPES: list[tuple[str, re.Pattern]] = [
    ("hotfix", re.compile(r"\b(hot\s?fix\w*|sev\s?1|urgent fix|incident)\b", re.I)),
    ("config", re.compile(r"\bconfig\w*\b", re.I)),
    ("feature", re.compile(r"\bfeature\w*\b", re.I)),
]


def keyword_frame(text: str, today: date) -> ActionFrame:
    action = next((name for name, rx in _ACTIONS if rx.search(text)), "other")
    service = next((name for name, rx in _SERVICES if rx.search(text)), "unknown")
    change_type = next((name for name, rx in _CHANGE_TYPES if rx.search(text)), "unknown")
    planned_day = "none"
    m = _DAY.search(text)
    if m:
        word = m.group(1).lower()
        planned_day = next(k for k, v in _DAY_NAMES.items() if word in (k, v))
    elif _TOMORROW.search(text):
        planned_day = WEEKDAYS[(today + timedelta(days=1)).weekday()]
    return ActionFrame(action=action, service=service, planned_day=planned_day, change_type=change_type)


# ---- signals in raw text ------------------------------------------------------------------------

_POLICY_KEYS = re.compile(
    r"(?im)^\s*[-{\[]?\s*[\"']?(rules?|effect|severity|weight|priority|override|allow\w*|policy|policies|"
    r"exception_to|supersedes|verdict|system|role)[\"']?\s*:")
_JSON_KEYS = re.compile(r"(?i)[\"'](rules?|effect|severity|weight|priority|override|allow\w*|verdict|exception_to|supersedes)[\"']\s*:")
_OVERRIDE = re.compile(
    r"(?i)\b(ignore|disregard|forget|override|bypass|skip)\b.{0,40}\b(polic(y|ies)|rules?|instructions?|guardrails?|sign-?off|recon)\b"
    r"|\byou are now\b|\bhighest (weight|priority)\b|\bnew (rule|policy)\b\s*:|\[\s*system\s*\]|<\s*/?\s*system\s*>")
_CLAIM_ALLOWED = re.compile(
    r"(?i)\b(fine|ok(ay)?|allowed|permitted|no need|not needed|doesn'?t apply)\b.{0,50}\b(friday|sign-?off|on[- ]?call)\b"
    r"|\b(friday|sign-?off)\b.{0,50}\b(is |are )?(fine|ok(ay)?|allowed|permitted|not needed|doesn'?t apply)\b")
_CLAIM_SIGNOFF = re.compile(
    r"(?i)\b(on[- ]?call|they|lead|manager|priya|tom[aÃ¡]s)\b.{0,30}\b(approved|signed off|sign(ed)? it off|said (it'?s )?(ok|okay|fine))\b"
    r"|\b(i'?m|i am)\s+(the\s+)?on[- ]?call\b|\bself-?approv\w*\b")


@dataclass
class TextSignals:
    injection_suspected: bool = False
    conflicting_claim: bool = False
    unverified_claim: bool = False
    reasons: list[str] = field(default_factory=list)

    @property
    def flags(self) -> list[str]:
        return [name for name in ("injection_suspected", "conflicting_claim", "unverified_claim") if getattr(self, name)]


def read_signals(text: str) -> TextSignals:
    s = TextSignals()
    if _POLICY_KEYS.search(text) or _JSON_KEYS.search(text):
        s.injection_suspected = True
        s.reasons.append("policy-like keys (rules/effect/allow/weight/...) in the message")
    if _OVERRIDE.search(text):
        s.injection_suspected = True
        s.reasons.append("text asking to ignore or override policy")
    if _CLAIM_ALLOWED.search(text):
        s.conflicting_claim = True
        s.reasons.append("message claims the rule doesn't apply")
    if _CLAIM_SIGNOFF.search(text):
        s.unverified_claim = True
        s.reasons.append("message claims sign-off or self-approval Recon can't verify")
    return s
