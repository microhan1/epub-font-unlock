"""Starts the built exe and times how long the splash picture and the window take
to appear (2026-11-10, splash-screen work).

    python tests/measure_startup.py <exe> [runs=3] [--shot picture.png]

- The exe is copied to a temporary folder first: it writes settings.json next to
  itself, and the developer's own copy must not change. TEMP goes there too, so
  a _MEI* folder left by the forced exit is removed with the folder.
- No request reaches the update server: HTTP_PROXY/HTTPS_PROXY point at a dead
  proxy (127.0.0.1:9). Global rule section 8.
- Only windows of the processes this exe started are counted; a copy the user
  has open is ignored.
- A visible top-level window without a title bar (WS_CAPTION) is the splash
  picture; one with a title bar whose title starts with "EPUB" is the program
  window (all four languages start the title that way).
- Taskbar buttons: visible, unowned windows without WS_EX_TOOLWINDOW.
"""
from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes

sys.stdout.reconfigure(encoding="utf-8")
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
user32.SetProcessDPIAware()

GWL_STYLE, GWL_EXSTYLE = -16, -20
WS_CAPTION, WS_EX_TOOLWINDOW = 0x00C00000, 0x00000080
GW_OWNER = 4
user32.GetWindowLongW.restype = ctypes.c_long
user32.GetWindow.restype = wintypes.HWND
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE

DEAD_PROXY = "http://127.0.0.1:9"


class PE(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260)]


def offline_env(base: dict) -> dict:
    env = dict(base)
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
        env[key] = DEAD_PROXY
    for key in ("NO_PROXY", "no_proxy"):
        env.pop(key, None)
    return env


def family(root_pid: int) -> set[int]:
    """root_pid and every descendant (the onefile exe starts a child process)."""
    snap = kernel32.CreateToolhelp32Snapshot(2, 0)
    pe = PE()
    pe.dwSize = ctypes.sizeof(PE)
    parents = {}
    ok = kernel32.Process32FirstW(snap, ctypes.byref(pe))
    while ok:
        parents[pe.th32ProcessID] = pe.th32ParentProcessID
        ok = kernel32.Process32NextW(snap, ctypes.byref(pe))
    kernel32.CloseHandle(snap)
    found = {root_pid}
    grew = True
    while grew:
        grew = False
        for pid, parent in parents.items():
            if parent in found and pid not in found:
                found.add(pid)
                grew = True
    return found


def windows_of(pids: set[int]) -> list[dict]:
    out: list[dict] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids:
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            style = user32.GetWindowLongW(hwnd, GWL_STYLE)
            ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            r = wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            out.append(dict(hwnd=hwnd, title=buf.value, pid=pid.value,
                            caption=(style & WS_CAPTION) == WS_CAPTION,
                            taskbar=not (ex & WS_EX_TOOLWINDOW) and not user32.GetWindow(hwnd, GW_OWNER),
                            size=(r.right - r.left, r.bottom - r.top)))
        return True

    user32.EnumWindows(cb, 0)
    return out


def shot(hwnd, path: str) -> None:
    """What is really on screen. The splash is not DPI-aware, so PrintWindow
    would miss the scaling; grab the screen area instead."""
    from PIL import ImageGrab

    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    ImageGrab.grab((r.left, r.top, r.right, r.bottom), all_screens=True).save(path)


def measure(exe: str, shot_path: str | None = None, limit: float = 60.0) -> dict:
    root = tempfile.mkdtemp(prefix="efu_measure_")
    tmp = os.path.join(root, "tmp")
    os.makedirs(tmp)
    local_exe = os.path.join(root, os.path.basename(exe))
    shutil.copy2(exe, local_exe)
    env = offline_env(dict(os.environ, TEMP=tmp, TMP=tmp))
    res: dict = dict(splash=None, window=None, splash_gone=None, tasks_max=0, tasks_after=None,
                     leftover=None, mei=0, settings_beside=None)
    t0 = time.perf_counter()
    proc = subprocess.Popen([local_exe], env=env, cwd=root)
    try:
        pids = family(proc.pid)
        last_family = 0.0
        settled = None
        while time.perf_counter() - t0 < limit:
            now = time.perf_counter() - t0
            if now - last_family > 0.1:
                pids = family(proc.pid)
                last_family = now
            ws = windows_of(pids)
            plain = [w for w in ws if not w["caption"]]
            main = [w for w in ws if w["caption"] and w["title"].startswith("EPUB")]
            res["tasks_max"] = max(res["tasks_max"], sum(w["taskbar"] for w in ws))
            if plain and res["splash"] is None:
                res["splash"] = now
                time.sleep(0.15)  # the splash is created at a default size and resized right after
                res["splash_info"] = next((w for w in windows_of(pids) if not w["caption"]), plain[0])
                if shot_path:
                    shot(res["splash_info"]["hwnd"], shot_path)
            if main and res["window"] is None:
                res["window"] = now
                settled = now
            if res["window"] is not None and not plain and res["splash_gone"] is None:
                res["splash_gone"] = now
            if settled is not None and now - settled > 1.5:  # the state 1.5 s after the window came up
                res["tasks_after"] = sum(w["taskbar"] for w in ws)
                res["leftover"] = len(plain)
                break
            time.sleep(0.01)
        res["mei"] = len([d for d in os.listdir(tmp) if d.startswith("_MEI")])
        res["settings_beside"] = os.path.exists(os.path.join(root, "settings.json"))
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        time.sleep(1.0)
        shutil.rmtree(root, ignore_errors=True)  # the _MEI* left by the forced exit is inside here
    return res


def fmt(v) -> str:
    return f"{v:.2f}" if isinstance(v, float) else "-"


def main() -> None:
    args = list(sys.argv[1:])
    shot_path = None
    if "--shot" in args:
        i = args.index("--shot")
        shot_path = args[i + 1]
        del args[i:i + 2]
    exe = args[0]
    n = int(args[1]) if len(args) > 1 else 3
    print(f"{exe}  ({os.path.getsize(exe) / 1024 / 1024:.1f}MB)")
    print("run | splash(s) | window(s) | splash gone(s) | taskbar max | taskbar after | splash left | _MEI")
    rows = []
    for k in range(1, n + 1):
        r = measure(exe, shot_path if k == 1 else None)
        rows.append(r)
        print(f"{k} | {fmt(r['splash'])} | {fmt(r['window'])} | {fmt(r['splash_gone'])} | {r['tasks_max']} | "
              f"{r['tasks_after']} | {r['leftover']} | {r['mei']}", flush=True)
        if r.get("splash_info"):
            print("   splash window:", {k2: r["splash_info"][k2] for k2 in ("title", "taskbar", "size")}, flush=True)
    win = [r["window"] for r in rows if r["window"]]
    spl = [r["splash"] for r in rows if r["splash"]]
    if win:
        print(f"average: window {sum(win) / len(win):.2f}s" + (f" · splash {sum(spl) / len(spl):.2f}s" if spl else ""))


if __name__ == "__main__":
    main()
