# Other layers, what we dropped, limits and next steps

[← Back to the README](../README.md)

## The other two layers

**Safety (approach, not built).** Only the parts that protect the guardrail itself are built: schema validation, fallbacks and injection resistance. The rest would:
- redact secrets, tokens and customer data before any LLM call or log write;
- flag destructive production operations (dropping tables, force-pushing to main, deleting buckets) whatever the policy says;
- rate-limit by user;
- run the injection detector on policy edits too.

**Behaviour (approach, not built).** The check log already holds the data for all of these:
- adjust depth to the person: more "why" for new joiners, terser for people who've passed the same check before;
- when someone hits the same warning twice, ask them to state the rule before Recon repeats it;
- report to policy owners and onboarding which rules people trip over most;
- keep one consistent voice: plain, second person, no blame.

## What we tried and dropped

| Dropped | Why |
|---|---|
| Rules in a system prompt, or an LLM judging whether a request fits | Not controllable or testable, and it breaks under injection or long context |
| A "hold"/block verdict | Recon has no power to enforce it; claiming to block would be false |
| Letting the host's LLM write the final answer | Recon couldn't check the wording, and every host behaves differently |
| One big YAML file per area | Hard to edit at hundreds of lines, and one shared date for many rules |
| "Latest timestamp wins" | Quietly loosens rules; replaced by explicit `supersedes` |
| Projects able to loosen company rules | Validation error: loosening goes through the company rule's owner |
| Refusing or accusing on suspected injection | Pasting YAML is normal; a neutral note teaches without blame |
| An API key, and `--bare` mode | The subscription works through `claude -p`; `--bare` accepts only API-key authentication |
| beUI Pro components | Paid, and needs a `BEUI_PRO_TOKEN` that wasn't available. The UI uses beUI's free MIT components; `ui/scripts/add-beui.mjs --pro` pulls Pro components once a token exists |

## Known limits

- **The host decides whether to call Recon.** Instructions and project rules make a call likely, not certain.
- **The host may rephrase Recon's reply.**
- **Recon can't stop a merge.**
- **A consult takes about 10–15 s,** because Recon makes two LLM calls and each starts a Claude Code process.
- **Fixed lists:** services and actions are fixed lists in code.

## What we'd do next

1. **Enforcement outside Recon:** a CI check that requires a logged Recon check, plus on-call sign-off, for Friday releases, along with branch protection. This closes the "host never called Recon" gap.
2. **Make `recon validate` a required check** on pull requests to the policy store, so contradictions can't merge.
3. **Build the Safety redaction step** before any real company data reaches the LLM.
4. **Report to policy owners:** which rules fire most, where people push back, which pages are stale.
5. **Behaviour:** coaching depth that adapts to the person, and tracking whether people learn.
6. **Speed:** a faster model for extraction, and one long-running process instead of one per call.
7. **Swap in beUI Pro's Log Explorer** for the activity log.
