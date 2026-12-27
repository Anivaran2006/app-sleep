---
title: Check every way of switching to a sleeping app
labels: easy, good first issue, test on a PC, no code
---

A sleeping app should wake however you switch to it. Automatic checks cover opening a minimized window. A person has to try the rest.

## What to do

Put VS Code to sleep with **Test an app for 1 minute**, then wake it in each of these ways, once per test:

- its taskbar button
- the small preview above the taskbar button
- Alt+Tab
- the Start menu, by opening the app again
- opening one of its files in File Explorer
- a second screen or another virtual desktop

## Done when

- [ ] A comment here says for each way: did it wake, and about how long did it take?
