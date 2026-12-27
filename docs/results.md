# What we measured

27 December 2026, on a 16 GB laptop with Windows 11. All apps were throwaway copies with empty profiles, kept off the
screen.

## Before building: four questions

| Question | Answer |
| --- | --- |
| Do apps work after waking? | VS Code, Chrome and Edge: yes. Others: not tested |
| Is enough memory left if chat apps stay awake? | It depends on what you have open. See below |
| Does an 8 GB laptop feel faster? | **Not tested** |
| Why are some browser processes gone after waking? | Chrome ends spare helpers anyway. Nothing breaks |

## The finished program

`python checks/app.py` minimizes the app, waits until it sleeps, opens it again, then checks unsaved text, typing, saving or
loading a site. At the end it kills App Sleep and checks that everything wakes.

| App | Slept for | In RAM before and after | Woke in |
| --- | --- | --- | --- |
| VS Code 1.148.0 | 5 s, three times | 1780 -> 250 to 283 MB | 0.06 to 0.08 s |
| VS Code 1.148.0 | 20 min | 1780 -> 287 MB | 0.09 s |
| Chrome 159 | 5 to 10 s, nine times | about 750 to 880 -> 265 to 309 MB | 0.04 to 0.09 s |
| Chrome 159 | 10 min | 741 -> 269 MB | 0.10 s |
| Edge 159 | 5 s, twice | about 980 -> 305 MB | 0.04 s |
| Edge 159 | 10 min | 980 -> 281 MB | 0.07 s |

**One Chrome round of ten did not pass.** It woke and kept its text, but opening a new site got no answer for a minute. We
do not know why. That check let Chrome sleep again after only 20 seconds, so it may have fallen asleep while loading. With
60 seconds, six of six rounds passed. In a separate check without App Sleep's timer, 19 of 19 sites loaded right after
waking, as fast as in a Chrome that never slept.

"In RAM" counts memory that several processes share more than once, so both numbers are a little high.

App Sleep itself used 2.4 MB of memory and about 0.3% of one processor core.

## Freezing whole apps was a bad idea

| Chrome with 7 windows | Windows that stopped answering |
| --- | --- |
| Everything frozen | 7 |
| Only the helpers frozen | 0 |

A program that sends a message to every window would wait for the silent ones. So the process with the window stays awake.
This costs some memory: a frozen VS Code gave back 800 to 1060 MB of free memory on the PC, with only its helpers frozen
about 550 MB. Two runs for the first, one for the second.

## Browser processes

Two runs with sleep, two without, six sites each. After the loading stage, 13 and 12 processes ended in the runs with
sleep, and 18 and 12 in the runs without. All ended normally, and all six pages stayed open.

## The rules

| Rule | How it was checked |
| --- | --- |
| Downloading | Chrome at 100 KB/s for a minute, allowed to sleep after 30 seconds: it stayed awake |
| Sound | A silent sound file was noticed while it played, and no longer after |
| On screen | A window on top counted as on screen, a covered one did not |
| Runs another program | A Chrome that had started another program stayed awake |

## Not checked

- Whether anyone notices a difference on 8 GB. This matters most.
- A real mouse click on the taskbar, Alt+Tab, and the menu itself. The checks open windows with a command.
- Extensions, signed-in accounts, and sleep longer than 20 minutes.
- How much ordinary people would win back. On the one laptop we looked at, the biggest apps were in use or had to stay
  awake, which left about 0.6 GB in small tools.
