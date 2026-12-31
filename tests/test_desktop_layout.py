"""使用真实 Tk 控件验证主窗与 Mini，共享计时状态，不读写用户配置。"""

import sys
import tkinter as tk
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest

from count_down_tool import CountdownApp


@pytest.fixture(scope="module")
def desktop_app():
    """和实际应用一样，整组窗口测试共用一个 Tcl/Tk 解释器。"""
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        if "display" not in str(exc).lower():
            raise
        pytest.skip(str(exc))
    root.withdraw()
    with (pytest.MonkeyPatch.context() as mocks, patch("services.updater.schedule_startup_check"),
          patch("app.countdown.schedule_startup_shift")):
        for method in ("_load_config", "_save_config", "_init_tray_icon", "_start_show_request_poll",
                       "_center_window_later", "_startup_health_hints"):
            mocks.setattr(CountdownApp, method, lambda *args: None)
        app = CountdownApp(root)
        app._switch_to_full()
        root.deiconify()
        root.update()
        try:
            yield app
        finally:
            app._destroy_mini_window()
            root.destroy()


@pytest.fixture
def desktop(desktop_app):
    app = desktop_app
    app._switch_to_full()
    app._transparent_mode = False
    app._mini_style = "ring"
    app._mini_translucent = False
    app._apply_theme("slate_cyan")
    app.reset()
    app.master.update()
    return app


def test_custom_title_bar(desktop):
    app = desktop
    win = app.master
    assert win.overrideredirect()
    assert app._minimize_button.winfo_ismapped()
    if sys.platform == "win32":
        import ctypes

        user32 = ctypes.windll.user32
        hwnd = int(win.frame(), 16)
        assert user32.GetWindowLongW(hwnd, -20) & 0x40000  # WS_EX_APPWINDOW
        assert not user32.GetWindowLongW(hwnd, -16) & 0xC00000  # WS_CAPTION
        app._minimize_button.event_generate("<Button-1>")
        win.update()
        assert user32.IsIconic(hwnd)
        win.deiconify()
        win.update()
        assert not user32.IsIconic(hwnd)
    app._switch_to_mini()
    app._switch_to_full()
    win.update()
    assert win.overrideredirect() and win.winfo_ismapped()
    assert (win.winfo_width(), win.winfo_height()) == (424, 420)


def test_main_transitions(desktop, monkeypatch):
    app = desktop
    spin = app._time_spinboxes[0]
    assert spin.winfo_ismapped() and not app.countdown_label.winfo_ismapped()
    app.hour_var.set("23")
    spin.event_generate("<MouseWheel>", delta=120)
    assert app.hour_var.get() == "00"
    app.hour_var.set("29")
    assert app.btn_start.instate(["disabled"])
    app.hour_var.set("18")
    app.btn_start.invoke()
    app.master.update_idletasks()
    assert not spin.winfo_ismapped() and app.progress_canvas.winfo_ismapped()
    app.btn_start.invoke()
    app.master.update_idletasks()
    assert app._edit_target.winfo_ismapped() and not app.progress_canvas.winfo_ismapped()
    app.btn_start.invoke()
    monkeypatch.setattr(app._ctrl, "on_countdown_finished", lambda: None)
    app._ctrl.update_countdown(datetime.now() - timedelta(seconds=1))
    assert app.countdown_label["text"] == "00:00:00"
    assert app._progress_value == 1
    app.reset()
    app.master.update_idletasks()
    assert spin.winfo_ismapped()


def test_mini_layout(desktop):
    from ui.mini_window import apply_mini_content_scale

    app = desktop
    app._set_preset_time(0, 15, 0)
    app.toggle_countdown()
    frozen = (app.target_time, app._paused_remaining, app._preset_duration)
    app._apply_theme("light")
    assert frozen == (app.target_time, app._paused_remaining, app._preset_duration)
    app.toggle_countdown()
    app._transparent_mode = False
    app._switch_to_mini()
    app.master.update()
    app._mini_hover = False
    apply_mini_content_scale(app, 360, 94, force=True)
    canvas = app.mini_canvas
    assert canvas.find_withtag("target")
    assert canvas.itemcget("digits", "fill") == app.COLORS["text"]
    app.mini_window.event_generate("<Enter>")
    assert app.mini_btn_frame.winfo_manager()
    app._mini_toggle.invoke()
    assert app._state == "paused"
    app.mini_window.event_generate("<Leave>")
    apply_mini_content_scale(app, 236, 76)
    assert canvas.find_withtag("target")
    assert canvas.find_withtag("digits")
    app._toggle_transparent_mode()
    app.master.update()
    digits = app.mini_canvas
    assert digits.find_withtag("pause")
    for _ in range(2):
        digits.event_generate("<ButtonPress-1>", x=25, y=15)
        if app.mini_window is not None:
            digits.event_generate("<ButtonRelease-1>", x=25, y=15)
    assert not app._is_mini and app._state == "paused"


