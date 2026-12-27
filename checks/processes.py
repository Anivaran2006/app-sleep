"""Why are some browser processes gone after waking?

  python checks/processes.py sleep     open six sites, sleep 10 s, wake, watch 10 s
  python checks/processes.py control   the same without the sleep

Prints every process that ended, what it was for, and when.
"""
import collections
import ctypes as C
import json
import os
import shutil
import sys
import tempfile
import time
import urllib.request

import psutil

from hidden import App, k
from page import targets, until

SITES = ("https://www.youtube.com https://github.com/microsoft/vscode https://www.bbc.com "
         "https://www.reddit.com https://excalidraw.com https://www.amazon.in").split()
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def role(pid):
    try:
        args = psutil.Process(pid).cmdline()
    except psutil.Error:
        return "ended before we could look"
    found = [a.split("=", 1)[1].replace(".mojom", "") for a in args if a.startswith(("--type=", "--utility-sub-type="))]
    return found[-1] if found else "main"


def main(sleep, port):
    profile = tempfile.mkdtemp(prefix="appsleep_")
    seen, log = {}, []

    def watch(app, seconds, step):
        end = time.time() + seconds
        while time.time() < end:
            for p in app.pids():
                if p not in seen:
                    seen[p] = [k.OpenProcess(0x1000, False, p), role(p)]
            for p, (h, what) in list(seen.items()):
                code = C.c_ulong()
                if h and k.GetExitCodeProcess(h, C.byref(code)) and code.value != 259:
                    log.append((step, what, code.value))
                    k.CloseHandle(h)
                    seen[p][0] = None
            time.sleep(0.25)

    try:
        with App([CHROME, "--headless=new", "--mute-audio", f"--remote-debugging-port={port}",
                  "--user-data-dir=" + profile, "--no-first-run", SITES[0]]) as app:
            until(lambda: targets(port), 30)
            for s in SITES[1:]:
                urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/json/new?{s}", method="PUT"), timeout=20).read()
            watch(app, 12, "1 loading")
            start = len(app.pids())
            if sleep:
                app.sleep()
                watch(app, 10, "2 asleep")
                app.wake()
            else:
                watch(app, 10, "2 waiting, not asleep")
            watch(app, 10, "3 after")
            print(json.dumps({"slept": sleep, "before": start, "after": len(app.pids()), "pages": len(targets(port)),
                              "ended": [f"{n}x {s}: {w} (exit code {c})" for (s, w, c), n in sorted(collections.Counter(log).items())]},
                             indent=1))
    finally:
        time.sleep(1)
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv[1] == "sleep", int(os.environ.get("CHECK_PORT", 9391)))
