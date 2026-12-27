---
title: Choose how long an app must be unused
labels: medium, code
---

An app may sleep after 10 minutes without use (`UNUSED` in `src/rules.rs`). Some people want 5, others an hour.

## Done when

- [ ] The menu offers 5, 10, 30 and 60 minutes, and shows which one is on.
- [ ] The choice survives a restart.
- [ ] `--unused` still wins over the saved choice.
