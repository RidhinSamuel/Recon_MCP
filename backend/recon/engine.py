"""The rule engine: plain code that decides the verdict. No LLM is involved here."""

from __future__ import annotations

from dataclasses import dataclass, field

from .frame import ActionFrame
from .policy import Rule, find_conflicts
from .vocab import STRICTNESS, Day, Verdict, verdict_for


@dataclass
class Evaluation:
    verdict: Verdict
    matched: list[Rule]
    conflicts: list[tuple[Rule, Rule]] = field(default_factory=list)
    suppressed: list[str] = field(default_factory=list)

    @property
    def primary(self) -> Rule | None:
        """The strictest matched rule, which the reply is built around."""
        return self.matched[0] if self.matched else None


def _priority(rule: Rule) -> tuple:
    """Order of matched rules; the first one is the reply's main rule. Strictest first, then rules tied to
    when you act (they change what to do right now), then the more specific, then by id so order never
    depends on file layout."""
    a, w = rule.applies_to, rule.when
    conditions = sum(v is not None for v in (a.actions, a.services, w.days, w.change_types))
    timed = w.days is not None or w.change_types is not None
    return (-STRICTNESS[rule.effect], not timed, -conditions, rule.id)


def matches(rule: Rule, frame: ActionFrame, days: set[str]) -> bool:
    a, w = rule.applies_to, rule.when
    if a.actions is not None and frame.action not in a.actions:
        return False
    if a.services is not None and frame.service not in a.services:
        return False
    if w.days is not None and not days.intersection(w.days):
        return False
    if w.change_types is not None and frame.change_type not in w.change_types:
        return False
    return True


def _match_frame(rules: list[Rule], frame: ActionFrame, today: Day) -> tuple[dict[str, Rule], list[str]]:
    # The day always includes today from Recon's clock; a day the user plans for is checked as well.
    days = {today} | ({frame.planned_day} if frame.planned_day != "none" else set())
    hits = {r.id: r for r in rules if matches(r, frame, days)}
    suppressed = []
    for rule in list(hits.values()):
        if rule.exception_to and rule.exception_to in hits:
            # An exception only narrows its base rule when the exception's own conditions match.
            del hits[rule.exception_to]
            suppressed.append(rule.exception_to)
    return hits, suppressed


def evaluate(frames: list[ActionFrame], today: Day, rules: list[Rule]) -> Evaluation:
    """Match every frame against the active rules and keep the union, so the stricter reading wins.

    A frame can only add matches, never remove another frame's: user text that fools one reader into
    a lenient frame can't lower the verdict the other reader produced.
    """
    hits: dict[str, Rule] = {}
    suppressed: list[str] = []
    for frame in frames:
        frame_hits, frame_suppressed = _match_frame(rules, frame, today)
        hits.update(frame_hits)
        suppressed.extend(frame_suppressed)
    # A rule suppressed by an exception under one frame but matched under another stays matched.
    suppressed = sorted(set(s for s in suppressed if s not in hits))

    matched = sorted(hits.values(), key=_priority)
    conflicts = find_conflicts(matched)
    verdict = verdict_for(matched[0].effect) if matched else "pass"
    # Allow rules never appear as the reason for a verdict; they only show up in conflicts.
    matched = [r for r in matched if r.effect != "allow"] or matched
    return Evaluation(verdict=verdict, matched=matched, conflicts=conflicts, suppressed=suppressed)
