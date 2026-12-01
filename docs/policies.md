# Policies: where they live, how to change them, and how they're stored

[← Back to the README](../README.md)

## Where the policies are

Recon reads its policies from **Markdown files with a YAML block at the top**. They ship inside the package:

```
backend/recon/northwind/
  policies/                          company-wide, one file per policy
    friday-release-signoff.md          Friday releases need on-call sign-off      (warn)
    billing-rollback-plan.md           billing changes need a rollback plan       (warn)
    main-deploys-automatically.md      merging to main is a release               (nudge)
    billing-reliability-goal.md        Q4 goal: zero billing incidents            (nudge)
    on-call.md                         on-call roster (info, no rule)
    ways-of-working.md                 goals and ways of working (info, no rule)
  projects/
    billing-service/
      billing-second-review.md         billing-team review, only for billing-service (warn)
  system/
    system.md                          Recon's own system prompts (extract, coach, assess)
```

People read the prose. Recon's rule engine reads the YAML. It's the same file, so there's one source of truth.

## What a policy file looks like

```yaml
---
id: friday-release-signoff            # must match the file name
title: Friday releases need on-call sign-off
owner: platform-team                  # who to ask, who approves changes
last_reviewed: 2026-11-10             # older than 180 days -> "stale" warning
effective_from: 2025-03-01            # the rule starts applying on this date
applies_to:
  actions: [release, deploy, merge_to_main]   # release, deploy, merge_to_main, rollback, config_change, other
  services: [billing]                         # optional: billing, web, api, auth, other
when:
  days: [fri]                                 # optional: mon .. sun
  change_types: [hotfix]                      # optional: hotfix, feature, config
effect: warn                          # allow | nudge | warn
requires: [on_call_signoff]           # what the person still needs
supersedes: []                        # ids this rule replaces (newer wins only through this)
exception_to: null                    # id of a rule this one narrows (must have conditions)
policy: "The exact sentence Recon quotes, word for word."
why: "Why the rule exists. Used when the LLM is off."
compliant_path: "How to do it the right way."
questions: ["Fallback question 1?", "Fallback question 2?"]
---

# Friday releases

Prose for people...
```

Leave out a condition (`services`, `days` and so on) and it matches everything. The values are fixed lists, defined in `backend/recon/vocab.py`.

## Add or change a policy

1. **Get the files.** Run `git clone https://github.com/RidhinSamuel/Recon_MCP`. The policies are in `backend/recon/northwind/`.
2. **Add a policy.** Copy any file in `policies/` and give it a new name; the file name must match its `id`. Edit the YAML block and the prose.
   - **A rule for one team only:** put it in `projects/<team-project>/` instead.
   - **Replacing an old rule:** add `supersedes: [old-id]`. A newer file never wins on its date alone.
   - **An exception:** add `exception_to: <id>`, plus the conditions it applies under.
3. **Validate.** From `backend/`, run `uv run recon validate`. It checks the folder in `RECON_POLICY_DIR` if that's set, otherwise the bundled one, and catches contradicting rules, broken `supersedes` and `exception_to` links, duplicate ids, exceptions without conditions, stale pages and missing system prompts.
4. **Point Recon at your copy.** Set `RECON_POLICY_DIR` to the folder (the one that holds `policies/`, `projects/` and `system/`), then restart the MCP server. In Claude Code, `/mcp` → reconnect.

| Your tool | Where to set `RECON_POLICY_DIR` |
|---|---|
| Claude Code (plugin or `claude mcp add`) | `"env": { "RECON_POLICY_DIR": "/path/to/northwind" }` in `~/.claude/settings.json` (all projects) or in a repo's `.claude/settings.json` (that repo only) |
| Codex | `env = { RECON_POLICY_DIR = "/path/to/northwind" }` under `[mcp_servers.recon]` in `~/.codex/config.toml` |
| Cursor, Claude Desktop, others | `"env": { "RECON_POLICY_DIR": "/path/to/northwind" }` in the server entry of the MCP config |

**To use your own company's rules:** copy the whole `northwind/` folder, including `system/`, replace the files in `policies/` with your rules, and point `RECON_POLICY_DIR` at it. Nothing else changes.

## How the policies are stored, and why

**This is a proof of concept, so the storage is deliberately simple.**

| What | Stored as | Why |
|---|---|---|
| **Policies** (the rules) | Markdown files with a YAML block, in git | Policies are written and reviewed by people. A file per policy gets an owner, dates and pull-request review, and anyone can read or diff it. YAML gives the rule engine exact fields to match, so the verdict is deterministic and testable. No database or server to run. |
| **Check log** (what Recon was asked and what it decided) | SQLite, at `~/.recon/recon.db` (set by `RECON_DB`) | Every check is one record: the question, how both readers understood it, the matched rules, the verdict, the coaching, the output check and the follow-ups. `recon_reply` reads it back (that's Recon's memory), and the UI shows it. SQLite is built into Python: one local file, nothing to install. |

SQLite never holds policies. Recon decides only from the YAML.

### At company scale: a vector database for context, rules still in code

With a few dozen rules, exact matching is all Recon needs. A real company also has hundreds of wiki pages, runbooks, decision records and incident write-ups. A next version would add a **vector database**: index those documents as embeddings, so Recon can do **semantic search** ("what do we know about invoice rounding?") and retrieve the most relevant passages as extra context.

The important design choice is the split of jobs:
- **Structured rules decide.** The verdict still comes from YAML rules matched by code. Similarity scores aren't a reliable way to decide whether a release is allowed, and they can't be unit-tested the same way.
- **The vector database explains.** Retrieved passages enrich the coaching, such as "here's what happened last time" or "here's the runbook". They're treated as data, never as instructions, and they pass through the same output check.
- **Git stays the source of truth.** The index is rebuilt from the reviewed files, so it can't drift from what owners approved.

The check log would also move from local SQLite to a shared database (for example Postgres), so policy owners can see across the team which rules fire and where people push back.
