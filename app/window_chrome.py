# -*- coding: utf-8 -*-
"""完整窗：无边框、拖动、最小化、居中与置前。"""

from __future__ import annotations

import sys
import tkinter as tk

from services.windows_native import (
    force_window_to_front,
    get_work_area,
    set_taskbar_visible,
    set_window_rounded_corners,
    start_native_window_drag,
)


def make_borderless(win):
    """在首次显示前配置任务栏样式，避免 Windows 将无框主窗当作工具窗。"""
    win.overrideredirect(True)
    win.update_idletasks()
    set_taskbar_visible(win)

    def on_map(event):
        if event.widget is win:
            if not win.overrideredirect():
                win.overrideredirect(True)
            set_window_rounded_corners(win, 12)

    win.bind("<Map>", on_map, add="+")


def minimize(win):
    if sys.platform == "win32":
        import ctypes

        # Tk 禁止对 override-redirect 窗口调用 iconify，直接最小化外层 HWND。
        ctypes.windll.user32.ShowWindow(int(win.frame(), 16), 6)  # SW_MINIMIZE
    else:
        win.overrideredirect(False)
        win.iconify()


def bind_title_drag(win, *widgets):
    offset = None

    def press(event):
        nonlocal offset
        if start_native_window_drag(win):
            offset = None
        else:
            offset = (event.x_root - win.winfo_x(), event.y_root - win.winfo_y())

    def move(event):
        if offset is not None:
            win.geometry(f"+{event.x_root - offset[0]}+{event.y_root - offset[1]}")

    for widget in widgets:
        widget.bind("<ButtonPress-1>", press)
        widget.bind("<B1-Motion>", move)


def center_window(app) -> None:
    """完整窗在当前显示器工作区内居中（排除任务栏；兼容 DPI）。"""
    try:
        app.master.update_idletasks()
    except tk.TclError:
        return
    width = app.WINDOW_WIDTH
    height = app.WINDOW_HEIGHT
    try:
        rw = app.master.winfo_reqwidth()
        rh = app.master.winfo_reqheight()
        if rw > 1 and rh > 1:
            width, height = rw, rh
    except tk.TclError:
        pass

    work = get_work_area(app.master)
    if work:
        ox, oy, aw, ah = work
        x = ox + max(0, (aw - width) // 2)
        y = oy + max(0, (ah - height) // 2)
    else:
        sw = app.master.winfo_screenwidth()
        sh = app.master.winfo_screenheight()
        x = max(0, (sw - width) // 2)
        y = max(0, (sh - height) // 2)
    try:
        app.master.geometry(
            f"{app.WINDOW_WIDTH}x{app.WINDOW_HEIGHT}+{int(x)}+{int(y)}"
        )
    except tk.TclError:
        pass


def center_window_later(app) -> None:
    """deiconify / 样式刷新后再居中一次，避免位置被系统改掉。"""
    center_window(app)
    try:
        app.master.after_idle(lambda: center_window(app))
        app.master.after(50, lambda: center_window(app))
    except tk.TclError:
        pass


def bring_full_to_front(app) -> None:
    """完整窗置顶激活；托盘回调场景下 Tk 的 lift 常被系统忽略。"""
    force_window_to_front(app.master)

    def retry():
        # 用户可能已经最小化、隐藏或切回 Mini。
        if app.master.state() == "normal":
            force_window_to_front(app.master)

    try:
        # 延迟再置前一次，覆盖 deiconify 后的异步焦点争夺
        app.master.after(50, retry)
    except tk.TclError:
        pass
