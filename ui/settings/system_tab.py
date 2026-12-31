# -*- coding: utf-8 -*-
"""常规设置及系统操作。"""

from __future__ import annotations

import logging
import os
import platform
import subprocess
import tkinter as tk

from services.autostart import is_autostart_enabled, set_autostart
from ui.app_dialogs import show_error
from ui.design.themed import themed_label
from ui.settings.layout import choices, divider, option_row, switch_row
from ui.window_chrome_dialog import action_button

logger = logging.getLogger("count_down_tool")


def open_path_in_file_manager(path: str) -> None:
    """用系统文件管理器打开目录或选中文件。"""
    target = os.path.abspath(path)
    system = platform.system()
    if system == "Windows":
        if os.path.isfile(target):
            subprocess.run(
                ["explorer", "/select,", target],
                check=False,
            )
        else:
            os.startfile(target)  # type: ignore[attr-defined]
    elif system == "Darwin":
        if os.path.isfile(target):
            subprocess.run(["open", "-R", target], check=False)
        else:
            subprocess.run(["open", target], check=False)
    else:
        folder = target if os.path.isdir(target) else os.path.dirname(target)
        subprocess.run(["xdg-open", folder or target], check=False)


def build_system_section(app, parent, c, refreshers) -> None:
    from core.countdown_core import (
        STARTUP_MODE_FULL,
        STARTUP_MODE_MINI,
        STARTUP_MODE_REMEMBER,
        normalize_startup_mode,
    )

    win = getattr(app, "_settings_window", None)
    themed_label(parent, app, "启动模式", bg_role="bg").pack(anchor="w")

    def set_mode(mode):
        app._startup_mode = normalize_startup_mode(mode)
        app._save_config()
        refresh_mode()

    refresh_mode = choices(parent, app, (
        (STARTUP_MODE_REMEMBER, "记住上次"), (STARTUP_MODE_FULL, "完整窗口"),
        (STARTUP_MODE_MINI, "Mini"),
    ), lambda: app._startup_mode, set_mode)
    refreshers.append(refresh_mode)
    divider(parent, c)

    is_win = platform.system() == "Windows"

    def _toggle_autostart():
        target = not is_autostart_enabled()
        ok = set_autostart(target)
        if not ok:
            show_error(
                app,
                "设置开机自启失败。\n请检查是否有权限写入启动文件夹。",
                parent=getattr(app, "_settings_window", None) or app.master,
            )
            app._autostart = is_autostart_enabled()
            _refresh()
            return
        app._autostart = target
        app._save_config()
        _refresh()
        try:
            from services.tray import refresh_tray_menu

            refresh_tray_menu(app)
        except (ImportError, AttributeError, RuntimeError, tk.TclError):
            pass

    def _toggle_check_update():
        app._check_update_on_start = not bool(
            getattr(app, "_check_update_on_start", True)
        )
        app._save_config()
        _refresh()
        try:
            from services.tray import refresh_tray_menu

            refresh_tray_menu(app)
        except (ImportError, AttributeError, RuntimeError, tk.TclError):
            pass

    switches = []
    if is_win:
        switches.append(switch_row(parent, app, "开机自启", "登录 Windows 后自动打开倒计时",
                                   lambda: app._autostart, _toggle_autostart))
    switches.append(switch_row(parent, app, "启动时检查更新", "有新版本时提示提醒",
                               lambda: app._check_update_on_start, _toggle_check_update))

    def _refresh():
        for refresh in switches:
            refresh()

    refreshers.append(_refresh)
    divider(parent, c)

    def _open_config_dir():
        from core.countdown_core import user_config_dir

        try:
            path = user_config_dir(create=True)
            open_path_in_file_manager(path)
        except (OSError, AttributeError, TypeError, ValueError, RuntimeError) as exc:
            logger.debug("打开配置目录失败", exc_info=True)
            show_error(
                app,
                f"无法打开配置目录。\n\n详情：{exc}",
                parent=win or app.master,
            )

    row, _ = option_row(parent, app, "配置与日志", "查看本机保存的设置和运行日志")
    action_button(row, app, "打开目录", _open_config_dir).pack(side="right")


def build_reset_mini_row(app, parent, on_reset):
    win = app._settings_window

    def _reset_mini_layout():
        from ui.mini_window import reset_mini_layout

        try:
            reset_mini_layout(app)
            on_reset()
            from ui.settings.shell import show_settings_toast

            if not show_settings_toast(app, "已恢复 Mini 默认位置与大小"):
                from ui.app_dialogs import show_info

                show_info(
                    app,
                    "已恢复 Mini 默认位置与大小。",
                    title="已重置",
                    parent=win or app.master,
                )
        except (tk.TclError, AttributeError, OSError, RuntimeError) as exc:
            logger.debug("重置 Mini 布局失败", exc_info=True)
            show_error(
                app,
                f"重置失败。\n\n详情：{exc}",
                parent=win or app.master,
            )

    row, _ = option_row(parent, app, "恢复默认位置和大小", "将 Mini 窗口移回屏幕右下角")
    action_button(row, app, "重置窗口", _reset_mini_layout).pack(side="right")


def build_ignored_row(app, parent, refreshers):
    win = app._settings_window
    row, ign_lbl = option_row(parent, app, "已忽略的版本", "未忽略任何版本")

    def _clear_ignored():
        app._ignored_update_version = ""
        app._save_config()
        try:
            from services.updater import set_pending_update

            # 清除忽略后角标仍依赖下次检查；仅清 pending 无效缓存
            pending = getattr(app, "_pending_update_result", None)
            if pending is not None:
                set_pending_update(app, pending)
            else:
                set_pending_update(app, None)
        except (ImportError, AttributeError, RuntimeError, TypeError):
            pass
        _refresh()
        from ui.settings.shell import show_settings_toast

        if not show_settings_toast(
            app, "已清除忽略版本，下次检查更新时将重新提示"
        ):
            from ui.app_dialogs import show_info

            show_info(
                app,
                "已清除忽略的更新版本。\n下次检查更新时将重新提示。",
                title="已清除",
                parent=win or app.master,
            )

    clear_ign_btn = action_button(row, app, "清除忽略", _clear_ignored)

    def _refresh():
        ign = str(getattr(app, "_ignored_update_version", "") or "").strip()
        ign_lbl.config(text=f"v{ign}" if ign else "未忽略任何版本")
        if ign:
            clear_ign_btn.pack(side="right")
        else:
            clear_ign_btn.pack_forget()

    refreshers.append(_refresh)
    _refresh()
