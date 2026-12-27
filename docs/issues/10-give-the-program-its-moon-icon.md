---
title: Give the program its moon icon
labels: easy, good first issue, code
---

`app-sleep.exe` has the plain Windows icon in File Explorer. It should show the moon.

## What to do

1. Make `icons/moon.ico` from `icons/moon.png`, with a few sizes up to 256.
2. Put it into the program with a build script. The `embed-resource` crate can do this.

## Done when

- [ ] File Explorer and Task Manager show the moon.
- [ ] `cargo test` and `cargo clippy --all-targets -- -D warnings` pass.
