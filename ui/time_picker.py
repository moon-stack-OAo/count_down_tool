"""到期时间选择器：编辑期间不触碰主窗变量及冻结的计时状态。"""

import tkinter as tk
from datetime import datetime
from math import ceil

from core.countdown_core import ACTION_RESUME, STATE_PAUSED, STATE_RUNNING, target_from_hms
from ui.window_chrome_dialog import action_button, dialog_body, dialog_header, present_dialog


def _picker_parent(app):
    if app._is_mini and app.mini_window and app.mini_window.winfo_exists():
        return app.mini_window
    return app.master


def _stamp(target, now):
    day = (target.date() - now.date()).days
    prefix = {0: "今天", 1: "明天", -1: "昨天"}.get(day, target.strftime("%m月%d日"))
    return f"{prefix} {target:%H:%M:%S}"


def show_time_picker(app):
    existing = getattr(app, "_time_picker", None)
    if existing and existing.winfo_exists():
        existing.lift()
        existing.focus_force()
        return existing
    paused = app._state == STATE_PAUSED
    title = "修改到期时间" if paused else "选择到期时间"
    win, body = dialog_body(app, title)
    app._time_picker = win
    c = app.COLORS
    original = app.target_time if paused else None
    sources = (app.hour_var, app.minute_var, app.second_var)
    limits = (23, 59, 59)
    values = []
    columns = []
    timer = None

    def close():
        if timer:
            win.after_cancel(timer)
        app._time_picker = None
        win.destroy()

    dialog_header(win, body, app, title, close)
    context = tk.Label(body, bg=c["bg"], fg=c["text_dim"], font=app._font("label", 10))
    context.pack(anchor="w", pady=(18, 14))
    units = tk.Frame(body, bg=c["bg"])
    units.pack(fill="x", padx=10)
    hint = tk.Label(body, bg=c["bg"], font=app._font("label", 10))
    hint.pack(anchor="w", padx=8, pady=15)
    footer = tk.Frame(body, bg=c["bg"])
    footer.pack(side="bottom", fill="x", pady=(10, 0))

    def refresh(*_):
        now = datetime.now()
        context.config(text=f"原定{_stamp(original, now)} 结束" if original
                       else f"现在是今天 {now:%H:%M:%S}")
        error = ""
        numbers = []
        for name, value, limit, (col, entry) in zip(
            ("小时", "分钟", "秒"), values, limits, columns, strict=True
        ):
            raw = value.get()
            valid = raw.isdecimal() and len(raw) <= 2 and int(raw) <= limit
            if valid:
                numbers.append(int(raw))
            elif not error:
                error = f"{name}应为 00 至 {limit}，请重新输入。"
            active = win.focus_get() == entry
            bg = c["chip_active" if active else "card"]
            col.config(bg=bg, highlightbackground=c["error"] if not valid else bg)
            for child in col.winfo_children():
                child.config(bg=bg)
            entry.config(fg=c["text" if valid else "error"])
        submit.config(state="disabled" if error else "normal",
                      bg=c["chip" if error else "btn_primary"])
        if error:
            hint.config(text=error, fg=c["error"])
            return None
        target = target_from_hms(*numbers, now=now)
        h, rest = divmod(ceil((target - now).total_seconds()), 3600)
        m, s = divmod(rest, 60)
        action = "将重新计时" if paused else "还剩"
        hint.config(text=f"{_stamp(target, now)} 结束   ·   {action} {h:02}:{m:02}:{s:02}",
                    fg=c["accent_glow"])
        return numbers

    def confirm(event=None):
        numbers = refresh()
        if numbers is None:
            return "break"
        if app._state == STATE_RUNNING:
            close()
            return "break"
        for source, n in zip(sources, numbers, strict=True):
            source.set(f"{n:02}")
        close()
        if app._state == STATE_PAUSED:
            target = app.get_target_time()
            app._ctrl.clear_paused_remaining()
            app.target_time = target
            app._record_duration_total(target)
            app._set_state(ACTION_RESUME)
            app.update_countdown(target)
            app._sync_mini_state()
        else:
            app.toggle_countdown()
        return "break"

    def unit(index, source, limit):
        if index:
            tk.Label(units, text=":", bg=c["bg"], fg=c["text_muted"],
                     font=app._font("time", 20)).pack(side="left")
        col = tk.Frame(units, bg=c["card"], highlightthickness=1)
        col.pack(side="left", expand=True, fill="x")
        value = tk.StringVar(win, str(source.get()).zfill(2))
        values.append(value)
        entry = tk.Entry(col, textvariable=value, width=3, justify="center", relief="flat",
                         bd=0, font=app._font("time", 30), insertbackground=c["text"],
                         selectbackground=c["btn_primary"], selectforeground=c["white"])
        columns.append((col, entry))

        def step(delta):
            raw = value.get()
            n = int(raw) if raw.isdecimal() and len(raw) <= 2 else 0
            value.set(f"{(n + delta) % (limit + 1):02}")
            entry.focus_set()
            entry.selection_range(0, "end")
            return "break"

        def draw_arrow(e, delta):
            x = e.width / 2
            e.widget.delete("all")
            e.widget.create_line(x-5, 15+delta*2, x, 15-delta*3, x+5, 15+delta*2,
                                 fill=c["text_dim"], width=2)

        for delta, side in ((1, "top"), (-1, "bottom")):
            arrow = tk.Canvas(col, width=20, height=30, highlightthickness=0, cursor="hand2")
            arrow.pack(side=side, fill="x")
            arrow.bind("<Configure>", lambda e, d=delta: draw_arrow(e, d))
            arrow.bind("<Button-1>", lambda e, d=delta: step(d))
        entry.pack(fill="x", pady=3)
        entry.bind("<FocusIn>", lambda e: (entry.selection_range(0, "end"), refresh()))
        entry.bind("<FocusOut>", lambda e: refresh())
        entry.bind("<Return>", confirm)
        for event, delta in (("<Up>", 1), ("<Down>", -1), ("<Button-4>", 1), ("<Button-5>", -1)):
            entry.bind(event, lambda e, d=delta: step(d))
        entry.bind("<MouseWheel>", lambda e: step(1 if e.delta > 0 else -1))
        value.trace_add("write", refresh)

    for i, (source, limit) in enumerate(zip(sources, limits, strict=True)):
        unit(i, source, limit)
    submit = action_button(footer, app, "修改并继续" if paused else "开始倒计时", confirm,
                           primary=True)
    submit.pack(side="right")
    action_button(footer, app, "取消", close).pack(side="right", padx=12)

    def tick():
        nonlocal timer
        refresh()
        timer = win.after(1000, tick)

    tick()
    present_dialog(win, 430, 368)
    win.grab_set()
    columns[0][1].focus_force()
    return win
