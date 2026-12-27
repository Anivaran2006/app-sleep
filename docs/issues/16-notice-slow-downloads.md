---
title: Notice slow downloads
labels: hard, code
---

We call an app busy when its network helper moves more than 60 KB per second. A slower download is missed, and an app could fall asleep in the middle of it.

## What to do

Find a better sign that something is downloading. It has to work without administrator rights. Post your idea here before you write code.

## Done when

- [ ] A download at 10 KB/s keeps Chrome awake.
- [ ] Chrome with a few quiet sites open can still sleep.
- [ ] A script in `checks/` shows both.
