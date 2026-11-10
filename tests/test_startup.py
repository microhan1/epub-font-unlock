"""The picture the exe shows while it unpacks (PyInstaller --splash) must go
away once the window is up, and never hide an error.

PyInstaller injects a `pyi_splash` module into the frozen program; from source
it does not exist. A stand-in is put in sys.modules here, so the tests see when
and how often launch() closes it.
"""
from __future__ import annotations

import gc
import os
import shutil
import sys
import tempfile
import tkinter as tk
import types
import unittest

import fixtures  # noqa: E402,F401  (inserts the repo root on sys.path)

import gui  # noqa: E402
import i18n  # noqa: E402

try:
    _probe = tk.Tk()
    _probe.destroy()
    HAS_DISPLAY = True
except Exception:  # pragma: no cover - headless machine
    HAS_DISPLAY = False


class FakeSplash:
    def __init__(self, fail: bool = False) -> None:
        self.closes: list[dict] = []
        self.fail = fail
        self.observer = None  # called at close time, its result is kept with the call

    def install(self, case: unittest.TestCase) -> "FakeSplash":
        mod = types.ModuleType("pyi_splash")
        mod.close = self.close  # type: ignore[attr-defined]
        previous = sys.modules.get("pyi_splash")
        sys.modules["pyi_splash"] = mod

        def restore() -> None:
            if previous is None:
                sys.modules.pop("pyi_splash", None)
            else:
                sys.modules["pyi_splash"] = previous

        case.addCleanup(restore)
        return self

    def close(self) -> None:
        self.closes.append(self.observer() if self.observer else {})
        if self.fail:
            raise RuntimeError("splash already gone")


class CloseSplashTest(unittest.TestCase):
    def test_silent_without_pyinstaller(self) -> None:
        sys.modules.pop("pyi_splash", None)
        gui.close_splash()  # must not raise

    def test_swallows_a_failing_close(self) -> None:
        splash = FakeSplash(fail=True).install(self)
        gui.close_splash()
        self.assertEqual(len(splash.closes), 1)


@unittest.skipUnless(HAS_DISPLAY, "no display")
class LaunchTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.mkdtemp(prefix="efu_startup_")
        self.addCleanup(shutil.rmtree, self.dir, True)
        original = i18n.SETTINGS_PATH
        i18n.SETTINGS_PATH = os.path.join(self.dir, "settings.json")
        self.addCleanup(setattr, i18n, "SETTINGS_PATH", original)
        self.events: list[str] = []
        self.apps: list[gui.App] = []

        real_init = gui.App.__init__

        def init(app, *args, **kwargs):
            real_init(app, *args, **kwargs)
            self.apps.append(app)
            self.events.append("created")

        self.addCleanup(setattr, gui.App, "__init__", real_init)
        gui.App.__init__ = init  # type: ignore[method-assign]
        self.addCleanup(setattr, gui.App, "mainloop", gui.App.mainloop)
        gui.App.mainloop = lambda app: self.events.append("mainloop")  # type: ignore[method-assign]

    def tearDown(self) -> None:
        for app in self.apps:
            for name in ("var_font", "var_size", "var_line", "var_margin",
                         "var_remove_files", "var_lang"):
                setattr(app, name, None)
            app._texts.clear()
            try:
                for ident in app.root.tk.splitlist(app.root.tk.call("after", "info")):
                    app.root.after_cancel(ident)
                app.root.destroy()
            except tk.TclError:
                pass
        gc.collect()

    def test_closes_the_picture_once_after_the_window_is_drawn(self) -> None:
        splash = FakeSplash().install(self)
        splash.observer = lambda: {
            "events": list(self.events),
            "mapped": bool(self.apps and self.apps[0].root.winfo_ismapped()),
        }
        gui.launch(None)
        self.assertEqual(len(splash.closes), 1)
        self.assertEqual(splash.closes[0]["events"], ["created"])  # before the main loop
        self.assertTrue(splash.closes[0]["mapped"], "the window was not on screen yet")
        self.assertEqual(self.events, ["created", "mainloop"])

    def test_closes_the_picture_when_the_window_cannot_be_made(self) -> None:
        splash = FakeSplash().install(self)

        def broken(app, *args, **kwargs):
            raise RuntimeError("no window today")

        gui.App.__init__ = broken  # type: ignore[method-assign]
        with self.assertRaises(RuntimeError):
            gui.launch(None)
        self.assertEqual(len(splash.closes), 1)
        self.assertEqual(self.events, [])

    def test_from_source_there_is_nothing_to_close(self) -> None:
        sys.modules.pop("pyi_splash", None)
        gui.launch(None)
        self.assertEqual(self.events, ["created", "mainloop"])


if __name__ == "__main__":
    unittest.main()
