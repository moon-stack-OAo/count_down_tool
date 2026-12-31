"""更新提示、下载进度及失败后的可选操作。"""

import tkinter as tk

from core import update
from ui.window_chrome_dialog import action_button, dialog_body, dialog_header, present_dialog


def _label(parent, app, text, role="text_dim", size=10, *, digits=False):
    c = app.COLORS
    return tk.Label(parent, text=text, fg=c[role], bg=c["bg"], anchor="w",
                    justify="left", wraplength=370,
                    font=app._font("time" if digits else "label", size))


def show_update_available(app, result, notes, on_action=None):
    c = app.COLORS
    title = "发现新版本"
    win, body = dialog_body(app, title)
    action, caption = "browser", "打开发布页"
    if result.asset_url:
        if result.platform_key == "windows" and update.is_frozen_app():
            action, caption = "install", "下载并安装"
        elif result.platform_key == "darwin":
            action, caption = "download_only", "下载安装包"

    def finish(choice):
        if win.winfo_exists():
            win.destroy()
            if on_action:
                on_action(choice)
            settings = getattr(app, "_settings_window", None)
            if settings and settings.winfo_exists():
                settings._settings_refresh()

    dialog_header(win, body, app, title, lambda: finish("later"))
    versions = f"{result.current_version}   →   {result.latest_version}"
    _label(body, app, versions, "accent_glow", 17, digits=True).pack(anchor="w", pady=16)
    _label(body, app, "更新说明", "text").pack(anchor="w")
    text = tk.Text(body, width=36, height=4, wrap="word", bd=0, highlightthickness=0,
                   font=app._font("label", 10), bg=c["bg"], fg=c["text_dim"], spacing3=4)
    text.pack(fill="both", expand=True, pady=10)
    text.insert("1.0", (notes or "").strip() or "暂无更新说明")
    text.configure(state="disabled")
    if action == "install":
        _label(body, app, "安装时应用会退出，当前倒计时将停止。", "warning").pack(anchor="w")
    footer = tk.Frame(body, bg=c["bg"])
    footer.pack(fill="x", pady=(18, 0))
    ignore = action_button(footer, app, "忽略此版本", lambda: finish("ignore"))
    ignore.config(bg=c["bg"], fg=c["text_muted"], padx=0)
    ignore.pack(side="left")
    action_button(footer, app, caption, lambda: finish(action), primary=True).pack(side="right")
    action_button(footer, app, "稍后", lambda: finish("later")).pack(side="right", padx=10)
    present_dialog(win)
    return win


def show_update_progress(app, title, message="", *, on_cancel=None, allow_cancel=False,
                         package=""):
    win, body = dialog_body(app, title)
    c = app.COLORS
    win._cancelled = False
    win._pulse = None

    def cancel():
        if not allow_cancel or win._cancelled:
            return
        win._cancelled = True
        stop_pulse()
        heading.config(text="正在取消下载")
        close.pack_forget()
        win._progress_msg.config(text="正在清理临时文件，请稍候。")
        win._progress_pct.config(fg=c["text_muted"])
        win._progress_bar.config(bg=c["text_muted"])
        button.config(text="正在取消…", state="disabled", cursor="arrow")
        if on_cancel:
            on_cancel()

    heading, close = dialog_header(win, body, app, title, cancel if allow_cancel else None)
    _label(body, app, package or "软件更新").pack(anchor="w", pady=(24, 22))
    row = tk.Frame(body, bg=c["bg"])
    row.pack(fill="x")
    win._progress_pct = _label(row, app, "—", "text", 28, digits=True)
    win._progress_pct.pack(side="left")
    win._size = _label(row, app, "", digits=True)
    win._size.pack(side="right")
    track = tk.Frame(body, bg=c["chip"], height=6)
    track.pack(fill="x", pady=18)
    win._progress_bar = tk.Frame(track, bg=c["btn_primary"])
    win._progress_msg = _label(body, app, message or "请稍候…")
    win._progress_msg.pack(anchor="w")
    if allow_cancel:
        button = action_button(body, app, "取消下载", cancel)
        button.pack(side="bottom", anchor="e", pady=(24, 0))

    def pulse(step=0):
        win._progress_bar.place(relx=abs(step % 60 - 30) / 40, relwidth=.25, relheight=1)
        win._pulse = win.after(35, pulse, step+1)

    def stop_pulse():
        if win._pulse:
            win.after_cancel(win._pulse)
            win._pulse = None

    win._progress_cancel = cancel
    win._stop_pulse = stop_pulse
    pulse()
    present_dialog(win)
    return win


def update_progress(win, received, total):
    if not win or not win.winfo_exists() or win._cancelled:
        return
    mb = max(0, received) / (1024 * 1024)
    if total and total > 0:
        win._stop_pulse()
        ratio = max(0, min(1, received / total))
        win._progress_bar.place(relx=0, relwidth=ratio, relheight=1)
        win._progress_pct.config(text=f"{ratio:.0%}")
        win._size.config(text=f"{mb:.1f} / {total / 1048576:.1f} MB")
    else:
        win._size.config(text=f"已下载 {mb:.1f} MB")


def close_progress(win):
    if win and win.winfo_exists():
        win._stop_pulse()
        win.destroy()


def show_update_failure(app, kind, detail, on_action):
    """缺失校验信息或校验失败时，唯一外部操作为查看发布页。"""
    title, reason, explanation = {
        "missing": ("请手动下载", "缺少有效的 SHA256 校验值",
                    "无法验证更新包，已停用应用内下载。\n请前往 GitHub 发布页查看版本信息。"),
        "checksum": ("更新包校验失败", "SHA256 校验值不匹配",
                     "更新包与发布信息不一致，已停止安装。\n当前版本未更改，请到发布页核对文件。"),
        "network": ("下载中断", "未能完成下载", "请检查网络连接后重试。"),
        "other": ("更新失败", "无法完成更新", "请查看错误信息，或前往发布页手动下载。"),
    }[kind]
    win, body = dialog_body(app, title)
    dialog_header(win, body, app, title, win.destroy)
    warning = _label(body, app, reason, "error" if kind in ("checksum", "other") else "warning", 12)
    warning.config(bg=app.COLORS["card"], padx=14, pady=16)
    warning.pack(fill="x", pady=22)
    if kind in ("network", "other"):
        explanation = f"{detail[:180]}\n{explanation}"
    _label(body, app, explanation).pack(anchor="w")
    footer = tk.Frame(body, bg=app.COLORS["bg"])
    footer.pack(side="bottom", fill="x", pady=(24, 0))

    def accept():
        win.destroy()
        on_action()

    caption = "重新下载" if kind == "network" else "打开发布页"
    action_button(footer, app, caption, accept, primary=True).pack(side="right")
    action_button(footer, app, "关闭", win.destroy).pack(side="right", padx=10)
    present_dialog(win)
    return win
