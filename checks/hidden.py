"""Start apps where nobody sees them, freeze them, wake them.

Apps run in their own window station, which is never shown: no window appears, no keyboard focus moves, and window
messages cannot cross to real programs. A second desktop alone is not enough, because "a setting changed" messages
reach every desktop and would wait for the frozen windows.
They live in a job object that Windows kills when this script ends, so a crash cannot leave a frozen app behind.
Only processes started here are ever touched.
"""
import ctypes as C
import ctypes.wintypes as W
import os
import subprocess

k = C.WinDLL("kernel32", use_last_error=True)
u = C.WinDLL("user32", use_last_error=True)
nt = C.WinDLL("ntdll")
ps = C.WinDLL("psapi", use_last_error=True)

BELOW_NORMAL, SUSPENDED, NEW_CONSOLE_NONE = 0x4000, 0x4, 0x08000000
UNICODE_ENV = 0x400


class STARTUPINFO(C.Structure):
    _fields_ = [("cb", W.DWORD), ("r", W.LPWSTR), ("desktop", W.LPWSTR), ("title", W.LPWSTR)] + [
        (n, W.DWORD) for n in "x y xs ys xc yc fill flags".split()
    ] + [("show", W.WORD), ("cb2", W.WORD), ("r2", C.c_void_p), ("i", W.HANDLE), ("o", W.HANDLE), ("e", W.HANDLE)]


class PROCINFO(C.Structure):
    _fields_ = [("process", W.HANDLE), ("thread", W.HANDLE), ("pid", W.DWORD), ("tid", W.DWORD)]


class LIMITS(C.Structure):
    _fields_ = [("a", C.c_int64), ("b", C.c_int64), ("flags", W.DWORD), ("min", C.c_size_t), ("max", C.c_size_t),
                ("n", W.DWORD), ("aff", C.c_size_t), ("prio", W.DWORD), ("sched", W.DWORD),
                ("io", C.c_uint64 * 6), ("mem", C.c_size_t * 4)]


class PIDS(C.Structure):
    _fields_ = [("assigned", W.DWORD), ("count", W.DWORD), ("pids", C.c_size_t * 1024)]


for fn, res, args in (
    (u.CreateDesktopW, W.HANDLE, [W.LPCWSTR, C.c_void_p, C.c_void_p, W.DWORD, W.DWORD, C.c_void_p]),
    (u.CreateWindowStationW, W.HANDLE, [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p]),
    (u.SetProcessWindowStation, W.BOOL, [W.HANDLE]),
    (u.GetUserObjectInformationW, W.BOOL, [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.c_void_p]),
    (u.SetThreadDesktop, W.BOOL, [W.HANDLE]),
    (k.CreateJobObjectW, W.HANDLE, [C.c_void_p, W.LPCWSTR]),
    (k.SetInformationJobObject, W.BOOL, [W.HANDLE, C.c_int, C.c_void_p, W.DWORD]),
    (k.QueryInformationJobObject, W.BOOL, [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.c_void_p]),
    (k.AssignProcessToJobObject, W.BOOL, [W.HANDLE, W.HANDLE]),
    (k.TerminateJobObject, W.BOOL, [W.HANDLE, W.UINT]),
    (k.CreateProcessW, W.BOOL, [W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p, W.BOOL, W.DWORD, C.c_void_p,
                               W.LPCWSTR, C.c_void_p, C.c_void_p]),
    (k.OpenProcess, W.HANDLE, [W.DWORD, W.BOOL, W.DWORD]),
    (k.GetExitCodeProcess, W.BOOL, [W.HANDLE, C.c_void_p]),
    (k.ResumeThread, W.DWORD, [W.HANDLE]),
    (k.CloseHandle, W.BOOL, [W.HANDLE]),
    (nt.NtCreateProcessStateChange, C.c_long, [C.c_void_p, W.DWORD, C.c_void_p, W.HANDLE, C.c_uint64]),
    (nt.NtChangeProcessState, C.c_long, [W.HANDLE, W.HANDLE, C.c_int, C.c_void_p, C.c_size_t, C.c_uint64]),
    (ps.EmptyWorkingSet, W.BOOL, [W.HANDLE]),
):
    fn.restype, fn.argtypes = res, args


