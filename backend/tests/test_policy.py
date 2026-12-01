"""The policy store: one file per policy, project scopes, system prompts, versioning and conflicts (decisions 18, 19)."""

import datetime as dt

from recon.engine import evaluate
from recon.frame import ActionFrame
from recon.policy import load_policies

from .conftest import FRIDAY, FakeLLM, new_store_dir, write_page

DAY = FRIDAY.date()
RELEASE = ActionFrame(action="release", service="web", planned_day="none", change_type="unknown")
HOTFIX = ActionFrame(action="release", service="web", planned_day="none", change_type="hotfix")

FRIDAY_RULE = """
id: friday-release-signoff
title: Friday releases
owner: platform-team
last_reviewed: 2026-11-10
effective_from: 2025-03-01
applies_to: {actions: [release, deploy, merge_to_main]}
when: {days: [fri]}
effect: warn
requires: [on_call_signoff]
policy: "Releases on a Friday need sign-off from whoever is on call before they ship."
why: "Weekend cover is thin."
"""


def rule(id_: str, effect: str, extra: str = "", owner: str = "eng-leadership", effective: str = "2026-11-01") -> str:
    return f"""
id: {id_}
title: {id_}
owner: {owner}
last_reviewed: 2026-11-01
effective_from: {effective}
applies_to: {{actions: [release]}}
when: {{days: [fri]}}
effect: {effect}
policy: "Policy text for {id_}."
why: "Because."
{extra}
"""


def store_with(tmp_path, files: dict[str, str]):
    root = new_store_dir(tmp_path)
    write_page(root, "policies/friday-release-signoff.md", FRIDAY_RULE)
    for rel, block in files.items():
        write_page(root, rel, block)
    return load_policies(root)


def codes(store):
    return {i.code for i in store.validate(DAY)}


# ---- the real store ---------------------------------------------------------------------------------


def test_real_northwind_store_is_valid_and_modular(policies):
    assert [i for i in policies.validate(DAY) if i.level == "error"] == []
    assert all(p.page.startswith(("policies/", "projects/", "system/")) for p in policies.pages)
    assert {r.id for r in policies.active_rules(DAY)} >= {"friday-release-signoff", "billing-rollback-plan"}
    assert policies.projects == ["billing-service"]
    assert set(policies.prompts) >= {"extract", "coach", "assess"}


def test_each_policy_file_carries_its_own_dates(policies):
    friday = policies.rule("friday-release-signoff")
    assert friday.page == "policies/friday-release-signoff.md"
    assert friday.effective_from == dt.date(2025, 3, 1)
    assert policies.page("friday-release-signoff.md").last_reviewed == dt.date(2026, 11, 10)


def test_project_rules_apply_only_to_their_project(policies):
    company = {r.id for r in policies.active_rules(DAY)}
    billing = {r.id for r in policies.active_rules(DAY, "billing-service")}
    assert "billing-second-review" not in company
    assert billing == company | {"billing-second-review"}


def test_on_call_roster(policies):
    assert policies.on_call(dt.date(2026, 12, 4)).engineer == "Priya Raman"
    assert policies.on_call(dt.date(2026, 12, 8)).engineer == "Tomás Ortega"


# ---- versioning and conflicts -------------------------------------------------------------------------


def test_unlinked_conflict_is_flagged_and_stricter_rule_wins(tmp_path, make_recon):
    store = store_with(tmp_path, {"policies/friday-deploys-ok.md": rule("friday-deploys-ok", "allow")})
    assert "conflict" in codes(store)

    ev = evaluate([RELEASE], "fri", store.active_rules(DAY))
    assert ev.verdict == "warn"
    assert [r.id for r in ev.matched] == ["friday-release-signoff"]
    assert {frozenset((a.id, b.id)) for a, b in ev.conflicts} == {frozenset({"friday-release-signoff", "friday-deploys-ok"})}

    record = make_recon(FakeLLM(frame=RELEASE.model_dump()), policy_store=store).consult("How do I release on a Friday?")
    assert "policy_conflict" in record["flags"]
    assert "Northwind policies conflict here" in record["message"]
    assert "Policy text for friday-deploys-ok." in record["message"]


def test_newer_file_wins_only_when_it_supersedes(tmp_path):
    store = store_with(tmp_path, {"policies/friday-releases-allowed.md":
                                  rule("friday-releases-allowed", "allow", "supersedes: [friday-release-signoff]")})
    assert "conflict" not in codes(store)
    assert {r.id for r in store.active_rules(DAY)} == {"friday-releases-allowed"}
    assert evaluate([RELEASE], "fri", store.active_rules(DAY)).verdict == "pass"


