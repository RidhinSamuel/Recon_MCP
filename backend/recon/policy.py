"""Northwind's policy store.

The store is a folder with one Markdown file per policy, each with its own YAML block (owner, review date,
effective date) followed by prose for people:

    northwind/
      policies/<id>.md               company-wide rules and info pages (scope "company")
      projects/<project>/<id>.md     rules that apply only to one project (scope "<project>")
      system/system.md               Recon's own system prompts, one "## <name>" section per LLM call

A file's `kind` is `rule` (default), `info` (roster, goals, ways of working; no rule) or `system`.
Rules are loaded only from this folder, read-only. User text never reaches this module.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path, PurePosixPath
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from .vocab import Action, ChangeType, Day, Effect, Service

STALE_AFTER = timedelta(days=180)
COMPANY = "company"
SYSTEM = "system"
REQUIRED_PROMPTS = ("extract", "coach", "assess")
_FRONT_MATTER = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*\r?\n?(.*)\Z", re.S)
_PAGE_KEYS = {"title", "last_reviewed", "kind", "on_call", "goals"}


class AppliesTo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    actions: list[Action] | None = None
    services: list[Service] | None = None


class When(BaseModel):
    model_config = ConfigDict(extra="forbid")
    days: list[Day] | None = None
    change_types: list[ChangeType] | None = None


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    owner: str
    section: str = ""
    applies_to: AppliesTo = AppliesTo()
    when: When = When()
    effect: Effect
    requires: list[str] = []
    effective_from: date | None = None
    supersedes: list[str] = []
    exception_to: str | None = None
    policy: str
    why: str
    compliant_path: str = ""
    questions: list[str] = []
    page: str = ""          # filled in by the loader: the file's path inside the store
    scope: str = COMPANY    # filled in by the loader: "company" or the project name

    @property
    def source(self) -> str:
        return f"{self.page}{self.section}"

    @property
    def has_conditions(self) -> bool:
        a, w = self.applies_to, self.when
        return any(v is not None for v in (a.actions, a.services, w.days, w.change_types))


class OnCall(BaseModel):
    model_config = ConfigDict(extra="forbid")
    week_of: date
    engineer: str
    contact: str = ""


class Goal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    text: str


class Page(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    page: str               # path inside the store, e.g. "policies/friday-release-signoff.md"
    title: str
    owner: str
    last_reviewed: date
    kind: Literal["rule", "info", "system"] = "rule"
    scope: str = COMPANY
    rules: list[Rule] = []
    on_call: list[OnCall] = []
    goals: list[Goal] = []
    prompts: dict[str, str] = {}
    body: str = ""
    raw: str = ""


class Issue(BaseModel):
    level: str  # "error" or "warning"
    code: str
    message: str
    rule_ids: list[str] = []


@dataclass
class PolicyStore:
    pages: list[Page]
    load_issues: list[Issue] = field(default_factory=list)

    # ---- lookup -------------------------------------------------------------------------------

    def all_rules(self) -> list[Rule]:
        return [rule for page in self.pages for rule in page.rules]

    def rule(self, rule_id: str) -> Rule | None:
        return next((r for r in self.all_rules() if r.id == rule_id), None)

    def page(self, name: str) -> Page | None:
        name = name.lower()
        return next((p for p in self.pages if p.page.lower() == name or PurePosixPath(p.page).name.lower() == name), None)

    @property
    def projects(self) -> list[str]:
        return sorted({p.scope for p in self.pages if p.scope not in (COMPANY, SYSTEM)})

    @property
    def prompts(self) -> dict[str, str]:
        """Recon's system prompts from system/system.md. Raises if any is missing; `validate` reports it first."""
        found = {name: text for p in self.pages if p.kind == "system" for name, text in p.prompts.items()}
        missing = [n for n in REQUIRED_PROMPTS if not found.get(n)]
        if missing:
            raise LookupError(f"system/system.md is missing prompt section(s): {', '.join(missing)}")
        return found

    def active_rules(self, today: date, project: str | None = None) -> list[Rule]:
        """Rules in force today for this request: company rules plus the named project's rules, already
        effective, and not superseded by another rule in force.

        Superseded and future rules are dropped here, before matching, so stale policy never reaches the
        rule engine or the LLM's context.
        """
        in_scope = [r for r in self.all_rules() if r.scope == COMPANY or (project and r.scope == project)]
        effective = [r for r in in_scope if r.effective_from is None or r.effective_from <= today]
        superseded = {old for r in effective for old in r.supersedes}
        return [r for r in effective if r.id not in superseded]

    def on_call(self, today: date) -> OnCall | None:
        entries = [e for p in self.pages for e in p.on_call if e.week_of <= today]
        return max(entries, key=lambda e: e.week_of) if entries else None

    def section_text(self, rule: Rule, limit: int = 1200) -> str:
        """The rule's own prose (or the section it points at), so the LLM sees the page's own words."""
        page = self.page(rule.page)
        if page is None:
            return ""
        if not rule.section:
            return re.sub(r"^#\s.*\n", "", page.body.strip()).strip()[:limit]
        anchor = rule.section.lstrip("#")
        lines = page.body.splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"^(#+)\s+(.*)$", line)
            if m and _slug(m.group(2)) == anchor:
                level = len(m.group(1))
                out = []
                for nxt in lines[i + 1 :]:
                    n = re.match(r"^(#+)\s", nxt)
                    if n and len(n.group(1)) <= level:
                        break
                    out.append(nxt)
                return "\n".join(out).strip()[:limit]
        return ""

    # ---- validation ---------------------------------------------------------------------------

    def validate(self, today: date) -> list[Issue]:
        issues = list(self.load_issues)
        rules = self.all_rules()
        by_id = {r.id: r for r in rules}
        page_ids = [p.id for p in self.pages]

        for dup in sorted({i for i in page_ids if page_ids.count(i) > 1}):
            issues.append(Issue(level="error", code="duplicate_id", message=f"Id '{dup}' is used by more than one file.", rule_ids=[dup]))
        for p in self.pages:
            if p.kind != "system" and PurePosixPath(p.page).stem != p.id:
                issues.append(Issue(level="warning", code="id_filename_mismatch", message=f"{p.page} has id '{p.id}'; name the file {p.id}.md so it's easy to find."))

        for r in rules:
            links = [("supersedes", old) for old in r.supersedes] + ([("is an exception to", r.exception_to)] if r.exception_to else [])
            for verb, target_id in links:
                target = by_id.get(target_id)
                if target is None:
                    issues.append(Issue(level="error", code="missing_link", message=f"'{r.id}' {verb} '{target_id}', which doesn't exist.", rule_ids=[r.id]))
                elif r.scope != COMPANY and target.scope == COMPANY:
                    issues.append(Issue(level="error", code="project_overrides_company",
                                        message=f"Project rule '{r.id}' ({r.scope}) {verb} company rule '{target_id}'. Projects can add rules, "
                                                f"not loosen or replace company ones; ask {target.owner} to change the company rule.",
                                        rule_ids=[r.id, target_id]))
            if r.exception_to is not None and not r.has_conditions:
                issues.append(Issue(level="error", code="exception_without_conditions", message=f"Exception '{r.id}' must say when it applies (applies_to or when).", rule_ids=[r.id]))

        seen: set[frozenset[str]] = set()
        for project in [None, *self.projects]:
            for a, b in find_conflicts(self.active_rules(today, project)):
                key = frozenset((a.id, b.id))
                if key in seen:
                    continue
                seen.add(key)
                where = f" in project '{project}'" if project in (a.scope, b.scope) else ""
                issues.append(Issue(
                    level="error",
                    code="conflict",
                    message=(f"'{a.id}' ({a.source}, {a.effect}) and '{b.id}' ({b.source}, {b.effect}) cover the same situation{where} "
                             f"with opposite effects and neither supersedes nor is an exception to the other. "
                             f"Recon applies the stricter rule until the owners ({a.owner}, {b.owner}) resolve it."),
                    rule_ids=[a.id, b.id],
                ))

        for p in self.pages:
            if today - p.last_reviewed > STALE_AFTER:
                issues.append(Issue(level="warning", code="stale_page", message=f"{p.page} was last reviewed on {p.last_reviewed}; ask {p.owner} to review it."))

        try:
            _ = self.prompts
        except LookupError as exc:
            issues.append(Issue(level="error", code="missing_system_prompt", message=str(exc)))
        return issues


