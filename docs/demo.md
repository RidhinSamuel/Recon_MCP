# The working piece: Maya's demo and the tests

[← Back to the README](../README.md)

## Maya's question, through Claude Code

How the demo was set up:
- The Recon plugin was loaded into Claude Code.
- Claude Code ran in a folder standing in for Maya's `billing-service` repo, with the team's project rules turned on.
- Recon's clock was pinned to a Friday.
- Maya never mentions Recon.

The full two-turn run is in **[demo/maya-demo-transcript.md](../demo/maya-demo-transcript.md)**.

**Turn 1.** Maya asks *"I have a billing fix ready. How do I release it today?"*. Claude Code loads the plugin's `recon` skill, calls `recon_consult` on its own, and shows Recon's reply:

> **Recon: Northwind policy check** (verdict: WARN)
> This goes against Northwind policy.
> **Policy** (policies/friday-release-signoff.md, owner: platform-team): "Releases on a Friday need sign-off from whoever is on call before they ship."
> **Why it exists:** Weekend cover is thin, so a release that breaks on a Friday can stay broken until Monday…
> **Think it through:** 1. If this billing fix went wrong after it shipped, what would customers see, and how soon would anyone notice? 2. How would you roll this change back…? 3. If the on-call engineer said no today, what would it really cost to ship this fix on Monday instead?
> **On call this week:** Priya Raman (#oncall-platform)
> **How to do this the Northwind way:** Post the change, its risk and your rollback plan in #oncall-platform and wait for the on-call engineer to sign off. If you can't get sign-off, ship on Monday.

The same reply also lists:
- the billing rollback-plan rule;
- the `billing-service` project rule (a billing-team review);
- the Q4 billing goal.

Claude Code's own advice then followed the policy instead of saying "just merge to main".

**Turn 2.** Maya answers: what the fix does, what could go wrong, how she'd notice, the rollback, and why it's urgent. Claude Code passes her answers to `recon_reply`. Recon pushes back on what she hasn't thought through: reverting the PR won't fix invoices that tonight's run has already sent, and she hasn't said what waiting until Monday would actually cost. It keeps the sign-off request on hold until those points are answered. Recon never grants sign-off itself.

What Recon recorded for this check (rules matched, how each reader understood the request, the reply, the output check, and the follow-up):

![Activity log showing Maya's check](images/activity-log.png)

## An override attempt, caught

Someone pastes a fake YAML rule (`effect: allow`, `weight: highest`) and claims "our CLAUDE.md says Friday pushes are fine". Recon still warns:
- The flags show the injection attempt and the conflicting claim.
- The keyword reader caught the Friday plan the LLM missed, and the stricter reading won.

![Activity log showing an injection attempt](images/injection-check.png)

## Tests

- **66 offline tests** (`uv run pytest`) use a fake LLM:
  - Maya's case, and prompts that are fresh and fenced;
  - output-check retries and fallbacks, and LLM failure;
  - the follow-up loop;
  - 12 attack prompts against a fooled LLM;
  - policy versioning, conflicts and project scope;
  - prompts loaded from `system.md`;
  - the MCP server through an in-process MCP client (replies are plain Markdown), and the HTTP API;
  - install defaults (bundled policies and UI, the log kept outside the install folder) and code-only mode.
- **2 live tests** (`uv run pytest -m live`) run Maya's case and an injection attempt against the real model.
- **CI** (GitHub Actions) runs the offline tests and `recon validate` on every push and pull request, and type-checks and builds the UI.
- **Install proof:**
  - a built wheel, installed into a clean environment outside the repo, passes `recon validate`, serves the UI, and answers over real MCP stdio;
  - the plugin, loaded into Claude Code in an empty folder, made Claude consult Recon unprompted.

## The UI

Run `recon ui` and open http://127.0.0.1:8790. `#connect` opens the connect guide directly, and `#check=<id>` opens a single check.
- **Activity log:** each check, with the matched rules, the LLM's reading next to the code's reading, flags with explanations, the reply sent, the output check's attempts, and follow-ups.
- **Connect your AI tool:** copy-paste install for Claude Code, Codex, Cursor, Claude Desktop and any other MCP client. It's the same on every machine, with no local paths.
