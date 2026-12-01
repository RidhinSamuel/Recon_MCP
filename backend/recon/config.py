"""Runtime settings.

Everything has a default that works wherever Recon is installed (uvx, a plugin, pip, a checkout):
policies and the UI ship inside the package, and the check log lives in the user's home directory.
Environment variables override each default.
"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent

# The public repo the install snippets point at. RECON_REPO overrides it for a fork or mirror.
REPO = os.environ.get("RECON_REPO", "RidhinSamuel/Recon_MCP")
MARKETPLACE = "northwind"
PLUGIN = "recon"


def policy_dir() -> Path:
    """Northwind's policy store. Defaults to the copy bundled with the package."""
    return Path(os.environ.get("RECON_POLICY_DIR", PACKAGE_DIR / "northwind"))


def db_path() -> Path:
    """The check log. Defaults to ~/.recon/recon.db, outside the install folder."""
    return Path(os.environ.get("RECON_DB", Path.home() / ".recon" / "recon.db"))


def ui_dir() -> Path:
    """The built activity-log UI, shipped inside the package."""
    return PACKAGE_DIR / "ui"


def project() -> str:
    """The project this Recon server is set up for (from the MCP server's config), e.g. "billing-service"."""
    return os.environ.get("RECON_PROJECT", "")


def llm_enabled() -> bool:
    """RECON_LLM=off forces code-only mode, even when the Claude Code CLI is installed."""
    return os.environ.get("RECON_LLM", "claude").lower() not in ("off", "none", "0", "false")


def model() -> str:
    return os.environ.get("RECON_MODEL", "claude-opus-5-5")


def now() -> datetime:
    """Recon's clock. The day of the week always comes from here, never from the LLM or the user.

    RECON_NOW (ISO 8601, e.g. 2026-12-04T15:00) pins the clock for demos and tests.
    """
    fixed = os.environ.get("RECON_NOW")
    return datetime.fromisoformat(fixed) if fixed else datetime.now()
