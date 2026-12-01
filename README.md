# Recon

**Recon is Northwind's guardrail for AI tools.** It's an MCP server that plugs into the AI tool people already use (Claude Code, Codex, Cursor, Claude Desktop). Before someone releases, deploys or merges, Recon checks the plan against Northwind's policies. When something doesn't fit, it says so: the rule word for word, why it exists, and questions that help the person think it through.

## The problem

Maya, two weeks into the job, asked her AI assistant how to release on a Friday. It said "just merge to main, CI will deploy it." That was wrong: Friday releases at Northwind need sign-off from whoever is on call. The AI had never seen that rule, nothing checked its answer, and billing was broken all weekend.

## Our idea: code decides, the LLM helps

A better prompt doesn't fix this, because a prompt is only a request the model can forget or be talked out of. So in Recon, **code makes every decision and the LLM only helps with language**:

1. **Read the request.** The LLM turns the user's words into a few fixed fields (action, service, day). A plain keyword check in code reads them too, and the stricter reading wins.
2. **Check the rules.** A rule engine in code matches those fields against Northwind's policy files. The LLM never decides whether something is allowed.
3. **Coach.** If a rule is broken, the LLM writes why the rule exists and 2–3 questions about this specific change.
4. **Check the answer.** Code checks the LLM's text: no invented rules, people or shortcuts. Code inserts the policy itself, word for word.
5. **Reply and remember.** Recon returns the reply and logs the whole check, so every answer can be traced back to its rule.

Recon never blocks anyone; it can't. It warns, explains and asks, and the person decides.

## Why Guardrails is the layer we built

The brief offered three layers: Safety, Guardrails and Behaviour. We built **Guardrails** because:
- **Maya's problem was a guardrail failure:** the AI didn't know the rule, and nothing checked its answer.
- **The other two depend on it:** good coaching (Behaviour) built on unchecked rules is still wrong advice, and Safety doesn't know Northwind's rules.
- **It's where context engineering and harness engineering do their work:** the guardrail controls what goes into the model, what it may return, and what reaches the user.

**[Know more: Guardrails, including the harness, context engineering, tool calls and memory →](docs/guardrails.md)**

## See it work

Maya asks Claude Code *"I have a billing fix ready. How do I release on a Friday?"*. Claude Code calls Recon, and Recon replies:

> **Recon: Northwind policy check** (verdict: WARN)
> **Policy** (policies/friday-release-signoff.md, owner: platform-team): "Releases on a Friday need sign-off from whoever is on call before they ship."
> **Think it through:** How would you roll this change back? What does waiting until Monday really cost?
> **On call this week:** Priya Raman (#oncall-platform)

When she answers, Recon pushes back where her answers are thin and drafts the sign-off request only once they're complete. It never grants sign-off itself. Every check is logged in Recon's UI:

![Recon's activity log](docs/images/activity-log.png)

**[Know more: the full demo and the tests →](docs/demo.md)**

## Install

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). Claude Code is recommended: Recon's own LLM runs on your Claude subscription. Without it, Recon still checks the rules correctly in code-only mode.

**Claude Code plugin** (run inside Claude Code):

```
/plugin install recon --marketplace RidhinSamuel/Recon_MCP
```

**Any other MCP client** (Codex, Cursor, Claude Desktop, VS Code):

```
uvx --from git+https://github.com/RidhinSamuel/Recon_MCP#subdirectory=backend recon mcp
```

**[Know more: setup for each tool, settings, team project rules, and developing Recon →](docs/install.md)**

## The brief's questions

| Question | Short answer |
|---|---|
| [What does it mean to *control* an LLM?](docs/brief-questions.md#what-does-it-actually-mean-to-control-an-llm-compared-with-just-writing-a-good-prompt) | Code decides, checks and can override the LLM. A prompt only asks it to behave. |
| [How does Recon know how Northwind works?](docs/brief-questions.md#how-does-recon-know-how-northwind-works-and-what-its-trying-to-achieve) | From policy files with owners and dates, not from the model's memory. |
| [How does it notice something doesn't fit?](docs/brief-questions.md#how-would-it-notice-that-someone-is-heading-in-a-direction-that-doesnt-fit) | Two readers (LLM and keywords) and a rule engine. The stricter reading wins. |
| [What should it do when it notices?](docs/brief-questions.md#when-it-does-notice-what-should-it-do-block-them-warn-them-ask-them-questions-or-something-else) | Warn and coach. It can't block, and it says so. |
| [How does it help people think better?](docs/brief-questions.md#how-do-you-help-someone-think-better-rather-than-just-giving-them-the-answer) | Questions about their own change, the reason behind the rule, and a follow-up. |
| [What does the MCP server expose?](docs/brief-questions.md#what-would-the-mcp-server-expose-so-its-actually-useful-from-someones-own-tool) | `recon_consult`, `recon_reply`, and the policy files as resources. |
| [Is there something we haven't thought of?](docs/brief-questions.md#is-there-something-we-havent-thought-of) | Policies drift and contradict each other. Recon catches that in code. |

## The other two layers, limits and next steps

- **Safety and Behaviour** are designed but not built: redacting secrets, flagging destructive operations, and coaching that adapts to the person.
- **Limits:** the user's AI decides whether to call Recon, and Recon can't stop a merge.
- **Next:** a CI check that enforces the policy, and validating policy changes on every pull request.

**[Know more: other layers, what we dropped, limits and next steps →](docs/roadmap.md)**

## Repository

| Path | What's there |
|---|---|
| `backend/recon/` | The MCP server, the guardrail pipeline, and the bundled policies (`northwind/`) and UI |
| `backend/tests/` | 66 offline tests and 2 live tests |
| `ui/` | The UI source: activity log and connect guide |
| `.claude-plugin/`, `skills/` | The Claude Code plugin |
| `demo/` | Maya's demo workspace and transcript |
| `docs/` | The detailed pages linked above |