def ok(value):
    if not value:
        raise C.WinError(C.get_last_error())
    return value


_desk = _name = None


def desktop():
    """Move this script into a private window station and return its desktop."""
    global _desk, _name
    if not _desk:
        station = ok(u.CreateWindowStationW(None, 0, 0x37F, None))
        name = C.create_unicode_buffer(256)
        ok(u.GetUserObjectInformationW(station, 2, name, C.sizeof(name), None))
        if name.value.lower() == "winsta0":
            raise RuntimeError("got the real window station, stopping")
        ok(u.SetProcessWindowStation(station))
        _desk = ok(u.CreateDesktopW("checks", None, None, 0, 0x10000000, None))
        _name = name.value + "\\checks"
    return _desk


ENUM = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
u.EnumDesktopWindows.argtypes = [W.HANDLE, ENUM, W.LPARAM]
u.EnumChildWindows.argtypes = [W.HWND, ENUM, W.LPARAM]
u.GetWindowThreadProcessId.argtypes = [W.HWND, C.c_void_p]


def windows():
    """Every window on the private desktop, with the process that owns it."""
    found = {}

    def add(h, _):
        pid = W.DWORD()
        u.GetWindowThreadProcessId(h, C.byref(pid))
        found[h] = pid.value
        return True

    u.EnumDesktopWindows(desktop(), ENUM(add), 0)
    for h in list(found):
        u.EnumChildWindows(h, ENUM(add), 0)
    return found


def freeze(pid):
    """Suspend a process. Windows wakes it again when the returned handle closes, even if this script crashes."""
    process, state = k.OpenProcess(0x1F0FFF, False, pid), W.HANDLE()
    if not process:
        return None
    done = (nt.NtCreateProcessStateChange(C.byref(state), 0x02000000, None, process, 0) == 0
            and nt.NtChangeProcessState(state, process, 0, None, 0, 0) == 0)
    if done:
        ps.EmptyWorkingSet(process)
    elif state:
        k.CloseHandle(state)
    k.CloseHandle(process)
    return state if done else None


class App:
    """One app and everything it starts."""

    def __init__(self, args):
        desktop()
        self.job = ok(k.CreateJobObjectW(None, None))
        lim = LIMITS(flags=0x2000)  # kill everything in the job when its last handle closes
        ok(k.SetInformationJobObject(self.job, 9, C.byref(lim), C.sizeof(lim)))
        si, pi = STARTUPINFO(desktop=_name), PROCINFO()
        si.cb = C.sizeof(si)
        env = {n: v for n, v in os.environ.items() if not n.upper().startswith(("ELECTRON_", "VSCODE_", "CHROME_"))}
        block = C.create_unicode_buffer("\0".join(f"{n}={v}" for n, v in env.items()) + "\0\0")
        cmd = C.create_unicode_buffer(subprocess.list2cmdline(args))
        ok(k.CreateProcessW(None, cmd, None, None, False, BELOW_NORMAL | SUSPENDED | NEW_CONSOLE_NONE | UNICODE_ENV,
                            block, None, C.byref(si), C.byref(pi)))
        try:
            ok(k.AssignProcessToJobObject(self.job, pi.process))
        except OSError:
            k.TerminateProcess(pi.process, 1)
            raise
        k.ResumeThread(pi.thread)
        k.CloseHandle(pi.thread)
        k.CloseHandle(pi.process)
        self.asleep = {}

    def pids(self):
        info = PIDS()
        ok(k.QueryInformationJobObject(self.job, 3, C.byref(info), C.sizeof(info), None))
        return list(info.pids[: info.count])

    def sleep(self, helpers_only=True):
        """Freeze it, looking again until no new process appeared. Processes that own a window stay awake by default."""
        keep = set(windows().values()) if helpers_only else set()
        while new := [p for p in self.pids() if p not in self.asleep and p not in keep]:
            for p in new:
                self.asleep[p] = freeze(p)

    def wake(self):
        for state in filter(None, self.asleep.values()):
            k.CloseHandle(state)
        self.asleep = {}

    def close(self):
        self.wake()
        k.TerminateJobObject(self.job, 0)
        k.CloseHandle(self.job)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
