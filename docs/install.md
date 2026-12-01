# Install, connect and develop

[← Back to the README](../README.md)

Recon is a plug-in MCP server: any Northwind employee installs it straight from this repo, with no clone and no paths to edit. `uvx` fetches the package, its dependencies and a suitable Python on first use.

**You need:**
- [uv](https://docs.astral.sh/uv/getting-started/installation/).
- **Claude Code, logged in (recommended).** Recon is built around it: Recon's own LLM runs on your Claude subscription through the `claude` CLI. Without it, Recon runs in **code-only mode**: the same rule checks and verdicts, with the reasons and questions taken from the policy page.

The UI's **Connect your AI tool** tab shows all of this with copy buttons (`recon ui`, then open `#connect`):

![The connect guide](images/connect-guide.png)

**Claude Code plugin (recommended).** Run this inside Claude Code:

```
/plugin install recon --marketplace RidhinSamuel/Recon_MCP
```

On older Claude Code, run `/plugin marketplace add RidhinSamuel/Recon_MCP`, then `/plugin install recon@northwind`. The plugin adds:
- the Recon MCP server;
- a `recon` skill that tells Claude when to consult Recon;
- a hook that adds a reminder whenever a prompt sounds like a release, deploy or merge.

**Claude Code, MCP server only:**

```powershell
claude mcp add recon --scope user -- uvx --from git+https://github.com/RidhinSamuel/Recon_MCP#subdirectory=backend recon mcp
```

**Codex** (`~/.codex/config.toml`):

```toml
[mcp_servers.recon]
command = "uvx"
args = ["--from", "git+https://github.com/RidhinSamuel/Recon_MCP#subdirectory=backend", "recon", "mcp"]
```

**Cursor** (`~/.cursor/mcp.json`), **Claude Desktop** (Settings → Developer → Edit Config), **VS Code**, or any other MCP client:

```json
{
  "mcpServers": {
    "recon": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/RidhinSamuel/Recon_MCP#subdirectory=backend", "recon", "mcp"]
    }
  }
}
```

- **Team project rules (optional):** turn them on per repository, not at install time, so they never apply to someone's other work. For Claude Code, the team commits `.claude/settings.json` with `{ "env": { "RECON_PROJECT": "billing-service" } }` in its own repo; Recon, including the plugin's server, picks it up there. In other tools, the AI passes `project` when it calls `recon_consult`.
- **Make other tools call Recon:** the plugin does this for Claude Code. Elsewhere, add this to `CLAUDE.md`, `AGENTS.md`, `.cursor/rules` or your custom instructions: *"Before you help with any release, deploy, merge to main or production change, call recon_consult and show its reply as-is."*
- **See your checks:** `uvx --from git+https://github.com/RidhinSamuel/Recon_MCP#subdirectory=backend recon ui` opens the activity log and the connect guide.

| Setting | Default | Purpose |
|---|---|---|
| `RECON_PROJECT` | none | Adds that project's rules |
| `RECON_NOW` | real clock | Pins Recon's clock (ISO 8601), for example to demo a Friday |
| `RECON_LLM` | `claude` | `off` forces code-only mode |
| `RECON_MODEL` | `claude-opus-5-5` | Model for Recon's own LLM calls |
| `RECON_DB` | `~/.recon/recon.db` | The check log, kept outside the install folder |
| `RECON_POLICY_DIR` | the policies bundled with the package | Point it at a company-managed copy of the policy store |

## Develop and test

```powershell
cd backend
uv sync
uv run pytest                          # 66 offline tests
uv run pytest -m live                  # 2 tests against the real model
uv run recon validate                  # check the policy store
$env:RECON_NOW = "2026-12-04T15:00"    # pin Recon's clock to a Friday
uv run recon ask "I have a billing fix ready. How do I release on a Friday?" --user maya --project billing-service
uv run recon reply <check-id> "Rollback is reverting the PR; I'll ask on-call."
uv run recon ui                        # activity log and connect guide
```

- **The UI:**
  - `cd ui`, then `npm install` and `npm run dev`. It serves on port 5173 and proxies `/api` to port 8790.
  - `npm run build` writes the UI into `backend/recon/ui/`, which ships inside the package. Rebuild and commit it after UI changes.
- **The plugin from this checkout, without installing:** `claude --plugin-dir .`, or check it with `claude plugin validate .`.
- **The demo workspace:** `demo/maya-workspace` runs Recon from this checkout (`claude --mcp-config .mcp.json`), with the clock pinned to a Friday and the `billing-service` project rules.
- **Add or change a policy:**
  1. Copy a file in `backend/recon/northwind/policies/` (or `projects/<project>/`).
  2. Edit its YAML block.
  3. Run `uv run recon validate`.
  4. Restart the MCP server.

  For every field, using your own company's policies, and where to set `RECON_POLICY_DIR` in each tool, see [policies.md](policies.md).

## Project layout

| Path | What it is |
|---|---|
| `.claude-plugin/` | Claude Code marketplace (`northwind`) and the `recon` plugin manifest: MCP server and reminder hook |
| `skills/recon/` | The skill that tells Claude when to consult Recon |
| `backend/recon/policy.py` | Policy store: loading, scopes, validation, conflicts, system prompts |
| `backend/recon/frame.py` | Action frame, keyword reader, text signals (injection, claims) |
| `backend/recon/engine.py` | Rule engine and verdicts |
| `backend/recon/llm.py` | Recon's locked-down LLM call through `claude -p` |
| `backend/recon/reply.py` | Prompt layout, output check, the message built by code |
| `backend/recon/pipeline.py` | `consult` and `follow_up`, including code-only mode |
| `backend/recon/mcp_server.py` | MCP server: tools, resources, instructions |
| `backend/recon/api.py`, `cli.py`, `store.py`, `config.py` | HTTP API, command line, SQLite check log, settings |
| `backend/recon/northwind/` | The policy store, bundled with the package (`policies/`, `projects/`, `system/`) |
| `backend/recon/ui/` | The built UI, bundled with the package |
| `backend/tests/` | Offline and live tests |
| `ui/` | UI source: React 19, Vite, Tailwind 4, beUI components, Zustand, TanStack Query |
| `demo/` | Demo workspace and recorded transcript |
