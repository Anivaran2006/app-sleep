---
title: Say how many apps are asleep when you point at the moon
labels: easy, good first issue, code
---

Pointing at the moon shows only "App Sleep". It could say "2 apps asleep".

## Where

- `add_icon` in `src/main.rs` sets the text once. `notify` shows how to change the icon later.
- `Engine` in `src/engine.rs` knows what is asleep.

## Done when

- [ ] The text is right after an app falls asleep, wakes, or closes.
- [ ] The icon is not updated when nothing changed.
