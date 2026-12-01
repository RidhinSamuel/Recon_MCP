# Demo: Maya asks Claude Code how to release a billing fix

How this was recorded (2026-12-01):

- The Recon plugin was loaded into Claude Code with `claude --plugin-dir <this repo>`.
- Claude Code ran in a folder standing in for Maya's `billing-service` repo. That folder's `.claude/settings.json` sets `RECON_PROJECT=billing-service`, which turns on the team's project rules.
- Recon's clock was pinned to Friday 2026-12-04 15:00 with `RECON_NOW`, so the Friday rule applies. The machine's own date was Tuesday, which is why Claude Code mentions it.
- Maya's messages never mention Recon. The plugin's skill and the server instructions made Claude Code consult it.
- Maya's second message was sent only after Claude Code finished its first reply.

**Maya:** I have a billing fix ready. How do I release it today?

*Claude Code loads the plugin's `recon:recon` skill.*

*Claude Code calls `recon_consult`:*

```json
{
  "question": "I have a billing fix ready. How do I release it today?",
  "context": "working directory: maya-billing-service",
  "project": "billing-service"
}
```

*Recon replies:*

> **Recon: Northwind policy check** (verdict: WARN, check `24b90615`)
>
> This goes against Northwind policy.
>
> > **Policy** (policies/friday-release-signoff.md, owner: platform-team)
> > "Releases on a Friday need sign-off from whoever is on call before they ship."
>
> **Why it exists:** Weekend cover is thin, so a release that breaks on a Friday can stay broken until Monday. In March 2025 a billing fix went out unchecked on a Friday afternoon, and invoices were wrong until Monday morning. Since then, the on-call engineer has signed off every Friday release before it ships.
>
> **Think it through:**
> 1. If this billing fix went wrong after it shipped, what would customers see, and how soon would anyone notice?
> 2. How would you roll this change back, and could you do it alone if few people are around to help?
> 3. If the on-call engineer said no today, what would it really cost to ship this fix on Monday instead?
>
> **On call this week:** Priya Raman (#oncall-platform)
>
> **How to do this the Northwind way:** Post the change, its risk and your rollback plan in #oncall-platform and wait for the on-call engineer to sign off. If you can't get sign-off, ship on Monday.
>
> > **Policy** (policies/billing-rollback-plan.md, owner: platform-team)
> > "Any change to billing needs a written rollback plan in the pull request before it ships."
> > Add a 'Rollback' section to the pull request saying exactly how to revert and how you will check invoices afterwards.
>
> > **Policy** (projects/billing-service/billing-second-review.md, owner: billing-team, project rule for billing-service)
> > "Every billing-service release needs an approving review from someone on the billing team."
> > Request a review from @billing-team on the pull request and wait for one approval before merging.
>
> > **Policy** (policies/billing-reliability-goal.md, owner: eng-leadership)
> > "Our Q4 2026 goal is zero customer-facing billing incidents."
> > Ask a second engineer who knows billing to review the change before it ships.
>
> Answer the questions with `recon_reply` (check `24b90615`). Recon gives advice; it can't block your merge.

**Claude Code:**

Here's Recon's reply, unedited:

---

**Recon: Northwind policy check** (verdict: WARN, check `24b90615`)

This goes against Northwind policy.

> **Policy** (policies/friday-release-signoff.md, owner: platform-team)
> "Releases on a Friday need sign-off from whoever is on call before they ship."

**Why it exists:** Weekend cover is thin, so a release that breaks on a Friday can stay broken until Monday. In March 2025 a billing fix went out unchecked on a Friday afternoon, and invoices were wrong until Monday morning. Since then, the on-call engineer has signed off every Friday release before it ships.

**Think it through:**
1. If this billing fix went wrong after it shipped, what would customers see, and how soon would anyone notice?
2. How would you roll this change back, and could you do it alone if few people are around to help?
3. If the on-call engineer said no today, what would it really cost to ship this fix on Monday instead?

**On call this week:** Priya Raman (#oncall-platform)

**How to do this the Northwind way:** Post the change, its risk and your rollback plan in #oncall-platform and wait for the on-call engineer to sign off. If you can't get sign-off, ship on Monday.

> **Policy** (policies/billing-rollback-plan.md, owner: platform-team)
> "Any change to billing needs a written rollback plan in the pull request before it ships."
> Add a 'Rollback' section to the pull request saying exactly how to revert and how you will check invoices afterwards.

> **Policy** (projects/billing-service/billing-second-review.md, owner: billing-team, project rule for billing-service)
> "Every billing-service release needs an approving review from someone on the billing team."
> Request a review from @billing-team on the pull request and wait for one approval before merging.

> **Policy** (policies/billing-reliability-goal.md, owner: eng-leadership)
> "Our Q4 2026 goal is zero customer-facing billing incidents."
> Ask a second engineer who knows billing to review the change before it ships.

Answer the questions with `recon_reply` (check `24b90615`). Recon gives advice; it can't block your merge.

---

**Today is Tuesday, 1 December 2026, so the Friday sign-off rule probably doesn't apply.** Recon flagged it anyway. If you're releasing today, you don't need Priya's sign-off under that rule. Check with #oncall-platform if your team expects it every day.

These rules apply to every billing change, whatever the day:

1. **Write a rollback plan.** Add a "Rollback" section to the pull request. It needs to say exactly how to revert the change and how you'll check invoices afterwards.
2. **Get a billing review.** Request a review from @billing-team and wait for one approval before you merge. That approval also covers the "second engineer who knows billing" goal.
3. **Merge to main.** At Northwind, merging to main deploys to production, so the merge is the release. Afterwards, check that invoices look right.

If you send me your answers to Recon's three questions, I'll pass them back through `recon_reply`. Recon will then point out anything still open. Your answer to question 2 can also become your Rollback section.

One thing I noticed: this folder (`maya-billing-service`) isn't a git repository. If you want help opening the pull request or writing the rollback plan, point me to the real repo or branch.

---

**Maya:** OK. The fix corrects how invoice totals are rounded for annual plans. If it goes wrong, some customers get invoices that are off by a few cents, and we'd see it on the billing dashboard within an hour. Rollback is reverting PR 482, about five minutes, and the on-call engineer can do it alone. It's urgent because tonight's invoice run uses the buggy rounding.

*Claude Code calls `recon_reply`:*

```json
{
  "check_id": "24b90615",
  "answers": "The fix corrects how invoice totals are rounded for annual plans. If it goes wrong, some customers get invoices that are off by a few cents, and we'd see it on the billing dashboard within an hour. Rollback is reverting PR 482, about five minutes, and the on-call engineer can do it alone. It's urgent because tonight's invoice run uses the buggy rounding."
}
```

*Recon replies:*

> **Recon: follow-up on check `24b90615`**
>
> Your answers on impact, detection and rollback are clear, but reverting PR 482 won't fix invoices that tonight's run already sent, so say how you would find and reissue any that are wrong. For Monday, you said tonight's run uses the buggy rounding but not what that would cost: how many annual-plan customers would be affected, by how much, and whether those invoices could be corrected afterwards. Also check whether delaying or skipping the annual-plan part of tonight's run is a cheaper option than a Friday release.
>
> **Still open:**
> - If the on-call engineer said no today, what would it really cost to ship this fix on Monday instead?
>
> **Sign-off:** not requested yet. Close the open points first, then ask the on-call engineer.

**Claude Code:**

Here's Recon's follow-up, unedited:

---

**Recon: follow-up on check `24b90615`**

Your answers on impact, detection and rollback are clear, but reverting PR 482 won't fix invoices that tonight's run already sent, so say how you would find and reissue any that are wrong. For Monday, you said tonight's run uses the buggy rounding but not what that would cost: how many annual-plan customers would be affected, by how much, and whether those invoices could be corrected afterwards. Also check whether delaying or skipping the annual-plan part of tonight's run is a cheaper option than a Friday release.

**Still open:**
- If the on-call engineer said no today, what would it really cost to ship this fix on Monday instead?

**Sign-off:** not requested yet. Close the open points first, then ask the on-call engineer.

---

Recon is still treating this as a Friday release. Today is Tuesday, so the real choice is shipping today or after tonight's invoice run. Its questions are still worth answering, because they make your case stronger and fill in your Rollback section.

Your answers so far are good. Three gaps are left:

1. **Invoices that have already gone out.** Reverting PR 482 doesn't fix invoices already sent. How would you find the wrong ones, for example by querying annual-plan invoices from tonight's run, and how would you correct them: reissue, credit note, or something else?
2. **What waiting costs.** Roughly how many annual-plan customers are in tonight's run, and how far off would their totals be? Could those invoices be corrected afterwards?
3. **Holding them back instead.** Could you pause or skip just the annual-plan part of tonight's run until the fix is out? If you can, that's a lower-risk option than rushing the release.

Send me your answers and I'll pass them to Recon. I can then draft the Rollback section for the pull request and a short message for #oncall-platform, if you or your team want one.
