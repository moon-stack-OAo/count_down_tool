# -*- coding: utf-8 -*-
"""设置 · 班次顺延分区。"""

from __future__ import annotations

import logging
import tkinter as tk
from datetime import datetime

from core.countdown_core import (
    format_target_label,
    parse_shift_hms,
    target_from_shift,
    validate_shift,
)
from ui.design.themed import register_themed, themed_frame, themed_label
from ui.design.tokens import FONT_CAPTION, SPACE_SM, SPACE_XS
from ui.settings.layout import divider, pill, switch_row

logger = logging.getLogger("count_down_tool")


def build_shift_section(app, parent, c, refreshers) -> None:
    """班次顺延：启用开关、开始/结束时刻、预览与保存。"""
    shift_card = parent
    win = getattr(app, "_settings_window", None)

    enable_host = themed_frame(shift_card, app, role="bg", c=c)
    enable_host.pack(fill=tk.X)
    divider(parent, c)

    # —— 开始 / 结束 ——
    form = themed_frame(shift_card, app, role="bg", c=c)
    form.pack(fill=tk.X, pady=10)

    start_var = tk.StringVar(
        value=str(getattr(app, "_shift_start", "09:00:00") or "09:00:00")
    )
    end_var = tk.StringVar(
        value=str(getattr(app, "_shift_end", "18:00:00") or "18:00:00")
    )

    def _row(label: str, var: tk.StringVar) -> tk.Entry:
        row = themed_frame(form, app, role="bg", c=c)
        row.pack(side="left", expand=True, fill="x", padx=4)
        themed_label(
            row,
            app,
            label,
            fg_role="text_muted",
            bg_role="bg",
            font_size=FONT_CAPTION,
            c=c,
            width=8,
        ).pack(anchor="w", pady=(0, 8))
        entry = tk.Entry(
            row,
            textvariable=var,
            font=app._font("time", 16),
            justify="center",
            bg=c["chip"],
            fg=c["text"],
            insertbackground=c["text"],
            relief=tk.FLAT,
            width=12,
        )
        register_themed(entry, bg="chip", fg="text", insertbackground="text")
        entry.pack(fill="x", ipady=9)
        return entry

    _row("班次开始", start_var)
    _row("班次结束", end_var)

    preview_lbl = themed_label(
        shift_card,
        app,
        "",
        fg_role="text_dim",
        bg_role="card",
        font_size=FONT_CAPTION,
        c=c,
        justify=tk.LEFT,
        wraplength=420,
        padx=SPACE_SM,
    )
    preview_lbl.pack(fill=tk.X, pady=10, ipady=14)

    auto_host = themed_frame(shift_card, app, role="bg", c=c)
    auto_host.pack(fill=tk.X)
    btn_row = themed_frame(shift_card, app, role="bg", c=c)
    btn_row.pack(fill=tk.X, padx=SPACE_SM, pady=(SPACE_XS, 0))

    def _toast(msg: str, *, kind: str = "ok") -> None:
        from ui.settings.shell import show_settings_toast

        if not show_settings_toast(app, msg, kind=kind):
            if kind == "error":
                from ui.app_dialogs import show_error

                show_error(app, msg, parent=win or app.master)
            else:
                from ui.app_dialogs import show_info

                show_info(app, msg, title="班次", parent=win or app.master)

    def _sync_main_shift_chip():
        """刷新主界面「今日班次」chip 启用/置灰样式（不整页重建）。"""
        try:
            from ui.full_window import sync_shift_chip

            sync_shift_chip(app)
        except (ImportError, AttributeError, tk.TclError, RuntimeError):
            logger.debug("同步班次 chip 失败", exc_info=True)

    def _toggle_enabled():
        app._shift_enabled = not bool(getattr(app, "_shift_enabled", False))
        # 关闭班次时同步关掉启动自动，避免配置矛盾
        if not app._shift_enabled:
            app._auto_start_shift = False
        app._save_config()
        _refresh()
        _sync_main_shift_chip()
        try:
            from services.tray import refresh_tray_menu

            refresh_tray_menu(app)
        except (ImportError, AttributeError, RuntimeError, tk.TclError):
            pass

    def _toggle_auto_start():
        if not bool(getattr(app, "_shift_enabled", False)):
            _toast("请先启用班次顺延", kind="error")
            return
        app._auto_start_shift = not bool(getattr(app, "_auto_start_shift", False))
        app._save_config()
        _refresh()

    def _update_preview(*_args):
        palette = getattr(app, "COLORS", None) or c
        start = start_var.get().strip()
        end = end_var.get().strip()
        ok, err = validate_shift(start, end)
        if not ok:
            try:
                preview_lbl.config(
                    text=err or "班次配置无效",
                    fg=palette["error"],
                )
            except tk.TclError:
                pass
            return
        start_hms, _ = parse_shift_hms(start)
        end_hms, _ = parse_shift_hms(end)
        if start_hms is None or end_hms is None:
            return
        sh, sm, ss = start_hms
        eh, em, es = end_hms
        now = datetime.now()
        target, duration, delta, terr = target_from_shift(
            sh, sm, ss, eh, em, es, now
        )
        span = ""
        if duration is not None:
            total = int(duration.total_seconds())
            hh, rem = divmod(total, 3600)
            mm, sec = divmod(rem, 60)
            span = f"{hh:02d}:{mm:02d}:{sec:02d}"
        if terr or target is None:
            try:
                preview_lbl.config(
                    text=f"时长 {span} · {terr or '无法预览'}",
                    fg=palette.get("warning", palette["text_dim"]),
                )
            except tk.TclError:
                pass
            return
        label = format_target_label(target, now)
        delta_m = int(delta.total_seconds() // 60) if delta is not None else 0
        try:
            preview_lbl.config(
                text=f"班次时长  {span}\n现在开始，将在 {label} 结束"
                + (f"（已晚 {delta_m} 分）" if delta_m > 0 else ""),
                fg=palette["accent_glow"],
            )
        except tk.TclError:
            pass

    def _save():
        start = start_var.get().strip()
        end = end_var.get().strip()
        ok, err = validate_shift(start, end)
        if not ok:
            _toast(err or "班次配置无效", kind="error")
            _update_preview()
            return
        start_hms, _ = parse_shift_hms(start)
        end_hms, _ = parse_shift_hms(end)
        if start_hms is None or end_hms is None:
            _toast("班次时刻无效", kind="error")
            return
        sh, sm, ss = start_hms
        eh, em, es = end_hms
        app._shift_start = f"{sh:02d}:{sm:02d}:{ss:02d}"
        app._shift_end = f"{eh:02d}:{em:02d}:{es:02d}"
        start_var.set(app._shift_start)
        end_var.set(app._shift_end)
        app._save_config()
        _refresh()
        _update_preview()
        _sync_main_shift_chip()
        try:
            from services.tray import refresh_tray_menu

            refresh_tray_menu(app)
        except (ImportError, AttributeError, RuntimeError, tk.TclError):
            pass
        _toast("班次配置已保存")

    paint_enabled = switch_row(
        enable_host, app, "启用班次顺延", "从开始计时的那一刻起，计算一个班次",
        lambda: app._shift_enabled, _toggle_enabled,
    )

    paint_auto = switch_row(
        auto_host, app, "启动时自动按班次倒计时", "早于班次开始时间时跳过",
        lambda: app._shift_enabled and app._auto_start_shift, _toggle_auto_start,
    )

    for var in (start_var, end_var):
        try:
            var.trace_add("write", _update_preview)
        except (tk.TclError, AttributeError):
            pass

    pill(
        btn_row,
        "保存时间",
        app=app,
        c=c,
        primary=True,
        command=_save,
    ).pack(side=tk.RIGHT)

    def _refresh():
        paint_enabled()
        paint_auto()
        _update_preview()

    refreshers.append(_refresh)
    _refresh()
