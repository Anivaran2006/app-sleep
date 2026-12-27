---
title: Let people keep an app awake
labels: medium, code
---

Someone may want VS Code never to sleep, although its file says it may.

## What to do

1. Make each app in the menu clickable, to switch between "may sleep" and "keep awake".
2. Remember the choice in a small file in `%APPDATA%`.

## Done when

- [ ] An app that is asleep wakes at once when you choose "keep awake".
- [ ] The choice survives a restart. A damaged file does not stop the program, and nothing sleeps against the person's choice.
- [ ] The rule has a test in `src/rules.rs`.
