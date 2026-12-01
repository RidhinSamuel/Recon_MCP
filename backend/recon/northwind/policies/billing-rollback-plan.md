---
id: billing-rollback-plan
title: Billing changes need a written rollback plan
owner: platform-team
last_reviewed: 2026-11-10
effective_from: 2025-04-01
applies_to:
  actions: [release, deploy, merge_to_main]
  services: [billing]
effect: warn
requires: [rollback_plan]
policy: "Any change to billing needs a written rollback plan in the pull request before it ships."
why: "Billing errors reach customers' invoices directly, and fixing a bad charge costs far more than reverting a deploy."
compliant_path: "Add a 'Rollback' section to the pull request saying exactly how to revert and how you will check invoices afterwards."
questions:
  - "What is your rollback plan, and is it written in the pull request?"
  - "How will you know within an hour that invoices are still correct?"
---

# Billing changes

Any change to billing needs a written rollback plan in the pull request before it ships.

Billing errors reach customers' invoices directly. The rollback section should say exactly how to revert the change, and how you will check invoices afterwards.
