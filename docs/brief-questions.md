# The brief's questions, answered

[← Back to the README](../README.md)

## What does it actually mean to *control* an LLM, compared with just writing a good prompt?

A prompt asks the model to behave. Control means code sits on both sides of the model and can override it:
- **Input:** narrow the model's job to filling a fixed schema.
- **Decision:** make the decision in code (the rule engine), never in the model.
- **Output:** insert the facts yourself, check what the model wrote, and retry or replace it.
- **Context:** decide exactly what context it sees.

The test is simple: if the model misbehaves, does the user still get the right rule? In Recon, yes. A fooled extraction is outvoted by the keyword reader, and rejected coaching is replaced by the page's own words. 12 attack prompts run against a deliberately fooled fake LLM, and every one still produces WARN with the policy quoted word for word.

## How does Recon know how Northwind works and what it's trying to achieve?

From a policy store, not from the model's memory. There's one Markdown file per policy, each with:
- an owner and dates;
- machine-readable conditions, and the exact policy sentence;
- why it exists, the compliant path, and fallback questions;
- prose for people.

Goals (the Q4 2026 target of zero customer-facing billing incidents) are rules with effect `nudge`, so they surface whenever billing is touched. Project folders add rules for one team. People read the same files the engine checks, so there's one source of truth.

## How would it notice that someone is heading in a direction that doesn't fit?

The user's AI tool calls `recon_consult` with their words. Two readers turn those words into an action frame: the LLM for varied phrasing, and keywords in code for reliability. The rule engine matches both against the active rules, using today's date from Recon's own clock, and keeps the stricter result. "How do I release on a Friday?", "ship the invoice fix" and "just merge it to main" all land on the same rule.

## When it does notice, what should it do? Block them, warn them, ask them questions, or something else?

Recon can't block: it has no power over git or CI, and pretending otherwise would be false. It **warns and coaches**:
- the policy, quoted word for word with its source and owner;
- why it exists;
- 2–3 questions about this specific change;
- who's on call;
- the way to do it that follows the rule ("post in #oncall-platform and wait for sign-off, or ship on Monday").

Real enforcement belongs outside Recon, in branch protection or a CI gate ([next steps](roadmap.md#what-wed-do-next)).

## How do you help someone think better rather than just giving them the answer?

- **Ask questions.** They make the person name the risk themselves: what breaks over the weekend, how they'd roll it back, what waiting until Monday really costs.
- **Cite the page every time,** so people learn where rules live.
- **Explain why the rule exists,** grounded in the incident that created it.
- **Follow up.** `recon_reply` reads their answers, pushes back where they're thin, and only drafts the sign-off request once the thinking is done. It never hands out approval.

We kept the compliant path in the first reply instead of holding it back. Withholding it only sends people to another tool.

## What would the MCP server expose, so it's actually useful from someone's own tool?

- **`recon_consult(question, user, context, project)`:** check a question or a plan and get the reply to show as-is.
- **`recon_reply(check_id, answers)`:** the follow-up loop.
- **Resources:** every policy file, read-only (`northwind://policies/<id>.md`, `northwind://projects/<project>/<id>.md`), so the user's AI can read the full text.
- **Server instructions:** when to call Recon.

`project` adds a team's rules (it can also be set once with `RECON_PROJECT`). It installs from the repo with no clone and no paths: a Claude Code plugin (MCP server, plus a skill and a reminder hook so Claude consults Recon at the right moments), or one `uvx` command for Codex, Cursor, Claude Desktop and any other MCP client. The UI's Connect tab shows each one.

## Is there something we haven't thought of?

**Policies drift and contradict.** Maya's incident came from a rule the AI never saw. The next one comes from **two rules that disagree**, or **an old rule the AI still sees**. An AI that reads policy pages follows whichever version it happens to read. "Use the newest" quietly loosens rules. An outdated page left in a long context still steers the answer.

Recon handles this in code:
- explicit `supersedes`, `exception_to` and `effective_from`;
- validation that catches contradictions;
- the stricter rule wins, and the conflict is flagged;
- pruning before anything reaches the LLM.

It's covered by tests.

Also worth knowing:
- **Calling Recon is optional for the host,** which is why enforcement belongs in CI.
- **The host may rephrase Recon's reply.** In the demo it showed it as-is.
- **Rules go stale:** pages carry review dates, and `recon validate` warns.
- **Conflicts and pushback are signals for the policy owners.**
- **Recon's own prompts and the policy files are attack surfaces too,** which is why both change only through review.
