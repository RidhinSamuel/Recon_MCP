"""The MCP server (in-process client) and the HTTP API."""

import asyncio

from fastapi.testclient import TestClient
from mcp import Client

from recon import mcp_server
from recon.api import create_app
from recon.store import CheckStore

from .conftest import FRIDAY_POLICY, NORTHWIND, FakeLLM


def test_mcp_tools_and_resources(make_recon, monkeypatch):
    recon = make_recon(FakeLLM())
    monkeypatch.setattr(mcp_server, "_recon", recon)
    mcp_server._register_pages()

    async def run():
        async with Client(mcp_server.server) as client:
            tools = {t.name for t in (await client.list_tools()).tools}
            consult = await client.call_tool("recon_consult", {"question": "How do I release on a Friday?", "user": "maya"})
            text = consult.content[0].text
            check_id = recon.store.list()[0]["id"]
            reply = await client.call_tool("recon_reply", {"check_id": check_id, "answers": "Rollback is a revert of the PR, I'll ask on-call."})
            resources = {str(r.uri) for r in (await client.list_resources()).resources}
            page = await client.read_resource("northwind://policies/friday-release-signoff.md")
            return tools, text, reply.content[0].text, resources, page.contents[0].text, client.instructions

    tools, text, reply, resources, page, instructions = asyncio.run(run())
    assert tools == {"recon_consult", "recon_reply"}
    assert FRIDAY_POLICY in text and "verdict: WARN" in text
    assert text.startswith("**Recon: Northwind policy check**")   # plain Markdown, not a JSON wrapper
    assert "follow-up on check" in reply
    assert {"northwind://policies/friday-release-signoff.md", "northwind://projects/billing-service/billing-second-review.md"} <= resources
    assert not any(r.startswith("northwind://system/") for r in resources)
    assert "friday-release-signoff" in page
    assert instructions and "recon_consult BEFORE" in instructions


def test_api_lists_and_shows_checks(make_recon, tmp_path):
    store = CheckStore(tmp_path / "recon.db")
    record = make_recon(store=store).consult("How do I release on a Friday?", user="maya")
    client = TestClient(create_app(store=store, policy_dir=NORTHWIND))

    listing = client.get("/api/checks").json()
    assert listing[0]["id"] == record["id"] and listing[0]["verdict"] == "warn" and listing[0]["user"] == "maya"
    detail = client.get(f"/api/checks/{record['id']}").json()
    assert detail["matched"][0]["policy"] == FRIDAY_POLICY
    assert client.get("/api/checks/missing").status_code == 404
    policy = client.get("/api/policy").json()
    assert "policies/friday-release-signoff.md" in {p["path"] for p in policy["pages"]}
    assert policy["projects"] == ["billing-service"] and policy["issues"] == []
    connect = client.get("/api/connect").json()
    assert connect["server_name"] == "recon" and connect["tools"] == ["recon_consult", "recon_reply"]
    assert connect["plugin"] == "recon" and connect["marketplace"] == "northwind" and connect["package_subdir"] == "backend"
    # Nothing machine-specific leaks to the browser: no local paths in the connect info.
    assert not any(k in connect for k in ("uv", "backend_dir", "policy_dir"))
    assert ":\\" not in str(connect) and "/Users/" not in str(connect) and "/home/" not in str(connect)
