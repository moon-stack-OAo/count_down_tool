# -*- coding: utf-8 -*-
"""设置 · 声音分区。"""

from __future__ import annotations

import logging
import os
import tkinter as tk
from tkinter import filedialog

from app.timers import safe_after, safe_after_cancel
from ui.app_dialogs import ask_yes_no, show_error, temporary_withdraw
from ui.design.themed import themed_frame, themed_label
from ui.design.tokens import FONT_CAPTION, SPACE_XS
from ui.settings.layout import (
    bind_wheel_tree,
    choices,
    divider,
    option_row,
    selectable_row,
    switch_row,
)
from ui.window_chrome_dialog import action_button

logger = logging.getLogger("count_down_tool")


def build_sound_section(app, parent, c, refreshers, win) -> None:
    from services.sound import (
        AUDIO_FILETYPES,
        SOUND_ID_CUSTOM,
        SOUND_PRESETS,
        import_custom_sound,
        is_audio_file,
        is_sound_playing,
        normalize_sound_history,
        path_is_file_quick,
        play_finish_sound_async,
        prune_sound_history,
        purge_orphan_sounds,
        stop_playback,
        touch_sound_history,
    )

    history_frame = themed_frame(parent, app, role="bg", c=c)

    def _tray_refresh():
        try:
            from services.tray import refresh_tray_menu

            refresh_tray_menu(app)
        except (ImportError, AttributeError, RuntimeError, tk.TclError):
            pass

    def _toggle_mute():
        app._sound_muted = not bool(getattr(app, "_sound_muted", False))
        app._save_config()
        _refresh()
        _tray_refresh()

    def _set_sound(sid: str):
        app._sound_id = sid
        app._save_config()
        _refresh()
        _tray_refresh()

    def _select_history(path: str):
        if not path or not path_is_file_quick(path):
            show_error(app, "该历史音效文件已不存在。", parent=win)
            app._sound_history = [
                h
                for h in getattr(app, "_sound_history", [])
                if (h.get("path") if isinstance(h, dict) else h) != path
            ]
            app._save_config()
            _refresh()
            return
        app._sound_id = SOUND_ID_CUSTOM
        app._sound_path = path
        app._sound_history = touch_sound_history(
            getattr(app, "_sound_history", []), path
        )
        app._save_config()
        _refresh()
        _tray_refresh()

    def _import_sound():
        # 选择文件期间先隐藏设置窗，避免挡住系统对话框；
        # parent 用 None，避免系统对话框挂在被隐藏的 Toplevel 上
        with temporary_withdraw(win):
            path = filedialog.askopenfilename(
                parent=None,
                title="导入结束音效（将复制到本地库）",
                filetypes=AUDIO_FILETYPES,
            )
        if not path:
            return
        if not is_audio_file(path):
            show_error(
                app,
                "不支持的音频格式。\n请选择 wav / mp3 / aiff / m4a / ncm 等常见格式。",
                parent=win,
            )
            return
        result = import_custom_sound(path)
        if not result:
            show_error(
                app,
                "导入失败。\n请确认文件可读；若为 ncm 请确认可正常解密。",
                parent=win,
            )
            return
        stored, name = result
        app._sound_id = SOUND_ID_CUSTOM
        app._sound_path = stored
        app._sound_history = touch_sound_history(
            getattr(app, "_sound_history", []), stored, name
        )
        app._save_config()
        _refresh()
        _tray_refresh()
        tip = f"已导入并设为结束音效：{name}"
        from ui.settings.shell import show_settings_toast

        if not show_settings_toast(app, tip):
            from ui.app_dialogs import show_info

            show_info(app, f"已导入并设为结束音效：\n{name}", title="导入成功", parent=win)

    def _preview_root():
        # 系统铃依赖 root.bell/after；主窗 Mini withdraw 时可能无声，优先设置窗
        try:
            if win.winfo_exists():
                return win
        except tk.TclError:
            pass
        return app.master

    def _preview():
        # 勿先 stop 再 async：交给 async 内部 halt，避免 gen/竞态掐断刚起的播放
        play_finish_sound_async(
            _preview_root(),
            muted=False,
            sound_id=str(getattr(app, "_sound_id", "soft") or "soft"),
            custom_path=str(getattr(app, "_sound_path", "") or ""),
        )
        _schedule_preview_refresh()

    def _stop_preview():
        stop_playback()
        _schedule_preview_refresh()

    def _clear_history_and_orphans():
        """清空历史列表，并删除库中未引用文件（保留当前结束音效）。"""
        ok = ask_yes_no(
            app,
            "将清空历史记录，并删除本地音效库中未使用的文件。\n"
            "当前正在使用的结束音效会保留。\n\n确定？",
            title="清空历史与未使用",
            yes_text="清空",
            no_text="取消",
            danger=True,
            parent=win,
        )
        if not ok:
            return
        stop_playback()
        app._sound_history = []
        n = purge_orphan_sounds(
            [],
            str(getattr(app, "_sound_path", "") or ""),
        )
        app._save_config()
        _refresh()
        _tray_refresh()
        if n:
            tip = f"历史已清空，并删除 {n} 个未使用文件（当前音效保留）"
        else:
            tip = "历史已清空（当前结束音效保留）"
        from ui.settings.shell import show_settings_toast

        if not show_settings_toast(app, tip):
            from ui.app_dialogs import show_info

            show_info(app, tip, title="已清空", parent=win)

    def _schedule_preview_refresh():
        _refresh()
        prev = getattr(win, "_preview_refresh_after_ids", None) or []
        for tid in prev:
            safe_after_cancel(win, tid)
        ids = []
        for delay in (400, 1500, 3500):
            tid = safe_after(win, delay, _refresh)
            if tid is not None:
                ids.append(tid)
        win._preview_refresh_after_ids = ids  # type: ignore[attr-defined]

    # 静音开关
    paint_mute = switch_row(parent, app, "结束静音", "关闭结束提示音，保留视觉提醒",
                            lambda: app._sound_muted, _toggle_mute)
    divider(parent, c)
    row, _ = option_row(parent, app, "结束音效")
    preview_btn = action_button(row, app, "试听", _preview)
    preview_btn.pack(side="right")
    paint_sound = choices(parent, app, SOUND_PRESETS, lambda: app._sound_id, _set_sound)
    row, custom_lbl = option_row(parent, app, "自定义音效", "导入后会复制到本地音效库")
    action_button(row, app, "导入文件", _import_sound).pack(side="right")
    divider(parent, c)
    row, _ = option_row(parent, app, "最近使用")
    action_button(row, app, "清空与清理", _clear_history_and_orphans).pack(side="right")
    history_frame.pack(fill="x")

    def _rebuild_history():
        for child in list(history_frame.winfo_children()):
            try:
                child.destroy()
            except tk.TclError:
                pass
        prev = normalize_sound_history(getattr(app, "_sound_history", []))
        history = prune_sound_history(prev)
        # 展示清理与配置同步：失效路径从内存与 config 去掉
        if history != prev:
            app._sound_history = history
            try:
                app._save_config()
            except (OSError, TypeError, ValueError, AttributeError):
                pass
        if not history:
            themed_label(history_frame, app, "尚未导入音效", bg_role="bg",
                         fg_role="text_muted", font_size=9).pack(anchor="w")
            return
        cur = str(getattr(app, "_sound_id", "soft") or "soft")
        cur_path = str(getattr(app, "_sound_path", "") or "")
        for entry in history[:8]:
            path = entry.get("path") or ""
            label = entry.get("name") or os.path.basename(path) or "音效"
            if len(label) > 32:
                label = label[:29] + "…"
            selected = False
            if cur == SOUND_ID_CUSTOM and path:
                try:
                    selected = os.path.normcase(
                        os.path.abspath(cur_path)
                    ) == os.path.normcase(os.path.abspath(path))
                except OSError:
                    selected = cur_path == path
            selectable_row(
                history_frame,
                app,
                app.COLORS,
                label,
                selected=selected,
                on_click=lambda p=path: _select_history(p),
                font_size=FONT_CAPTION,
                pady=SPACE_XS,
            )
        # 历史行是新建控件，须重绑滚轮才能在列表上滚动
        page = getattr(history_frame, "master", None)
        canvas = None
        try:
            # card → content → body → page；向上找带 _settings_canvas 的祖先
            w = history_frame
            for _ in range(8):
                if w is None:
                    break
                canvas = getattr(w, "_settings_canvas", None)
                if canvas is not None:
                    page = w
                    break
                w = getattr(w, "master", None)
        except AttributeError:
            canvas = None
        if page is not None and canvas is not None:
            bind_wheel_tree(history_frame, canvas)

    def _refresh():
        paint_mute()
        paint_sound()
        cur = str(getattr(app, "_sound_id", "soft") or "soft")
        path = str(getattr(app, "_sound_path", "") or "")
        if cur == SOUND_ID_CUSTOM and path:
            base = os.path.basename(path) or path
            if len(base) > 36:
                base = base[:33] + "…"
            tip = f"当前自定义：{base}"
        else:
            tip = "导入后会复制到本地音效库"
        try:
            custom_lbl.config(text=tip)
        except tk.TclError:
            pass
        _rebuild_history()
        playing = is_sound_playing()
        preview_btn.config(text="停止试听" if playing else "试听",
                           command=_stop_preview if playing else _preview)

    refreshers.append(_refresh)
    _refresh()
