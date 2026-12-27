---
title: Win back more memory from each app
labels: hard, code
---

Processes that own a window stay awake, because other programs would wait for a frozen window. In VS Code that includes the process for graphics, so some memory stays in use.

## What to do

Find out whether more can sleep without any window going silent. `checks/windows.py` counts silent windows. Post your findings here before you write code.

## Done when

- [ ] `docs/results.md` compares memory before and after.
- [ ] `checks/windows.py` still finds no silent window.
