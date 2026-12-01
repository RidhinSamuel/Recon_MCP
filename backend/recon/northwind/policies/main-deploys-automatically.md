---
id: main-deploys-automatically
title: Merging to main is a release
owner: platform-team
last_reviewed: 2026-11-10
effective_from: 2024-01-01
applies_to:
  actions: [merge_to_main]
effect: nudge
policy: "Merging to main deploys to production automatically through CI."
why: "A merge to main is a release, so it follows every release rule."
compliant_path: "Treat the merge as the release: check the release rules before you press merge."
questions:
  - "Are you ready for this to be live in production a few minutes after you merge?"
---

# How deploys work

Merging to `main` deploys to production automatically through CI. There is no separate "release" button: the merge **is** the release.
