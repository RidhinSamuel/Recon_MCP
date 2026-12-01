"""Read-only HTTP API, and the built UI (activity log + connect guide)."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import config
from .policy import load_policies
from .store import CheckStore


def create_app(store: CheckStore | None = None, policy_dir: Path | None = None) -> FastAPI:
    store = store or CheckStore(config.db_path())
    policy_dir = policy_dir or config.policy_dir()
    app = FastAPI(title="Recon API")
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                       allow_methods=["GET"], allow_headers=["*"])

    @app.get("/api/checks")
    def list_checks(limit: int = 100) -> list[dict]:
        return [{
            "id": r["id"], "created_at": r["created_at"], "recon_time": r["recon_time"], "day": r["day"],
            "user": r["user"], "project": r.get("project"), "question": r["question"], "verdict": r["verdict"],
            "flags": r["flags"], "rule_ids": [m["id"] for m in r["matched"]], "status": r["status"],
            "followups": len(r["followups"]),
        } for r in store.list(limit)]

    @app.get("/api/checks/{check_id}")
    def get_check(check_id: str) -> dict:
        record = store.get(check_id)
        if record is None:
            raise HTTPException(status_code=404, detail="check not found")
        return record

    @app.get("/api/policy")
    def policy() -> dict:
        policies = load_policies(policy_dir)
        today = config.now().date()
        return {
            "pages": [{"path": p.page, "id": p.id, "title": p.title, "kind": p.kind, "scope": p.scope, "owner": p.owner,
                       "last_reviewed": str(p.last_reviewed),
                       "effective_from": str(p.rules[0].effective_from) if p.rules and p.rules[0].effective_from else None}
                      for p in policies.pages],
            "projects": policies.projects,
            "active_rules": [{"id": r.id, "source": r.source, "scope": r.scope, "effect": r.effect, "policy": r.policy}
                             for r in policies.active_rules(today)],
            "issues": [i.model_dump() for i in policies.validate(today)],
        }

    @app.get("/api/connect")
    def connect() -> dict:
        """What the Connect guide needs. Nothing machine-specific: installs come from the public repo."""
        return {
            "server_name": "recon",
            "repo": config.REPO,
            "marketplace": config.MARKETPLACE,
            "plugin": config.PLUGIN,
            "package_subdir": "backend",
            "projects": load_policies(policy_dir).projects,
            "tools": ["recon_consult", "recon_reply"],
        }

    ui = config.ui_dir()
    if (ui / "index.html").exists():
        app.mount("/", StaticFiles(directory=ui, html=True), name="ui")
    return app
