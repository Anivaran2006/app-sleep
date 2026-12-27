"""Does VS Code come back working after sleep?  python checks/wake.py 5 60 600

Each number is one sleep in seconds. 0 means: do every step but do not sleep, for comparison.
"""
import contextlib
import json
import os
import shutil
import sys
import tempfile
import time

import psutil

from hidden import App
from page import Page, targets, until

EXE = os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe")
PORT = int(os.environ.get("CHECK_PORT", 9381))
SETTINGS = {
    "update.mode": "none", "telemetry.telemetryLevel": "off", "workbench.startupEditor": "none",
    "security.workspace.trust.enabled": False, "extensions.autoCheckUpdates": False, "files.autoSave": "off",
    "chat.disableAIFeatures": True, "editor.autoClosingQuotes": "never",
}
TEXT = "[...document.querySelectorAll('.monaco-editor .view-line')].map(x => x.innerText).join('\\n').replace(/\\u00a0/g, ' ')"
ERRORS = "document.querySelectorAll('.monaco-editor .squiggly-error').length"
NOTICES = "[...document.querySelectorAll('.notification-list-item-message, .monaco-dialog-box')].map(x => x.innerText)"


def ram_mb(pids):
    total = 0
    for p in pids:
        try:
            total += psutil.Process(p).memory_info().rss
        except psutil.Error:
            pass
    return total / 2**20


def replace_all(page, text):
    page.key("a", "KeyA", 65, ctrl=True)
    page.type(text)


def check(page, file, i, seconds, app):
    bad, good = f'const n: number = "round {i}";', f"const n: number = {i};"
    replace_all(page, bad)
    until(lambda: page.js(TEXT) == bad and page.js(ERRORS), 30)
    before, ram = set(app.pids()), ram_mb(app.pids())
    asleep, ram_asleep, free = 0, None, psutil.virtual_memory().available
    if seconds:
        app.sleep()
        asleep = len(app.asleep)
        time.sleep(seconds)
        ram_asleep = ram_mb(before)
        free = psutil.virtual_memory().available - free
        start = time.time()
        app.wake()
    else:
        time.sleep(30)
        start = time.time()
    kept = page.js(TEXT) == bad
    reply = time.time() - start
    replace_all(page, good)
    until(lambda: page.js(TEXT) == good, 30)
    typed = time.time() - start
    until(lambda: not page.js(ERRORS), 60)
    checker = time.time() - start
    page.key("s", "KeyS", 83, ctrl=True)
    until(lambda: open(file).read().strip() == good, 30)
    time.sleep(5)
    after = set(app.pids())
    return {"asleep_s": seconds, "ok": kept, "ram_mb": round(ram), "ram_asleep_mb": ram_asleep and round(ram_asleep),
            "pc_free_change_mb": round(free / 2**20) if seconds else None,
            "reply_s": round(reply, 2), "typing_s": round(typed, 2), "error_checker_s": round(checker, 2),
            "asleep": asleep, "processes": len(before), "gone": len(before - after), "new": len(after - before), "notices": page.js(NOTICES)}


@contextlib.contextmanager
def vscode():
    """A fresh VS Code with one open file. Gives the app, its page and the file."""
    tmp = tempfile.mkdtemp(prefix="appsleep_")
    user = os.path.join(tmp, "user")
    os.makedirs(os.path.join(user, "User"))
    file = os.path.join(tmp, "work", "note.ts")
    os.makedirs(os.path.dirname(file))
    with open(file, "w") as f:
        f.write("const n: number = 0;")
    with open(os.path.join(user, "User", "settings.json"), "w") as f:
        json.dump(SETTINGS, f)
    try:
        with App([EXE, "--user-data-dir=" + user, "--extensions-dir=" + os.path.join(tmp, "ext"),
                  f"--remote-debugging-port={PORT}", "--disable-features=CalculateNativeWinOcclusion",
                  "--skip-welcome", os.path.dirname(file), file]) as app:
            page = Page(until(lambda: targets(PORT)[0], 60))
            until(lambda: "const n" in page.js(TEXT), 60)
            time.sleep(10)
            page.js("document.querySelector('.monaco-editor .native-edit-context, .monaco-editor textarea').focus()")
            yield app, page, file
    finally:
        time.sleep(1)
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    with vscode() as (app, page, file):
        for i, seconds in enumerate(map(float, sys.argv[1:]), 1):
            try:
                print(json.dumps(check(page, file, i, seconds, app)), flush=True)
            except Exception as e:
                app.wake()
                print(json.dumps({"asleep_s": seconds, "ok": False, "error": repr(e), "text": page.js(TEXT),
                                  "errors": page.js(ERRORS), "notices": page.js(NOTICES)}), flush=True)
