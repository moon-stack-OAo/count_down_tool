"""主窗：输入、计时、暂停和到期共用一组操作与状态栏。"""

import tkinter as tk
from datetime import datetime, timedelta
from tkinter import ttk

from app.window_chrome import bind_title_drag, minimize
from core.countdown_core import (
    APP_NAME,
    STATE_FINISHED,
    STATE_IDLE,
    STATE_PAUSED,
    STATE_RUNNING,
    __version__,
    target_from_hms,
    validate_hms,
)
from services.sound.constants import SOUND_PRESETS
from ui.context_menus import bind_full_context_menu_tree
from ui.design.themed import register_themed, themed_frame
from ui.widgets import make_chip


def refresh_update_badge(app):
    badge = getattr(app, "_title_update_badge", None)
    if badge is not None and badge.winfo_exists():
        if getattr(getattr(app, "_pending_update_result", None), "has_update", False):
            badge.pack(side="left", padx=4)
        else:
            badge.pack_forget()


def sync_shift_chip(app):
    app._apply_input_lock()


def setup_styles(app):
    style = ttk.Style(app.master)
    style.theme_use("clam")
    c = app.COLORS
    style.configure(".", background=c["bg"], foreground=c["text"])
    style.configure("TLabel", font=app.FONTS["label"])
    for name, role in (("Countdown", "text"), ("Success", "success"),
                       ("FlashEven", "success"), ("FlashOdd", "error")):
        style.configure(f"{name}.TLabel", background=c["bg"], foreground=c[role],
                        font=app._font("countdown", -68))
    for name in ("Accent", "PrimaryRunning", "PrimaryFinished", "Secondary"):
        secondary = name == "Secondary"
        fg = c["text" if secondary else "btn_on_primary"]
        bg = c["chip" if secondary else "btn_primary"]
        hover = c["chip_hover" if secondary else "btn_primary_hover"]
        key = f"{name}.TButton"
        style.configure(key, background=bg, foreground=fg, borderwidth=0,
                        focuscolor=c["accent_glow"], font=app._font("label", -15, not secondary))
        style.map(key, background=[("disabled", c["btn_default"]), ("active", hover)],
                  foreground=[("disabled", c["text_muted"]), ("!disabled", fg)])
    # 保留 Spinbox 的方向键和步进逻辑，隐藏原生窄箭头。
    style.layout("Digits.TSpinbox", [("Spinbox.field", {"sticky": "nswe", "children": [
        ("Spinbox.padding", {"sticky": "nswe", "children": [
            ("Spinbox.textarea", {"sticky": "nswe"})]})]})])
    style.configure("Digits.TSpinbox", fieldbackground=c["input_bg"], foreground=c["text"],
                    bordercolor=c["input_bg"], lightcolor=c["input_bg"], darkcolor=c["input_bg"],
                    insertcolor=c["accent"], selectbackground=c["accent_soft"],
                    selectforeground=c["text"])
    style.map("Digits.TSpinbox", bordercolor=[("focus", c["accent"])])


