"""版本、更新及运行日志。"""

import platform
import tkinter as tk
import webbrowser

from core.countdown_core import APP_NAME, APP_NAME_EN, __version__
from core.update import GITHUB_RELEASES_PAGE
from ui.app_dialogs import show_error, show_log_viewer
from ui.design.themed import themed_frame
from ui.settings.layout import divider, option_row
from ui.settings.system_tab import build_ignored_row
from ui.window_chrome_dialog import action_button


def build_about_section(app, parent, c, refreshers):
    from services.updater import open_update_from_ui, run_update_check
    from ui.settings.shell import show_settings_toast

    win = app._settings_window

    def copy_version():
        text = (f"{APP_NAME} ({APP_NAME_EN})\n版本 {__version__}\n"
                f"平台 {platform.system()} {platform.release()} {platform.machine()}\n"
                f"Python {platform.python_version()}")
        try:
            win.clipboard_clear()
            win.clipboard_append(text)
            show_settings_toast(app, "版本信息已复制到剪贴板")
        except tk.TclError as exc:
            show_error(app, f"复制失败：{exc}", parent=win)

    def open_log():
        try:
            show_log_viewer(app, parent=win)
        except (tk.TclError, OSError, RuntimeError) as exc:
            show_error(app, f"无法打开运行日志：{exc}", parent=win)

    info = themed_frame(parent, app, padx=18, pady=10)
    info.pack(fill="x", pady=(0, 10))
    row, _ = option_row(info, app, APP_NAME, f"{__version__}      /      {platform.system()}",
                        role="card")
    action_button(row, app, "复制版本", copy_version).pack(side="right")
    row, status = option_row(parent, app, "软件更新", "尚未检查")

    def check():
        run_update_check(app, manual=True, status_cb=set_status)

    def set_status(message, kind="info"):
        if not win.winfo_exists():
            return
        role = {"ok": "success", "update": "accent_glow", "error": "error"}.get(kind, "text_dim")
        status.config(text=message, fg=app.COLORS[role])
        if kind == "update":
            button.config(text="查看更新", command=lambda: open_update_from_ui(app))
        else:
            button.config(text="检查更新", command=check)

    button = action_button(row, app, "检查更新", check)
    button.pack(side="right")

    def refresh():
        pending = getattr(app, "_pending_update_result", None)
        if pending and pending.has_update:
            set_status(f"发现新版本 v{pending.latest_version}", "update")
        elif button["text"] == "查看更新" or status["text"] == "尚未检查":
            day = app._last_update_check[:10]
            set_status(f"上次检查：{day}" if day else "尚未检查")

    refreshers.append(refresh)
    refresh()
    divider(parent, c)
    build_ignored_row(app, parent, refreshers)
    divider(parent, c)
    row, _ = option_row(parent, app, "运行日志", "查看最近的运行记录和错误信息")
    action_button(row, app, "查看日志", open_log).pack(side="right")
    action_button(parent, app, "GitHub 发布页",
                  lambda: webbrowser.open(GITHUB_RELEASES_PAGE)).pack(anchor="e", pady=6)
