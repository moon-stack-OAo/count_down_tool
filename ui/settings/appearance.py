"""外观和 Mini 窗口设置。"""

import tkinter as tk

from core.countdown_core import MINI_STYLES
from core.themes import list_themes, resolve_theme
from ui.design.themed import register_themed, themed_frame, themed_label
from ui.mini_face import draw_face
from ui.settings.layout import choices, divider, option_row
from ui.settings.system_tab import build_reset_mini_row
from ui.settings.theme_custom_editor import build_theme_custom_section
from ui.window_chrome_dialog import action_button


def build_appearance_section(app, parent, c, refreshers):
    preview = themed_frame(parent, app, pady=22)
    preview.pack(fill="x", pady=(0, 22))
    digits = tk.Label(preview, text="03:27:52", font=app._font("time", 32),
                      bg=c["card"], fg=c["text"])
    register_themed(digits, bg="card", fg="text")
    digits.pack()
    track = tk.Frame(preview, bg=c["border"], height=4, width=300)
    register_themed(track, bg="border")
    track.pack(pady=(12, 0))
    fill = tk.Frame(track, bg=c["btn_primary"])
    register_themed(fill, bg="btn_primary")
    fill.place(relwidth=0.62, relheight=1)
    themed_label(parent, app, "主题", bg_role="bg").pack(anchor="w")
    options = list_themes()
    swatches = {key: resolve_theme(key)["accent"] for key, _ in options}
    swatches["light"] = resolve_theme("light")["bg"]
    refreshers.append(choices(parent, app, options, lambda: app._theme_id,
                              app._apply_theme, swatches=swatches))
    divider(parent, c)
    row, _ = option_row(parent, app, "自定义主题", "调整背景、文字和强调色")
    editor = themed_frame(parent, app, role="bg")
    build_theme_custom_section(app, editor, c, refreshers)

    def toggle():
        if editor.winfo_manager():
            editor.pack_forget()
            edit.config(text="编辑颜色")
        else:
            editor.pack(fill="x")
            edit.config(text="收起编辑")

    edit = action_button(row, app, "编辑颜色", toggle)
    edit.pack(side="right")


def _mini_size_controls(app, parent):
    from ui.mini_window import set_mini_size
    from ui.settings.shell import show_settings_toast

    min_w, min_h, max_w, max_h = app._mini_size_limits()
    hint = f"宽 {min_w}–{max_w}，高 {min_h}–{max_h}（像素）"
    themed_label(parent, app, "窗口大小", bg_role="bg").pack(anchor="w")
    presets = {"紧凑": (max(min_w, 235), max(min_h, 52)),
               "标准": app.default_mini_size(), "大号": (540, 126)}
    fields = [tk.StringVar(parent), tk.StringVar(parent)]
    last_size = None

    def apply(size):
        set_mini_size(app, *size)
        refresh(force=True)
        show_settings_toast(app, f"Mini 窗口大小已设为 {size[0]} × {size[1]}")

    def submit(event=None):
        try:
            w, h = (int(field.get()) for field in fields)
            if not (min_w <= w <= max_w and min_h <= h <= max_h):
                raise ValueError
        except ValueError:
            show_settings_toast(app, f"请输入整数：{hint}", kind="error")
            return "break"
        apply((w, h))
        return "break"

    def selected():
        return next((k for k, size in presets.items() if size == app.resolved_mini_size()), None)

    paint = choices(parent, app, [(k, k) for k in presets], selected, lambda k: apply(presets[k]))
    row = themed_frame(parent, app, role="bg")
    row.pack(fill="x")
    for title, field in zip(("宽", "高"), fields, strict=True):
        themed_label(row, app, title, bg_role="bg").pack(side="left")
        entry = tk.Entry(row, textvariable=field, width=6, justify="center", relief="flat",
                         font=app._font("time", 12), bg=app.COLORS["chip"],
                         fg=app.COLORS["text"], insertbackground=app.COLORS["text"])
        register_themed(entry, bg="chip", fg="text", insertbackground="text")
        entry.pack(side="left", padx=(8, 18), ipady=5)
        entry.bind("<Return>", submit)
    action_button(row, app, "应用尺寸", submit, primary=True).pack(side="right")
    themed_label(parent, app, hint, bg_role="bg", fg_role="text_dim", font_size=9).pack(
        anchor="w", pady=(5, 14))

    def refresh(force=False):
        nonlocal last_size
        size = app.resolved_mini_size()
        if force or size != last_size:
            for field, value in zip(fields, size, strict=True):
                field.set(str(value))
            last_size = size
        paint()

    return refresh


def build_mini_section(app, parent, c, refreshers):
    from ui.mini_text_picker import show_mini_text_picker

    panel = tk.Frame(parent)
    panel.pack(fill="x", pady=(0, 8))
    preview = tk.Canvas(panel, width=235, height=52, highlightthickness=0, bd=0)
    preview.pack(pady=15)

    def select_style(style):
        app._mini_style = style
        app._sync_mini_state()
        app._save_config()
        refresh()

    def background():
        if app._transparent_mode:
            return "clear"
        return "dim" if app._mini_translucent else "solid"

    def select_background(mode):
        if mode == background():
            return
        if mode != "clear":
            app._mini_translucent = mode == "dim"
        if app._transparent_mode != (mode == "clear"):
            app._toggle_transparent_mode()
        else:
            if app.mini_window:
                app.mini_window.attributes("-alpha", .82 if app._mini_translucent else 1)
            app._save_config()
        refresh()

    styles = choices(parent, app, MINI_STYLES.items(), lambda: app._mini_style, select_style)
    refresh_size = _mini_size_controls(app, parent)
    themed_label(parent, app, "背景", bg_role="bg").pack(anchor="w")
    backgrounds = choices(parent, app, (("clear", "透明"), ("dim", "半透明"), ("solid", "实色")),
                          background, select_background)
    divider(parent, c)
    row, detail = option_row(parent, app, "倒计时字色", " ")
    action_button(row, app, "选择颜色", lambda: show_mini_text_picker(app)).pack(side="right")
    divider(parent, c)
    build_reset_mini_row(app, parent, lambda: refresh_size(force=True))

    def preview_face():
        draw_face(preview, app, 235, 52, preview=True)

    def refresh(*_):
        styles()
        refresh_size()
        backgrounds()
        color = app.mini_text_fg("countdown_running")
        bg = "#263653" if sum(parent.winfo_rgb(color)) > 98000 else "#D9E4F8"
        panel.config(bg=bg)
        preview.config(bg=bg)
        preview_face()
        detail.config(text=f"运行中  {color.upper()}")

    app._settings_window._refresh_mini_preview = preview_face
    app._settings_window.bind("<FocusIn>", refresh, add="+")
    refreshers.append(refresh)
    refresh()
