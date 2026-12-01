---
id: friday-release-signoff
title: Friday releases need on-call sign-off
owner: platform-team
last_reviewed: 2026-11-10
effective_from: 2025-03-01
applies_to:
  actions: [release, deploy, merge_to_main]
when:
  days: [fri]
effect: warn
requires: [on_call_signoff]
policy: "Releases on a Friday need sign-off from whoever is on call before they ship."
why: "Weekend cover is thin. A Friday release that breaks can stay broken until Monday, which is what happened to billing in March 2025."
compliant_path: "Post the change, its risk and your rollback plan in #oncall-platform and wait for the on-call engineer to sign off. If you can't get sign-off, ship on Monday."
questions:
  - "Have you asked the on-call engineer for sign-off yet?"
  - "Which customers or services break if this goes wrong over the weekend?"
  - "How would you roll this back, and how long would that take?"
---

# Friday releases

Releases on a Friday need sign-off from whoever is on call before they ship.

Weekend cover is thin. In March 2025 a billing fix went out unchecked on a Friday afternoon, and invoices were wrong until Monday morning. Since then, the on-call engineer signs off every Friday release.

How to get sign-off:

1. Post in `#oncall-platform`: what the change is, what could break, and how you would roll it back.
2. Wait for the on-call engineer to reply "signed off".
3. If you can't get sign-off, ship on Monday. That is always an acceptable answer.

On-call engineers can always say no to a Friday release.
