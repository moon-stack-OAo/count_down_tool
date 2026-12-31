# -*- coding: utf-8 -*-
"""设置窗布局：滚动页、滚轮、卡片。"""

from __future__ import annotations

import platform
import tkinter as tk

from ui.design.themed import register_themed, themed_frame, themed_label
from ui.design.tokens import SPACE_SM, SPACE_XS
from ui.widgets import (
    ThinScrollbar,
    accent_bar,
    divider,
    make_chip,
    make_pill,
    make_settings_card,
    section_title,
    selectable_row,
    set_selectable_selected,
)
from ui.window_chrome_dialog import action_button


def make_scroll_page(host: tk.Frame, app, c) -> tk.Frame:
    """单 Tab 页：Canvas + 细滚动条 + content 内边距。

    内容未超出视口时：scrollregion 锁在可视高度，禁止空滚；滚动条由 ThinScrollbar 自动收起。
    """
    page = tk.Frame(host, bg=c["bg"])
    register_themed(page, bg="bg")
    canvas = tk.Canvas(page, bg=c["bg"], highlightthickness=0, bd=0)
    register_themed(canvas, bg="bg")
    scrollbar = ThinScrollbar(
        page,
        command=canvas.yview,
        bg=c["bg"],
        trough=c.get("input_bg", c["card"]),
        thumb=c.get("border", c["text_muted"]),
        thumb_hover=c.get("text_muted", c["text_dim"]),
        width=6,
        pad=SPACE_XS - 1,
    )
    register_themed(
        scrollbar,
        bg="bg",
        trough="input_bg",
        thumb="border",
        thumb_hover="text_muted",
    )
    canvas.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    body = tk.Frame(canvas, bg=c["bg"])
    register_themed(body, bg="bg")
    body_id = canvas.create_window((0, 0), window=body, anchor="nw")
    scroll_state = {"needed": False}

    def _content_height() -> int:
        try:
            body.update_idletasks()
            return max(int(body.winfo_reqheight()), 1)
        except tk.TclError:
            return 1

    def _sync_scroll(_e=None):
        """按内容与视口高度更新 scrollregion；不足一屏时不可滚。"""
        try:
            ch = max(int(canvas.winfo_height()), 1)
            bh = _content_height()
            needed = bh > ch + 1
            scroll_state["needed"] = needed
            if needed:
                canvas.configure(scrollregion=(0, 0, canvas.winfo_width(), bh))
            else:
                # 锁在视口高度，yview 无法再偏移
                canvas.configure(scrollregion=(0, 0, canvas.winfo_width(), ch))
                canvas.yview_moveto(0)
            # 触发滚动条 set，收起/展开宽度
            try:
                first, last = canvas.yview()
                scrollbar.set(first, last)
            except tk.TclError:
                pass
        except tk.TclError:
            pass

    def _on_canvas_configure(e):
        try:
            canvas.itemconfigure(body_id, width=e.width)
        except tk.TclError:
            pass
        _sync_scroll()

    body.bind("<Configure>", _sync_scroll)
    canvas.bind("<Configure>", _on_canvas_configure)

    def _wheel(e):
        if not scroll_state["needed"]:
            return
        try:
            if platform.system() == "Darwin":
                canvas.yview_scroll(int(-1 * e.delta), "units")
            else:
                canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        except tk.TclError:
            pass

    def _wheel_up(_e=None):
        if scroll_state["needed"]:
            try:
                canvas.yview_scroll(-1, "units")
            except tk.TclError:
                pass

    def _wheel_down(_e=None):
        if scroll_state["needed"]:
            try:
                canvas.yview_scroll(1, "units")
            except tk.TclError:
                pass

    canvas.bind("<MouseWheel>", _wheel)
    canvas.bind("<Button-4>", _wheel_up)
    canvas.bind("<Button-5>", _wheel_down)

    content = tk.Frame(body, bg=c["bg"])
    register_themed(content, bg="bg")
    content.pack(fill=tk.BOTH, expand=True, padx=28, pady=(20, SPACE_SM))

    page._settings_canvas = canvas  # type: ignore[attr-defined]
    page._settings_content = content  # type: ignore[attr-defined]
    page._settings_wheel = _wheel  # type: ignore[attr-defined]
    page._settings_scroll_state = scroll_state  # type: ignore[attr-defined]
    page._settings_sync_scroll = _sync_scroll  # type: ignore[attr-defined]
    page._settings_wheel_up = _wheel_up  # type: ignore[attr-defined]
    page._settings_wheel_down = _wheel_down  # type: ignore[attr-defined]
    return page


