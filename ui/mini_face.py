"""Mini 窗口和设置预览共用的 235 × 52 布局。"""

from datetime import datetime

from core.countdown_core import STATE_FINISHED, STATE_IDLE, STATE_PAUSED, STATE_RUNNING


def draw_face(canvas, app, width, height, *, hover=False, preview=False):
    c = app.COLORS
    style = app._mini_style
    now = datetime.now()
    state = app._state
    digits = app.countdown_text
    progress = app._progress_value
    target = app.target_time.strftime("%H:%M:%S") if app.target_time else "--:--:--"
    shift = app._shift_mode
    clock = now.strftime("%H:%M:%S") if style == "dashboard" else ""
    if preview and state == STATE_IDLE:
        state, digits, progress = STATE_RUNNING, "02:36:18", .71
        target, clock, shift = "18:00:00", "15:23:42", True

    paused = state == STATE_PAUSED
    role = {STATE_RUNNING: "countdown_running", STATE_FINISHED: "countdown_finished"}
    key = role.get(state, "countdown_paused")
    fg = app.mini_text_fg(key)
    sub = app.mini_text_fg("clock")
    accent = c["accent_glow"]
    if state == STATE_FINISHED:
        accent = c["success"]
    elif paused:
        accent = c["warning"]
    elif state == STATE_RUNNING and digits.startswith("00:") and digits[3:5].isdigit():
        minutes = int(digits[3:5])
        if minutes < 5:
            accent = c["error" if minutes == 0 else "warning"]
            if key not in app._mini_text:
                fg = accent

    snapshot = (style, width, height, hover, state, digits, progress, target, shift, clock,
                fg, sub, accent, app._transparent_mode, app._mini_translucent, id(c))
    if getattr(canvas, "_snapshot", None) == snapshot:
        return
    canvas._snapshot = snapshot
    canvas.delete("all")
    scale = min(width / 235, height / 52)
    dx, dy = (width - 235 * scale) / 2, (height - 52 * scale) / 2

    def coords(*values):
        return [round((dy if i % 2 else dx) + v * scale) for i, v in enumerate(values)]

    def text(x, y, value, size, color, tag, limit, font="label"):
        px = round(size * scale)
        item = canvas.create_text(*coords(x, y), text=value, fill=color, tags=tag,
                                  font=app._font(font, -px))
        # 系统没有首选等宽字体时，按回退字体的实测宽度收紧字号。
        left, _, right, _ = canvas.bbox(item)
        if right - left > limit * scale:
            px = max(7, int(px * limit * scale / (right - left)))
            canvas.itemconfigure(item, font=app._font(font, -px))

    def time(x, y, size, limit):
        text(x, y, digits, size, fg, "digits", limit, "mini_countdown")

    def bar(x, end, y, dot=False):
        pos = x + (end - x) * progress
        for stop, color in ((end, c["border"]), (pos, accent)):
            canvas.create_line(*coords(x, y, stop, y), fill=color, width=round(3 * scale),
                               capstyle="round", tags="progress")
        if dot:
            canvas.create_oval(*coords(pos-3, y-3, pos+3, y+3), fill=accent, outline="")

    if not app._transparent_mode or hover:
        radius = min(height / 2, width / 2, (26 if style == "capsule" else 10) * scale)
        r, w, h = radius, width, height
        bg = c["title_bar"]
        if preview and app._mini_translucent:
            bg = "#" + "".join(f"{round((a*.82+b*.18)/257):02x}" for a, b in zip(
                canvas.winfo_rgb(bg), canvas.winfo_rgb(canvas["bg"]), strict=True))
        canvas.create_polygon(r, 0, r, 0, w-r, 0, w-r, 0, w, 0, w, r, w, r,
                              w, h-r, w, h-r, w, h, w-r, h, w-r, h, r, h, r, h,
                              0, h, 0, h-r, 0, h-r, 0, r, 0, r, 0, 0, smooth=True, fill=bg)

    if hover:
        time(75, 23, 25, 125)
        bar(18, 217, 43)
        if paused:
            text(145, 23, "Ⅱ", 13, accent, "pause", 13)
        return

    status = {STATE_IDLE: "待机", STATE_PAUSED: "暂停", STATE_FINISHED: "结束"}
    label = status.get(state, "下班" if shift else "剩余")
    if style == "ring":
        box = coords(19, 6, 59, 46)
        stroke = max(2, round(4 * scale))
        canvas.create_oval(*box, outline=c["border"], width=stroke)
        if progress >= 1:
            canvas.create_oval(*box, outline=accent, width=stroke, tags="progress")
        elif progress > 0:
            canvas.create_arc(*box, start=90, extent=-360*progress, style="arc",
                              outline=accent, width=stroke, tags="progress")
        if paused:
            text(39, 26, "Ⅱ", 17, accent, "pause", 20)
        else:
            canvas.create_line(*coords(39, 16, 39, 26, 46, 30), fill=accent,
                               width=max(2, round(2*scale)), capstyle="round")
        time(144, 17, 27, 143)
        caption = "距离下班" if shift else "倒计时"
        if state != STATE_RUNNING:
            caption = {STATE_IDLE: "待开始", STATE_PAUSED: "已暂停", STATE_FINISHED: "已结束"}[state]
        text(144, 41, f"{caption} · {target[:5]}", 12, sub, "target", 143)
    elif style == "capsule":
        canvas.create_oval(*coords(18, 22, 26, 30), fill=accent, outline="")
        text(48, 26, label, 14, sub, "pause" if paused else "status", 36)
        canvas.create_line(*coords(74, 14, 74, 38), fill=c["border"], width=max(1, scale))
        time(152, 26, 27, 135)
    elif style == "dashboard":
        time(76, 20, 26, 132)
        text(186, 12, f"现 {clock}", 12, sub, "clock", 78)
        text(186, 28, f"至 {target}", 12, sub, "target", 78)
        bar(13, 222, 43, True)
        if paused:
            text(143, 20, "Ⅱ", 10, accent, "pause", 9)
    else:
        time(117.5, 22, 35, 180)
        bar(35, 200, 48)
        if paused:
            text(16, 22, "Ⅱ", 14, accent, "pause", 18)
