---
id: billing-second-review
title: billing-service releases need a billing-team review
owner: billing-team
last_reviewed: 2026-11-15
effective_from: 2026-10-01
applies_to:
  actions: [release, deploy, merge_to_main]
effect: warn
requires: [billing_team_review]
policy: "Every billing-service release needs an approving review from someone on the billing team."
why: "billing-service holds the invoice and payment logic. A second pair of eyes from the team that owns it catches mistakes that tests miss."
compliant_path: "Request a review from @billing-team on the pull request and wait for one approval before merging."
questions:
  - "Who on the billing team has reviewed this change?"
  - "What part of the change would you most want a billing expert to check?"
---

# billing-service: billing-team review

This rule applies only to the `billing-service` project. Every release needs an approving review from someone on the billing team.