def _refresh_details(app, now):
    c = app.COLORS
    state = app._state
    sound = dict(SOUND_PRESETS).get(app._sound_id, "自定义铃声")
    app._sound_label.config(text="已静音" if app._sound_muted else sound)
    if state == STATE_IDLE:
        values = [v.get() for v in (app.hour_var, app.minute_var, app.second_var)]
        valid, _ = validate_hms(*values)
        app.btn_start.state(["!disabled" if valid else "disabled"])
        if not valid:
            app._status.config(text="请输入有效时间", fg=c["error"])
            app.current_time_label.config(text="小时 00–23，分钟和秒 00–59")
            return
        target = target_from_hms(*map(int, values), now)
        app.target_time = target
        day = "今天" if target.date() == now.date() else "明天"
        app._status.config(text=f"●  {day}到期", fg=c["text_dim"])
        seconds = int((target - now).total_seconds())
        hours, minutes = divmod(seconds // 60, 60)
        duration = (f"{hours} 小时 " if hours else "") + (f"{minutes} 分" if minutes else "")
        app.current_time_label.config(
            text=f"现在 {now:%H:%M:%S}   ·   距结束 {duration.strip() or f'{seconds} 秒'}")
        return

    app.btn_start.state(["!disabled"])
    caption, role = {STATE_RUNNING: ("剩余时间", "accent_glow"),
                     STATE_PAUSED: ("已暂停", "warning"),
                     STATE_FINISHED: ("时间到", "success")}[state]
    app._status.config(text=f"●  {caption}", fg=c[role])
    target = app.target_time
    if target:
        day = {0: "今天", 1: "明天", -1: "昨天"}.get((target.date() - now.date()).days,
                                                    target.strftime("%m-%d"))
        clock = target.strftime("%H:%M:%S" if target.second else "%H:%M")
        suffix = "已结束" if state == STATE_FINISHED else "结束"
        app.target_time_label.config(text=f"{day} {clock} {suffix}")


def _show_state(app):
    idle = app._state == STATE_IDLE
    paused = app._state == STATE_PAUSED
    for widget in (app._digits, app.current_time_label, app._preset_row, app.countdown_label,
                   app.target_time_label, app._edit_target, app._pause_hint, app.progress_canvas,
                   app._reset_button):
        widget.place_forget()
    if idle:
        app._digits.place(x=46, y=116, width=332, height=82)
        app.current_time_label.place(x=212, y=222, anchor="center")
        app._preset_row.place(x=28, y=259, width=368, height=35)
    else:
        app.countdown_label.place(x=212, y=154, anchor="center")
        app.target_time_label.place(x=184 if paused else 212, y=217, anchor="center")
        if paused:
            app._edit_target.place(x=270, y=217, anchor="w")
            app._pause_hint.place(x=212, y=266, anchor="center")
        else:
            app.progress_canvas.place(x=30, y=245, width=364, height=48)
        app._reset_button.place(x=294, y=313, width=102, height=46)
    app.btn_start.place(x=28, y=313, width=368 if idle else 254, height=46)
    _refresh_details(app, datetime.now())


def _draw_scale(app, ratio):
    canvas = app.progress_canvas
    c = app.COLORS
    canvas.configure(bg=c["bg"])
    color = c["success" if app._state == STATE_FINISHED else "accent_glow"]
    canvas.delete("all")
    for i in range(61):
        x = 2 + 6 * i
        canvas.create_line(x, 2 if i % 10 == 0 else 10, x, 19, width=2,
                           fill=color if i < ratio * 60 or ratio >= 1 else c["border"])
    target = app.target_time
    if target:
        start = target - timedelta(seconds=app._duration_total_seconds)
        for x, anchor, text, fg in ((0, "w", f"{start:%H:%M}", c["text_dim"]),
                                     (182, "center", f"{ratio:.0%}", color),
                                     (364, "e", f"{target:%H:%M}", c["text_dim"])):
            canvas.create_text(x, 36, anchor=anchor, text=text, fill=fg,
                               font=app._font("time", -12, False))


def build_full_ui(app):
    from services.updater import open_update_from_ui

    root = app._main_frame = themed_frame(app.master, app, role="bg")
    root.pack(fill="both", expand=True)
    c = app.COLORS

    def label(parent, text="", size=14, role="text_dim", command=None):
        widget = tk.Label(parent, text=text, bg=c["bg"], fg=c[role],
                          font=app._font("label", -size), bd=0)
        register_themed(widget, bg="bg", fg=role)
        if command:
            widget.configure(cursor="hand2", takefocus=True)
            widget.bind("<Button-1>", lambda e: command())
            widget.bind("<Return>", lambda e: command())
        return widget

    toolbar = themed_frame(root, app, role="bg")
    toolbar.place(x=0, y=0, relwidth=1, height=47)
    title = label(toolbar, APP_NAME, 15, "text")
    title.pack(side="left", padx=(18, 0), fill="y")
    bind_title_drag(app.master, toolbar, title)

    def update():
        open_update_from_ui(app)

    app._title_version_label = label(toolbar, f"v{__version__}", 12, command=update)
    app._title_version_label.pack(side="left", padx=6)
    app._title_update_badge = label(toolbar, "NEW", 12, "error", update)
    refresh_update_badge(app)
    def title_button(text, command, size=14, close=False):
        button = label(toolbar, text, size, command=command)
        button.pack(side="right", fill="y", ipadx=10)
        button.bind("<Enter>", lambda e: button.config(
            bg=app.COLORS["btn_hover_close" if close else "chip_hover"],
            fg=app.COLORS["white" if close else "text"]))
        button.bind("<Leave>", lambda e: button.config(bg=app.COLORS["bg"], fg=app.COLORS["text_dim"]))
        return button

    title_button("×", app._hide_to_tray, 22, close=True)
    app._minimize_button = title_button("−", lambda: minimize(app.master), 20)
    title_button("设置", app._show_settings)
    title_button("Mini", app._switch_to_mini)
    divider = tk.Frame(root, bg=c["card_border"])
    register_themed(divider, bg="card_border")
    divider.place(y=47, relwidth=1, height=1)
    app._status = label(root)
    app._status.place(x=212, y=87, anchor="center")
    app._digits = themed_frame(root, app, role="bg")
    app.hour_var, app.minute_var, app.second_var = (
        tk.StringVar(root, value) for value in ("18", "00", "00"))

    def wheel(event):
        up = event.num == 4 or event.delta > 0
        event.widget.event_generate("<<Increment>>" if up else "<<Decrement>>")
        return "break"

    app._time_spinboxes = []
    for i, var in enumerate((app.hour_var, app.minute_var, app.second_var)):
        spin = ttk.Spinbox(app._digits, textvariable=var, from_=0, to=59 if i else 23,
                           format="%02.0f", wrap=True, justify="center", style="Digits.TSpinbox",
                           font=app._font("time", -54, True))
        spin.place(x=i * 116, y=0, width=100, height=82)
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            spin.bind(event, wheel)
        if i:
            label(app._digits, ":", 38).place(x=i * 116 - 8, y=39, anchor="center", width=16)
        app._time_spinboxes.append(spin)
        var.trace_add("write", app._on_time_changed)

    app.current_time_label = label(root, size=13)
    app.countdown_label = ttk.Label(root, text="--:--:--", style="Countdown.TLabel")
    app.target_time_label = label(root, size=16)
    app._edit_target = label(root, "修改", 14, "accent_glow", app._show_time_picker)
    app._pause_hint = label(root, "暂停期间到期时间不变，继续时重新计算", 13)
    app.progress_canvas = tk.Canvas(root, bg=c["bg"], highlightthickness=0, bd=0)
    register_themed(app.progress_canvas, bg="bg")
    app._preset_row = themed_frame(root, app, role="bg")
    app._preset_chips = []
    for i, (text, minutes) in enumerate((("5 分钟", 5), ("15 分钟", 15), ("30 分钟", 30),
                                          ("1 小时", 60), ("班次", None))):
        chip = make_chip(app._preset_row, text, app=app, c=c)
        chip.config(font=app._font("label", -13), padx=0, pady=0)
        chip.place(x=75 * i, width=68, height=35)
        if minutes:
            chip._preset_hms = (minutes // 60, minutes % 60, 0)
        else:
            chip._shift_chip = True
        app._preset_chips.append(chip)

    app.error_label = label(root, size=12, role="error")
    app.error_label.place(x=212, y=303, anchor="center")
    app.btn_start = ttk.Button(root, command=app.toggle_countdown)
    app._reset_button = ttk.Button(root, text="重置", style="Secondary.TButton", command=app.reset)
    app._sound_label = label(root, size=13, command=app._show_settings)
    app._sound_label.place(x=28, y=389, anchor="w")
    label(root, "切换 Mini   M", 13, command=app._switch_to_mini).place(x=396, y=389, anchor="e")
    app._show_timer_state = lambda: _show_state(app)
    app._refresh_details = lambda now: _refresh_details(app, now)
    app._draw_scale = lambda ratio: _draw_scale(app, ratio)
    app._apply_primary_button_style()
    app._apply_input_lock()
    app._refresh_progress_bar()
    for key, action in (("Escape", app._hide_to_tray), ("m", app._toggle_mini_mode),
                        ("M", app._toggle_mini_mode), ("t", app._toggle_transparent_mode),
                        ("T", app._toggle_transparent_mode)):
        app.master.bind(f"<{key}>", lambda e, fn=action: fn())
    app.master.protocol("WM_DELETE_WINDOW", app._hide_to_tray)
    bind_full_context_menu_tree(app, root)
