"""Talk to a Chrome or Electron window through its debugging port."""
import json
import time
import urllib.request

import websocket


def targets(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=10) as r:
        return [t for t in json.load(r) if t["type"] == "page"]


def until(what, seconds, step=0.25):
    end = time.time() + seconds
    while True:
        try:
            value = what()
            if value:
                return value
        except (OSError, websocket.WebSocketException, KeyError, IndexError):
            pass
        if time.time() > end:
            raise TimeoutError
        time.sleep(step)


class Page:
    def __init__(self, target, timeout=60):
        self.ws = websocket.create_connection(target["webSocketDebuggerUrl"], timeout=timeout, suppress_origin=True)
        self.n = 0

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == self.n:
                if "error" in m:
                    raise RuntimeError(m["error"])
                return m["result"]

    def js(self, code):
        return self.call("Runtime.evaluate", expression=code, returnByValue=True)["result"].get("value")

    def type(self, text):
        self.call("Input.insertText", text=text)

    def key(self, key, code, vk, ctrl=False):
        for kind in ("rawKeyDown", "keyUp"):
            self.call("Input.dispatchKeyEvent", type=kind, key=key, code=code, windowsVirtualKeyCode=vk,
                      modifiers=2 if ctrl else 0)