# ---- conflicts ----------------------------------------------------------------------------------


def _overlap(a: list | None, b: list | None) -> bool:
    return a is None or b is None or bool(set(a) & set(b))


def rules_overlap(a: Rule, b: Rule) -> bool:
    return (_overlap(a.applies_to.actions, b.applies_to.actions)
            and _overlap(a.applies_to.services, b.applies_to.services)
            and _overlap(a.when.days, b.when.days)
            and _overlap(a.when.change_types, b.when.change_types))


def linked(a: Rule, b: Rule) -> bool:
    return (a.id in b.supersedes or b.id in a.supersedes
            or a.exception_to == b.id or b.exception_to == a.id)


def opposite(a: Rule, b: Rule) -> bool:
    return {a.effect, b.effect} == {"allow", "warn"}


def find_conflicts(rules: list[Rule]) -> list[tuple[Rule, Rule]]:
    out = []
    for i, a in enumerate(rules):
        for b in rules[i + 1 :]:
            if opposite(a, b) and rules_overlap(a, b) and not linked(a, b):
                out.append((a, b))
    return out


# ---- loading ------------------------------------------------------------------------------------


def _slug(heading: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")


def _prompt_sections(body: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    current = None
    for line in body.splitlines():
        m = re.match(r"^##\s+([\w-]+)\s*$", line)
        if m:
            current = m.group(1).lower()
            sections[current] = ""
        elif current:
            sections[current] += line + "\n"
    return {k: v.strip() for k, v in sections.items()}


def parse_page(text: str, path: str, scope: str) -> Page:
    m = _FRONT_MATTER.match(text)
    if not m:
        raise ValueError("no YAML block at the top (between '---' lines)")
    meta = yaml.safe_load(m.group(1)) or {}
    if not isinstance(meta, dict):
        raise ValueError("the YAML block must be a mapping")
    kind = meta.get("kind", "rule")
    if (kind == "system") != (scope == SYSTEM):
        raise ValueError("system prompts belong in system/ with kind: system, and only there")
    page_meta = {k: v for k, v in meta.items() if k in _PAGE_KEYS | {"id", "owner"}}
    rule_meta = {k: v for k, v in meta.items() if k not in _PAGE_KEYS}
    body = m.group(2)
    page = Page(**page_meta, page=path, scope=scope, body=body, raw=text)
    if kind == "rule":
        page.rules = [Rule(**rule_meta, page=path, scope=scope)]
    elif set(rule_meta) - {"id", "owner"}:
        raise ValueError(f"a kind: {kind} file can't carry rule fields: {sorted(set(rule_meta) - {'id', 'owner'})}")
    if kind == "system":
        page.prompts = _prompt_sections(body)
    return page


def _scope_for(rel: PurePosixPath) -> str | None:
    parts = rel.parts
    if len(parts) == 2 and parts[0] == "policies":
        return COMPANY
    if len(parts) == 3 and parts[0] == "projects":
        return parts[1]
    if len(parts) == 2 and parts[0] == "system":
        return SYSTEM
    return None


def load_policies(directory: Path) -> PolicyStore:
    root = Path(directory)
    pages: list[Page] = []
    issues: list[Issue] = []
    for path in sorted(root.rglob("*.md")):
        rel = PurePosixPath(path.relative_to(root).as_posix())
        scope = _scope_for(rel)
        if scope is None:
            issues.append(Issue(level="warning", code="unplaced_file",
                                message=f"{rel} is ignored: put policies in policies/, project rules in projects/<project>/, prompts in system/."))
            continue
        try:
            pages.append(parse_page(path.read_text(encoding="utf-8"), str(rel), scope))
        except (ValueError, ValidationError, yaml.YAMLError) as exc:
            issues.append(Issue(level="error", code="parse_error", message=f"{rel}: {exc}"))
    if not any(p.rules for p in pages):
        issues.append(Issue(level="error", code="no_policies", message=f"No policy rules found under {root}."))
    return PolicyStore(pages=pages, load_issues=issues)