@pytest.mark.parametrize("style", ["ring", "capsule", "dashboard", "minimal"])
def test_mini_styles(desktop, style):
    from ui.mini_window import apply_mini_content_scale

    app = desktop
    app._mini_style = style
    app._set_preset_time(0, 3, 0)
    app._switch_to_mini()
    app.master.update()
    app._mini_hover = False
    for w, h in ((235, 52), (180, 48), (360, 94)):
        apply_mini_content_scale(app, w, h, force=True)
        canvas = app.mini_canvas
        assert canvas.itemcget("digits", "fill") == app.COLORS["warning"]
        for item in canvas.find_all():
            if canvas.type(item) == "text":
                left, top, right, bottom = canvas.bbox(item)
                # JetBrains Mono 的行框包含额外上下行距；数字按实际设定的像素字号检查。
                if "digits" in canvas.gettags(item):
                    px = abs(int(canvas.tk.splitlist(canvas.itemcget(item, "font"))[1]))
                    _, center = canvas.coords(item)
                    top, bottom = center - px / 2, center + px / 2
                assert 0 <= left < right <= w and 0 <= top < bottom <= h
        assert bool(canvas.find_withtag("clock")) == (style == "dashboard")
    app.toggle_countdown()
    assert canvas.find_withtag("pause")


def _children(parent):
    for child in parent.winfo_children():
        yield child
        yield from _children(child)


def test_settings_navigation(desktop):
    from ui.settings.shell import _show_settings_impl, close_settings

    app = desktop
    app._switch_to_mini()
    _show_settings_impl(app)
    win = app._settings_window
    try:
        assert win.overrideredirect()
        assert win._settings_tab == "system"
        assert list(win._settings_tab_btns) == [
            "system", "appearance", "shift", "sound", "mini", "about"
        ]
        for key in win._settings_tab_btns:
            win._settings_show_tab(key)
            win.update()
            assert win._settings_tab == key
            assert win._settings_tab_btns[key]["bg"] == app.COLORS["chip_active"]
        win._settings_show_tab("mini")
        win.update()
        for label in ("灵动胶囊", "半透明", "透明"):
            button = next(w for w in _children(win) if isinstance(w, tk.Button)
                          and w.winfo_ismapped() and w["text"] == label)
            button.invoke()
            win.update()
            if label == "半透明":
                assert .7 < app.mini_window.attributes("-alpha") < 1
        assert app._mini_style == "capsule"
        win.update()
        assert app._transparent_mode and win.winfo_viewable()
        app._apply_theme("light")
        win.update()
        assert win._settings_tab == "mini" and win.winfo_viewable()
    finally:
        close_settings(app)


def test_settings_mini_size(desktop):
    from ui.settings.shell import _show_settings_impl, close_settings

    app = desktop
    app._mini_size = (235, 52)
    app._mini_pos = (50, 60)
    _show_settings_impl(app)
    win = app._settings_window
    try:
        win._settings_show_tab("mini")
        win.update()
        buttons = {w["text"]: w for w in _children(win)
                   if isinstance(w, tk.Button) and w.winfo_ismapped()}
        buttons["标准"].invoke()
        assert app.resolved_mini_size() == app.default_mini_size()
        app._switch_to_mini()
        win.update()
        row = buttons["应用尺寸"].master
        fields = [w for w in row.winfo_children() if isinstance(w, tk.Entry)]
        for width in ("0", "abc", "320"):
            for entry, value in zip(fields, (width, "80"), strict=True):
                entry.delete(0, "end")
                entry.insert(0, value)
            buttons["应用尺寸"].invoke()
            win.update()
            if width != "320":
                assert app.resolved_mini_size() == app.default_mini_size()
        assert app.resolved_mini_size() == (320, 80)
        assert app.mini_window.geometry() == "320x80+50+60"
        assert app._mini_layout_scale == (320, 80)
        buttons["重置窗口"].invoke()
        win.update()
        assert tuple(int(e.get()) for e in fields) == app.default_mini_size()
    finally:
        close_settings(app)


def test_picker_validates_before_resuming(desktop):
    from ui.time_picker import show_time_picker

    app = desktop
    app._set_preset_time(0, 15, 0)
    app.toggle_countdown()
    original = app.target_time, app._paused_remaining
    win = show_time_picker(app)
    win.update()
    hour = next(w for w in _children(win) if isinstance(w, tk.Entry))

    def press(key):
        # Tk 将合成键盘事件投递给焦点控件，前一个窗口销毁后焦点可能尚未稳定。
        hour.focus_force()
        win.update()
        assert win.focus_get() == hour
        hour.event_generate(key)

    hour.delete(0, "end")
    hour.insert(0, "29")
    press("<Return>")
    win.update()
    assert win.winfo_exists() and app._state == "paused"
    assert (app.target_time, app._paused_remaining) == original
    hour.delete(0, "end")
    hour.insert(0, "23")
    press("<Up>")
    assert hour.get() == "00"
    press("<Return>")
    app.master.update()
    assert not win.winfo_exists() and app._state == "running"
    assert app.target_time.hour == 0 and app._paused_remaining is None


def test_update_cancel_freezes_progress(desktop):
    from ui.update_dialog import close_progress, show_update_progress, update_progress

    calls = []
    win = show_update_progress(desktop, "正在下载更新", allow_cancel=True,
                               on_cancel=lambda: calls.append(True))
    try:
        update_progress(win, 62, 100)
        win._progress_cancel()
        win._progress_cancel()
        update_progress(win, 80, 100)
        assert win.overrideredirect() and calls == [True]
        assert win._progress_pct["text"] == "62%"
        assert win.winfo_exists()
    finally:
        close_progress(win)
