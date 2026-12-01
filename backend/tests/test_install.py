"""Recon works wherever it's installed: defaults that don't depend on a checkout, and code-only mode."""

from pathlib import Path

from recon import config
from recon.pipeline import Recon
from recon.store import CheckStore

from .conftest import FRIDAY_POLICY, MONDAY


def test_defaults_do_not_depend_on_a_checkout(monkeypatch):
    for var in ("RECON_POLICY_DIR", "RECON_DB", "RECON_REPO"):
        monkeypatch.delenv(var, raising=False)
    assert config.policy_dir() == config.PACKAGE_DIR / "northwind"          # bundled policies
    assert config.db_path() == Path.home() / ".recon" / "recon.db"          # user data, not the install dir
    assert (config.ui_dir() / "index.html").exists()                        # built UI ships in the package
    assert (config.policy_dir() / "system" / "system.md").exists()


def test_settings_override_defaults(monkeypatch, tmp_path):
    monkeypatch.setenv("RECON_POLICY_DIR", str(tmp_path / "p"))
    monkeypatch.setenv("RECON_DB", str(tmp_path / "x.db"))
    assert config.policy_dir() == tmp_path / "p" and config.db_path() == tmp_path / "x.db"


def test_code_only_mode_gives_the_same_verdict(make_recon, policies):
    recon = make_recon(llm=None)
    recon.llm = None
    record = recon.consult("I have a billing fix ready. How do I release on a Friday?")
    assert record["verdict"] == "warn" and record["matched"][0]["id"] == "friday-release-signoff"
    assert "code_only" in record["flags"] and "llm_frame_failed" not in record["flags"]
    assert record["frames"]["llm"] is None and record["extract_attempts"] == []
    assert record["coaching_source"] == "policy_page"
    assert f'"{FRIDAY_POLICY}"' in record["message"]
    assert policies.rule("friday-release-signoff").why in record["message"]
    assert "code-only mode" in record["message"]
    follow = recon.follow_up(record["id"], "I'll ask on-call; rollback is reverting the PR in about five minutes.")
    assert "follow-up on check" in follow["message"]


def test_code_only_quiet_day_passes(make_recon):
    recon = make_recon(when=MONDAY)
    recon.llm = None
    assert recon.consult("How do I release the web fix?")["verdict"] == "pass"


def test_from_env_falls_back_to_code_only(monkeypatch, tmp_path):
    monkeypatch.setenv("RECON_DB", str(tmp_path / "recon.db"))
    monkeypatch.setenv("RECON_LLM", "off")
    recon = Recon.from_env()
    assert recon.code_only
    assert isinstance(recon.store, CheckStore) and recon.store.path == tmp_path / "recon.db"
