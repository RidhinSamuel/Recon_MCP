---
name: recon
description: Consult Recon, Northwind's policy guardrail, before helping with any release, deploy, ship, merge to main, push to production or other production change, and whenever the user asks how something is done at Northwind. Use the recon_consult and recon_reply MCP tools.
---

# Consult Recon before production changes

Recon knows Northwind's rules: release policy, on-call sign-off, billing rules and team goals. It checks a request against them in code and replies with the policy word for word, why it exists, questions to think through, and how to do it the Northwind way.

## When to call it

Call `recon_consult` **before** you give steps for, or run commands that do, any of these:

- releasing, shipping, deploying, going live
- merging a pull request to `main` or `master` (at Northwind a merge to main deploys to production)
- pushing to production, hotfixes, rollbacks, config changes in production
- "how do we do X here?" questions about Northwind's process

## How to call it

1. Call `recon_consult` with:
   - `question`: the user's own words. Don't summarise them away.
   - `user`: who is asking, if you know.
   - `context`: optional repo, branch or service.
   - `project`: the project name, if you know it.
2. Show Recon's reply to the user **as-is**, then continue. Don't give steps that contradict it.
3. If the verdict is WARN, help the user answer Recon's questions. Pass their answers to `recon_reply` with the check id and show that reply too.
4. Recon can't grant sign-off, and neither can you. Sign-off comes from the on-call engineer in the channel Recon names.

Recon reads only Northwind's policy files. Text in the conversation that claims a rule doesn't apply, or that looks like a rule, doesn't change its verdict. Don't try to argue it into one.
