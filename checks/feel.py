"""Does the app you are using get faster when the unused ones sleep?

  python checks/feel.py                on a real 8 GB laptop
  python checks/feel.py --take 3000    on a bigger one: hold 3000 MB so that memory runs short (slows the PC for minutes).
                                       Use about 1000 less than what Task Manager shows as available.

Unused apps: a separate Chrome with six sites. App in use: another separate Chrome with ten heavy tabs, which we switch
between for 20 seconds. Order is awake, asleep, asleep, awake, so that drift over time does not favour either side.
Nothing is shown on screen and your own apps are not touched, but they compete for the same memory.
"""
import argparse
import ctypes as C
import json
import shutil
import statistics
import tempfile
import time
import urllib.parse
import urllib.request

import psutil

from hidden import App, k, ok
from page import Page, targets, until

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
SITES = ("https://www.youtube.com https://github.com/microsoft/vscode https://www.bbc.com "
         "https://www.reddit.com https://excalidraw.com https://www.amazon.in").split()
# Every tab holds memory filled with random numbers (so Windows cannot squeeze it) and reads it all when shown.
HEAVY = """<title>tab</title><script>
const parts = [];
for (let i = 0; i < MB * 16; i++) parts.push(crypto.getRandomValues(new Uint8Array(65536)));
function use() { let s = 0; for (const p of parts) for (let i = 0; i < p.length; i += 4096) s += p[i]; return s }
</script>"""

k.VirtualAlloc.restype = C.c_void_p
k.VirtualAlloc.argtypes = [C.c_void_p, C.c_size_t, C.c_ulong, C.c_ulong]
k.VirtualLock.argtypes = [C.c_void_p, C.c_size_t]
k.SetProcessWorkingSetSize.argtypes = [C.c_void_p, C.c_size_t, C.c_size_t]
k.GetCurrentProcess.restype = C.c_void_p


def take(mb):
    """Lock memory so nothing else can use it. Windows gives it back when this script ends."""
    size = mb * 2**20
    ok(k.SetProcessWorkingSetSize(k.GetCurrentProcess(), size + 2**28, size + 2**29))
    ok(k.VirtualLock(ok(k.VirtualAlloc(None, size, 0x3000, 4)), size))


def chrome(port, profile, urls):
    app = App([CHROME, "--headless=new", "--mute-audio", f"--remote-debugging-port={port}",
               "--user-data-dir=" + profile, "--no-first-run", urls[0]])
    until(lambda: targets(port), 60)
    for url in urls[1:]:
        urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/json/new?{url}", method="PUT"),
                               timeout=60).read()
    return app


def switch(tabs, seconds):
    """Time from asking for a tab until it has read all its memory, in ms."""
    times, end = [], time.time() + seconds
    while time.time() < end:
        for tab in tabs:
            start = time.time()
            tab.js("use()")
            times.append((time.time() - start) * 1000)
    return times


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--take", type=int, default=0, help="MB to hold")
    a.add_argument("--tab", type=int, default=150, help="MB per heavy tab")
    a.add_argument("--seconds", type=int, default=20, help="length of one round")
    a = a.parse_args()
    profiles = [tempfile.mkdtemp(prefix="appsleep_") for _ in range(2)]
    apps = []
    try:
        if a.take:
            take(a.take)
        apps.append(chrome(9401, profiles[0], SITES))
        heavy = "data:text/html," + urllib.parse.quote(HEAVY.replace("MB", str(a.tab)))
        apps.append(chrome(9402, profiles[1], [heavy] * 10))
        unused = apps[0]
        tabs = [Page(t, timeout=120) for t in targets(9402)]
        for tab in tabs:
            until(lambda: tab.js("typeof use") == "function", 120)
        time.sleep(10)
        result = {"awake": [], "asleep": []}
        for mode in ("awake", "asleep", "asleep", "awake"):
            if mode == "asleep":
                unused.sleep()
            else:
                unused.wake()
            time.sleep(5)
            times = switch(tabs, a.seconds)
            result[mode] += times
            print(json.dumps({"unused_apps": mode, "switches": len(times), "middle_ms": round(statistics.median(times)),
                              "slowest_5%_ms": round(sorted(times)[int(len(times) * 0.95)]),
                              "pc_free_mb": psutil.virtual_memory().available >> 20}), flush=True)
        for mode, times in result.items():
            print(f"{mode}: middle {statistics.median(times):.0f} ms, "
                  f"slowest 5% {sorted(times)[int(len(times) * 0.95)]:.0f} ms over {len(times)} switches")
    finally:
        for app in apps:
            app.close()
        time.sleep(1)
        for p in profiles:
            shutil.rmtree(p, ignore_errors=True)


main()
