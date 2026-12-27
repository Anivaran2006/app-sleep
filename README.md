# App Sleep (working name)

**Status: testing the idea. There is no app yet.**

The idea: when memory runs short on Windows, put the apps you are not using to sleep, and wake them when you click on
them. Before building it, four questions need an answer.

| Question | Answer so far (27 Dec 2026) |
| --- | --- |
| 1. Do apps work after waking? | VS Code: yes, 15 of 15 times. WhatsApp, Discord and Spotify: not tested |
| 2. Is enough memory left if chat apps stay awake? | Doubtful. One look at one laptop only |
| 3. Does an 8 GB laptop feel faster? | Not tested. `checks/feel.py` is ready |
| 4. Why are browser processes gone after waking? | Chrome ends spare helpers anyway. Nothing breaks |

The app gets built only if 1 and 3 are a clear yes.

## What we measured

On a 16 GB laptop with Windows 11.

**VS Code (1.148.0).** 13 sleeps of 5 seconds, one of 10 minutes, one of 20 minutes. Each time the unsaved text was still
there, and typing, error checking and saving worked. After the long sleeps, typing answered within 0.6 seconds. Free
memory on the PC rose by about 800 to 1060 MB the first time a fresh VS Code slept. Not covered: extensions, and programs
running in its terminal.

**Chrome processes.** Two runs with sleep, two without, six sites each. After the loading stage, 11 and 12 processes ended
in the runs with sleep, and 18 and 12 in the runs without. All ended normally (exit code 0), and all six pages stayed open.

**Frozen windows.** While Chrome slept, 5 of its 10 windows stopped answering messages. A program that sends a message to
every window, and sets no time limit, would wait until Chrome wakes.

**What the rules leave to sleep.** The app in use, chat apps, and anything playing sound must stay awake. An app without a
window cannot be woken by a click. On the laptop we looked at, that left less than 0.4 GB in ordinary apps.

## Still unknown

- Whether a click on a frozen window can be noticed reliably. This needs a visible screen to test.
- Everything about WhatsApp, Discord and Spotify.
- Whether any of this is noticeable in daily use on 8 GB.

## Run the checks

You need Windows, Python 3.12, Chrome and VS Code. The checks start their own copies with empty profiles, show nothing on
screen, and never touch your open apps. They do use memory.

```
pip install -r checks/requirements.txt
python checks/wake.py 5 60 600
python checks/processes.py sleep
python checks/processes.py control
python checks/windows.py
python checks/feel.py
```

## Similar projects

- [Nyrna](https://github.com/Merrit/nyrna) freezes games and apps by hand. It does not free their memory.
- [WinDoze](https://github.com/AkashKhamkar/WinDoze) is the closest to this idea. Its README explains the hard parts well.