def test_future_rule_is_not_active_yet(tmp_path):
    store = store_with(tmp_path, {"policies/friday-releases-allowed.md":
                                  rule("friday-releases-allowed", "allow", "supersedes: [friday-release-signoff]", effective="2027-01-01")})
    assert {r.id for r in store.active_rules(DAY)} == {"friday-release-signoff"}
    assert evaluate([RELEASE], "fri", store.active_rules(DAY)).verdict == "warn"


def test_exception_applies_only_when_its_conditions_match(tmp_path):
    store = store_with(tmp_path, {"policies/friday-hotfix-exception.md": """
        id: friday-hotfix-exception
        title: Sev-1 hotfixes on Friday
        owner: platform-team
        last_reviewed: 2026-11-01
        exception_to: friday-release-signoff
        applies_to: {actions: [release]}
        when: {days: [fri], change_types: [hotfix]}
        effect: nudge
        policy: "Sev-1 hotfixes may ship on Friday; tell the on-call engineer."
        why: "Leaving a sev-1 open all weekend is worse."
        """})
    assert "conflict" not in codes(store)
    rules = store.active_rules(DAY)
    hot = evaluate([HOTFIX], "fri", rules)
    assert (hot.verdict, hot.suppressed) == ("nudge", ["friday-release-signoff"])
    assert evaluate([RELEASE], "fri", rules).verdict == "warn"
    # Stricter reading wins: if either reader says it isn't a hotfix, the base rule stays.
    assert evaluate([HOTFIX, RELEASE], "fri", rules).verdict == "warn"


# ---- projects -------------------------------------------------------------------------------------------


def test_project_rule_cannot_supersede_a_company_rule(tmp_path):
    store = store_with(tmp_path, {"projects/web-app/friday-ok.md":
                                  rule("friday-ok", "allow", "supersedes: [friday-release-signoff]", owner="web-team")})
    assert "project_overrides_company" in codes(store)


def test_project_allow_rule_conflicts_and_company_rule_still_wins(tmp_path):
    store = store_with(tmp_path, {"projects/web-app/friday-ok.md": rule("friday-ok", "allow", owner="web-team")})
    issues = [i for i in store.validate(DAY) if i.code == "conflict"]
    assert issues and "in project 'web-app'" in issues[0].message
    assert evaluate([RELEASE], "fri", store.active_rules(DAY, "web-app")).verdict == "warn"


def test_project_rule_adds_a_warning(make_recon):
    frame = {"action": "release", "service": "billing", "planned_day": "none", "change_type": "unknown"}
    with_project = make_recon(FakeLLM(frame=frame)).consult("Ship the invoice fix", project="billing-service")
    without = make_recon(FakeLLM(frame=frame)).consult("Ship the invoice fix")
    assert "billing-second-review" in [m["id"] for m in with_project["matched"]]
    assert "project rule for billing-service" in with_project["message"]
    assert "billing-second-review" not in [m["id"] for m in without["matched"]]


def test_unknown_project_is_flagged_and_ignored(make_recon):
    record = make_recon().consult("How do I release on a Friday?", project="no-such-project")
    assert "unknown_project" in record["flags"] and record["project"] is None
    assert record["verdict"] == "warn"


# ---- structure ------------------------------------------------------------------------------------------


def test_structural_errors(tmp_path):
    store = store_with(tmp_path, {
        "policies/friday-dupe.md": rule("friday-release-signoff", "warn"),
        "policies/loose-exception.md": """
            id: loose-exception
            title: Loose
            owner: x
            last_reviewed: 2026-11-01
            exception_to: friday-release-signoff
            effect: allow
            policy: "Anything goes."
            why: "No conditions."
            """,
        "policies/points-nowhere.md": rule("points-nowhere", "nudge", "supersedes: [no-such-rule]"),
    })
    assert {"duplicate_id", "exception_without_conditions", "missing_link", "id_filename_mismatch"} <= codes(store)


def test_stale_misplaced_and_broken_files(tmp_path):
    root = new_store_dir(tmp_path)
    write_page(root, "policies/friday-release-signoff.md", FRIDAY_RULE.replace("2026-11-10", "2025-01-01"))
    (root / "policies" / "broken.md").write_text("no yaml here", encoding="utf-8")
    write_page(root, "stray.md", rule("stray", "warn"))
    assert {"stale_page", "parse_error", "unplaced_file"} <= codes(load_policies(root))


def test_missing_system_prompts_are_an_error(tmp_path):
    root = new_store_dir(tmp_path, with_system=False)
    write_page(root, "policies/friday-release-signoff.md", FRIDAY_RULE)
    assert "missing_system_prompt" in codes(load_policies(root))


def test_system_prompts_come_from_system_md(make_recon, policies):
    llm = FakeLLM()
    make_recon(llm).consult("How do I release on a Friday?")
    systems = {k: s for k, s, _ in llm.calls}
    assert systems["extract"] == policies.prompts["extract"]
    assert systems["coach"] == policies.prompts["coach"]
    assert "request parser" in systems["extract"]
