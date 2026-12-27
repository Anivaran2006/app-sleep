"""What does a frozen window do to other programs?

Messages only the windows it started itself.
"""
import ctypes as C
import ctypes.wintypes as W
import shutil
import tempfile
import threading
import time

from hidden import App, desktop, ok, u, windows
from page import targets, until

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9395
u.SendMessageTimeoutW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM, W.UINT, W.UINT, C.c_void_p]
u.SendMessageTimeoutW.restype = C.c_size_t


def silent(hwnds):
    """Send WM_NULL to each window. A program that messages all windows waits for every one that stays silent."""
    answer = C.c_size_t()
    return sum(not u.SendMessageTimeoutW(h, 0, 0, 0, 0, 500, C.byref(answer)) for h in hwnds)


def run():
    ok(u.SetThreadDesktop(desktop()))
    profile = tempfile.mkdtemp(prefix="appsleep_")
    try:
        with App([CHROME, f"--remote-debugging-port={PORT}", "--user-data-dir=" + profile, "--no-first-run",
                  "--no-default-browser-check", "--mute-audio", "about:blank"]) as app:
            until(lambda: targets(PORT), 30)
            time.sleep(4)
            every = windows()
            print("windows:", len(every))
            print("awake, windows that do not answer:", silent(every))
            app.sleep()
            print(f"helpers asleep ({len(app.asleep)} of {len(app.pids())} processes), windows that do not answer:", silent(every))
            app.wake()
            app.sleep(helpers_only=False)
            print("everything asleep, windows that do not answer:", silent(every))
            app.wake()
            time.sleep(2)
            print("awake again, windows that do not answer:", silent(every))
    finally:
        time.sleep(1)
        shutil.rmtree(profile, ignore_errors=True)


# a thread can only move to another desktop before it owns a window, so use a fresh one
t = threading.Thread(target=run)
t.start()
t.join()