def bind_wheel_tree(root: tk.Misc, canvas: tk.Canvas) -> None:
    """把滚轮事件绑到子树；仅内容溢出时滚动。"""
    page = None
    try:
        # canvas 的 master 即 page
        page = canvas.master
    except AttributeError:
        page = None
    scroll_state = getattr(page, "_settings_scroll_state", None) if page else None
    wheel = getattr(page, "_settings_wheel", None) if page else None
    wheel_up = getattr(page, "_settings_wheel_up", None) if page else None
    wheel_down = getattr(page, "_settings_wheel_down", None) if page else None

    def _wheel(e):
        if scroll_state is not None and not scroll_state.get("needed"):
            return
        if wheel:
            wheel(e)
            return
        try:
            if platform.system() == "Darwin":
                canvas.yview_scroll(int(-1 * e.delta), "units")
            else:
                canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        except tk.TclError:
            pass

    def _up(e):
        if scroll_state is not None and not scroll_state.get("needed"):
            return
        if wheel_up:
            wheel_up(e)
        else:
            try:
                canvas.yview_scroll(-1, "units")
            except tk.TclError:
                pass

    def _down(e):
        if scroll_state is not None and not scroll_state.get("needed"):
            return
        if wheel_down:
            wheel_down(e)
        else:
            try:
                canvas.yview_scroll(1, "units")
            except tk.TclError:
                pass

    def _bind(w):
        w.bind("<MouseWheel>", _wheel)
        w.bind("<Button-4>", _up)
        w.bind("<Button-5>", _down)
        for child in w.winfo_children():
            _bind(child)

    try:
        _bind(root)
    except tk.TclError:
        pass


def option_row(parent, app, title, description="", *, role="bg"):
    row = themed_frame(parent, app, role=role)
    row.pack(fill="x", pady=12)
    labels = themed_frame(row, app, role=role)
    labels.pack(side="left", fill="x", expand=True)
    themed_label(labels, app, title, bg_role=role, font_size=11).pack(fill="x")
    detail = themed_label(labels, app, description, bg_role=role, fg_role="text_muted",
                          font_size=9, wraplength=290, justify="left")
    if description:
        detail.pack(fill="x", pady=(3, 0))
    return row, detail


def switch_row(parent, app, title, description, read, command, *, role="bg"):
    row, _ = option_row(parent, app, title, description, role=role)
    switch = tk.Canvas(row, width=42, height=24, highlightthickness=0, bd=0,
                       bg=app.COLORS[role], takefocus=True, cursor="hand2")
    register_themed(switch, bg=role)
    switch.pack(side="right")

    def refresh():
        c = app.COLORS
        active = read()
        fill = c["btn_primary" if active else "border"]
        switch.delete("all")
        switch.create_line(12, 12, 30, 12, width=22, capstyle="round", fill=fill)
        x = 30 if active else 12
        switch.create_oval(x-8, 4, x+8, 20, fill=c["white"], outline="")

    for event in ("<Button-1>", "<space>", "<Return>"):
        switch.bind(event, lambda e: command())
    refresh()
    return refresh


def choices(parent, app, options, read, command, *, swatches=None):
    """按可用宽度均分选项，主题选择可附固定色样。"""
    group = themed_frame(parent, app, role="bg")
    group.pack(fill="x", pady=(6, 16))
    buttons = {}
    for i, (key, text) in enumerate(options):
        group.columnconfigure(i, weight=1, uniform="choice")
        btn = action_button(group, app, text, lambda k=key: command(k))
        btn.configure(padx=1, pady=8)
        btn.grid(row=0, column=i, sticky="ew", padx=3)
        if swatches:
            btn.config(compound="top", font=app._font("label", 9), pady=10)
            dot = tk.PhotoImage(master=btn, width=24, height=31)
            for y in range(22):
                dx = int((121 - (y - 10.5)**2)**0.5)
                dot.put(swatches[key], to=(12-dx, y, 12+dx, y+1))
            btn.config(image=dot)
            btn.image = dot
        buttons[key] = btn

    def refresh():
        c = app.COLORS
        for key, btn in buttons.items():
            selected = read() == key
            bg = ("chip_active" if swatches else "btn_primary") if selected else (
                "card" if swatches else "chip")
            fg = "btn_on_primary" if selected and not swatches else "text"
            btn.config(bg=c[bg], fg=c[fg])

    refresh()
    return refresh


def card(parent, c) -> tk.Frame:
    """设置分区卡片（委托通用 make_settings_card）。"""
    return make_settings_card(parent, c)


def pill(parent, text, *, app, c, primary=True, command=None):
    """兼容旧调用：委托统一 make_pill。"""
    return make_pill(parent, text, app=app, c=c, primary=primary, command=command)


# 小组件 re-export（设置 Tab 可从 layout 统一导入）
__all__ = (
    "choices",
    "option_row",
    "switch_row",
    "make_scroll_page",
    "bind_wheel_tree",
    "card",
    "pill",
    "section_title",
    "divider",
    "accent_bar",
    "selectable_row",
    "set_selectable_selected",
    "make_chip",
)
