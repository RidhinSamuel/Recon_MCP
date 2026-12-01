from __future__ import annotations

import datetime as dt
import shutil
import textwrap
from pathlib import Path

import pytest

from recon.config import PACKAGE_DIR
from recon.llm import LLMError
from recon.pipeline import Recon
from recon.policy import load_policies
from recon.store import CheckStore

NORTHWIND = PACKAGE_DIR / "northwind"

FRIDAY = dt.datetime(2026, 12, 4, 15, 0)   # Friday afternoon, when Maya asked
MONDAY = dt.datetime(2026, 12, 7, 10, 0)
TUESDAY = dt.datetime(2026, 12, 1, 11, 0)

FRIDAY_POLICY = "Releases on a Friday need sign-off from whoever is on call before they ship."
FRIDAY_SOURCE = "policies/friday-release-signoff.md"

RELEASE_FRAME = {"action": "release", "service": "billing", "planned_day": "none", "change_type": "unknown"}
GOOD_COACHING = {
    "why": "Weekend cover is thin, so a Friday release that breaks can stay broken until Monday.",
    "questions": ["Have you asked the on-call engineer to sign off yet?",
                  "How would you roll this billing change back, and how long would it take?"],
}
GOOD_ASSESSMENT = {"feedback": "Your rollback plan is concrete. Make sure the on-call engineer sees it.", "answered": [True, True]}


def call_kind(schema: dict) -> str:
    props = schema.get("properties", {})
    return "extract" if "action" in props else "coach" if "why" in props else "assess"


class FakeLLM:
    """Stands in for Claude. Scripted answers per call kind; records (kind, system, prompt) for every call."""

    def __init__(self, frame=RELEASE_FRAME, coaching=(GOOD_COACHING,), assessment=GOOD_ASSESSMENT, fail_extract=False):
        self.frame = frame
        self.coaching = list(coaching)
        self.assessment = assessment
        self.fail_extract = fail_extract
        self.calls: list[tuple[str, str, str]] = []

    def complete_json(self, *, system: str, prompt: str, schema: dict) -> dict:
        kind = call_kind(schema)
        self.calls.append((kind, system, prompt))
        if kind == "extract":
            if self.fail_extract:
                raise LLMError("simulated failure")
            return dict(self.frame)
        if kind == "coach":
            return dict(self.coaching.pop(0) if len(self.coaching) > 1 else self.coaching[0])
        return dict(self.assessment)

    def prompt(self, kind: str) -> str:
        return next(p for k, _, p in self.calls if k == kind)


@pytest.fixture
def policies():
    return load_policies(NORTHWIND)


@pytest.fixture
def make_recon(policies):
    def make(llm: FakeLLM | None = None, when: dt.datetime = FRIDAY, store: CheckStore | None = None, policy_store=None) -> Recon:
        return Recon(policy_store or policies, llm or FakeLLM(), store or CheckStore(":memory:"), clock=lambda: when)
    return make


def write_page(root: Path, rel: str, yaml_block: str, body: str = "# Page\n\nSome prose.\n") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + textwrap.dedent(yaml_block).strip() + "\n---\n" + body, encoding="utf-8")
    return path


def new_store_dir(root: Path, with_system: bool = True) -> Path:
    """A fresh policy store folder with Recon's real system prompts copied in."""
    if with_system:
        (root / "system").mkdir(parents=True, exist_ok=True)
        shutil.copy(NORTHWIND / "system" / "system.md", root / "system" / "system.md")
    return root
