# -*- coding: utf-8 -*-
"""倒计时纯逻辑模块（无 tkinter 依赖，便于单元测试）。"""

from __future__ import annotations

import json
import logging
import os
import platform
import re
import sys
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Tuple, Union

logger = logging.getLogger("count_down_tool")

__version__ = "1.5.0"
APP_NAME = "倒计时工具"
APP_NAME_EN = "Count Down Tool"

# 配置目录名
_CONFIG_APP_DIR = "count_down_tool"

# 倒计时状态
STATE_IDLE = "idle"
STATE_RUNNING = "running"
STATE_PAUSED = "paused"
STATE_FINISHED = "finished"

VALID_STATES = (STATE_IDLE, STATE_RUNNING, STATE_PAUSED, STATE_FINISHED)

# 状态机动作
ACTION_START = "start"
ACTION_PAUSE = "pause"
ACTION_RESUME = "resume"
ACTION_FINISH = "finish"
ACTION_RESTART = "restart"
ACTION_RESET = "reset"
ACTION_START_FAIL = "start_fail"

# 按钮文案
BTN_START = "开始倒计时"
BTN_PAUSE = "暂停"
BTN_RESUME = "继续"
BTN_RESTART = "重新开始"

_BUTTON_TEXT = {
    STATE_IDLE: BTN_START,
    STATE_RUNNING: BTN_PAUSE,
    STATE_PAUSED: BTN_RESUME,
    STATE_FINISHED: BTN_RESTART,
}

# 合法转换：(当前状态, 动作) → 下一状态
_TRANSITIONS = {
    (STATE_IDLE, ACTION_START): STATE_RUNNING,
    (STATE_IDLE, ACTION_START_FAIL): STATE_IDLE,
    (STATE_IDLE, ACTION_RESET): STATE_IDLE,
    (STATE_RUNNING, ACTION_PAUSE): STATE_PAUSED,
    (STATE_RUNNING, ACTION_FINISH): STATE_FINISHED,
    (STATE_RUNNING, ACTION_RESET): STATE_IDLE,
    (STATE_RUNNING, ACTION_START_FAIL): STATE_IDLE,
    (STATE_PAUSED, ACTION_RESUME): STATE_RUNNING,
    (STATE_PAUSED, ACTION_RESET): STATE_IDLE,
    (STATE_FINISHED, ACTION_RESTART): STATE_RUNNING,
    (STATE_FINISHED, ACTION_START_FAIL): STATE_FINISHED,
    (STATE_FINISHED, ACTION_RESET): STATE_IDLE,
}


def button_text_for_state(state: str) -> str:
    """状态 → 主按钮文案。"""
    return _BUTTON_TEXT.get(state, BTN_START)


def next_state(action: str, state: str) -> str:
    """
    状态转换。未知转换保持原状态。
    start 校验失败用 ACTION_START_FAIL；running 回滚用 start_fail → idle。
    """
    key = (state, action)
    if key in _TRANSITIONS:
        return _TRANSITIONS[key]
    # 任意状态重置
    if action == ACTION_RESET:
        return STATE_IDLE
    return state


def toggle_action_for_state(state: str) -> str:
    """主按钮点击时，当前状态对应的动作。"""
    if state == STATE_IDLE:
        return ACTION_START
    if state == STATE_RUNNING:
        return ACTION_PAUSE
    if state == STATE_PAUSED:
        return ACTION_RESUME
    if state == STATE_FINISHED:
        return ACTION_RESTART
    return ACTION_START


def _project_root() -> str:
    """项目根目录（core/ 的上一级）。"""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resource_path(
    name: str,
    frozen: Optional[bool] = None,
    meipass: Optional[str] = None,
    file_dir: Optional[str] = None,
) -> str:
    """解析资源路径；开发态基于项目根，打包后优先使用 PyInstaller 的 _MEIPASS。"""
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    if frozen:
        base = meipass if meipass is not None else getattr(sys, "_MEIPASS", None)
        if not base:
            base = file_dir if file_dir is not None else _project_root()
    else:
        base = file_dir if file_dir is not None else _project_root()
    return os.path.join(base, name)


def user_config_dir(create: bool = True) -> str:
    """用户配置目录。"""
    if platform.system() == "Windows":
        root = os.environ.get("APPDATA", os.path.expanduser("~"))
        cfg_dir = os.path.join(root, _CONFIG_APP_DIR)
    else:
        cfg_dir = os.path.join(os.path.expanduser("~"), ".config", _CONFIG_APP_DIR)
    if create:
        os.makedirs(cfg_dir, exist_ok=True)
    return cfg_dir


def user_config_path() -> str:
    return os.path.join(user_config_dir(), "config.json")


def user_log_path() -> str:
    """运行日志路径（与配置同目录）。"""
    return os.path.join(user_config_dir(), "app.log")


def next_second_delay_ms(now: Optional[datetime] = None) -> int:
    """按墙钟对齐下一秒，避免 after(1000) 漂移。返回 1..1000。"""
    if now is None:
        now = datetime.now()
    delay = 1000 - (now.microsecond // 1000)
    if delay < 1:
        return 1
    if delay > 1000:
        return 1000
    return delay


def should_update_mini_countdown(
    prev: Optional[Tuple[str, str]],
    text: str,
    state: str,
) -> bool:
    """Mini 倒计时标签是否需 configure。

    prev 为上次同步的 (countdown_text, _state)；None 表示首次/强制刷新。
    颜色角色由 state 推导，故 state 变化即覆盖 role 变化。
    """
    if prev is None:
        return True
    try:
        prev_text, prev_state = prev
    except (TypeError, ValueError):
        return True
    return prev_text != text or prev_state != state


def should_update_mini_clock(prev_hms: Optional[str], hms: str) -> bool:
    """Mini 时钟（%H:%M:%S）是否需 configure；文案未变则跳过。"""
    if prev_hms is None:
        return True
    return prev_hms != hms


def validate_hms(
    hour: Any, minute: Any, second: Any
) -> Tuple[bool, Optional[str]]:
    """
    校验时分秒。
    成功 (True, None)；失败 (False, 中文错误信息)。
    """
    try:
        for val, max_val in ((hour, 23), (minute, 59), (second, 59)):
            n = int(val)
            if n < 0 or n > max_val:
                return False, f"输入值应在 00-{max_val:02d} 之间"
        return True, None
    except (TypeError, ValueError):
        return False, "请输入有效数字"


def target_from_hms(
    hour: int,
    minute: int,
    second: int,
    now: Optional[datetime] = None,
) -> datetime:
    """今日该时刻；若已过则 +1 天。"""
    if now is None:
        now = datetime.now()
    target = now.replace(
        hour=int(hour),
        minute=int(minute),
        second=int(second),
        microsecond=0,
    )
    if target < now:
        target += timedelta(days=1)
    return target


def target_from_duration(
    hours: int,
    minutes: int,
    seconds: int,
    now: Optional[datetime] = None,
) -> Tuple[datetime, timedelta]:
    """相对时长 → (目标时刻, 时长)。"""
    if now is None:
        now = datetime.now()
    duration = timedelta(
        hours=int(hours),
        minutes=int(minutes),
        seconds=int(seconds),
    )
    return now + duration, duration


def parse_shift_hms(
    value: Any,
) -> Tuple[Optional[Tuple[int, int, int]], Optional[str]]:
    """解析班次时刻字符串 "HH:MM" / "HH:MM:SS"，或 (h, m, s) 序列。

    成功 ((h, m, s), None)；失败 (None, 中文错误信息)。
    """
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        try:
            h = int(value[0])
            m = int(value[1])
            s = int(value[2]) if len(value) >= 3 else 0
        except (TypeError, ValueError):
            return None, "请输入有效数字"
        ok, err = validate_hms(h, m, s)
        if not ok:
            return None, err
        return (h, m, s), None

    if not isinstance(value, str):
        return None, "班次时刻格式无效"
    text = value.strip()
    if not text:
        return None, "班次时刻不能为空"
    parts = text.split(":")
    if len(parts) not in (2, 3):
        return None, "班次时刻须为 HH:MM 或 HH:MM:SS"
    try:
        h = int(parts[0])
        m = int(parts[1])
        s = int(parts[2]) if len(parts) == 3 else 0
    except (TypeError, ValueError):
        return None, "请输入有效数字"
    ok, err = validate_hms(h, m, s)
    if not ok:
        return None, err
    return (h, m, s), None


def validate_shift(start: Any, end: Any) -> Tuple[bool, Optional[str]]:
    """校验班次开始/结束。结束须晚于开始（同日，禁止跨日）。

    start/end 可为 "HH:MM"/"HH:MM:SS" 或 (h, m, s)。
    成功 (True, None)；失败 (False, 中文错误信息)。
    """
    start_hms, err = parse_shift_hms(start)
    if err or start_hms is None:
        return False, err or "班次开始时刻无效"
    end_hms, err = parse_shift_hms(end)
    if err or end_hms is None:
        return False, err or "班次结束时刻无效"
    sh, sm, ss = start_hms
    eh, em, es = end_hms
    start_td = timedelta(hours=sh, minutes=sm, seconds=ss)
    end_td = timedelta(hours=eh, minutes=em, seconds=es)
    if end_td <= start_td:
        return False, "班次结束须晚于开始（暂不支持跨日）"
    return True, None


def target_from_shift(
    start_h: int,
    start_m: int,
    start_s: int,
    end_h: int,
    end_m: int,
    end_s: int,
    now: Optional[datetime] = None,
) -> Tuple[
    Optional[datetime],
    Optional[timedelta],
    Optional[timedelta],
    Optional[str],
]:
    """班次顺延：Δ = Now − S，T = E + Δ，duration = E − S。

    要求 Now >= S；第一版禁止 E <= S（跨日班次）。
    成功 (target, duration, delta, None)；失败 (None, None, None, 错误信息)。
    """
    if now is None:
        now = datetime.now()
    ok, err = validate_hms(start_h, start_m, start_s)
    if not ok:
        return None, None, None, err or "班次开始时刻无效"
    ok, err = validate_hms(end_h, end_m, end_s)
    if not ok:
        return None, None, None, err or "班次结束时刻无效"

    start_td = timedelta(
        hours=int(start_h), minutes=int(start_m), seconds=int(start_s)
    )
    end_td = timedelta(hours=int(end_h), minutes=int(end_m), seconds=int(end_s))
    if end_td <= start_td:
        return None, None, None, "班次结束须晚于开始（暂不支持跨日）"

    start_dt = now.replace(
        hour=int(start_h),
        minute=int(start_m),
        second=int(start_s),
        microsecond=0,
    )
    end_dt = now.replace(
        hour=int(end_h),
        minute=int(end_m),
        second=int(end_s),
        microsecond=0,
    )
    # 比较到秒：去掉微秒，避免 now 略早于整秒 S 误判
    now_cmp = now.replace(microsecond=0)
    if now_cmp < start_dt:
        return None, None, None, "当前时刻早于班次开始，无法顺延"

    duration = end_dt - start_dt
    delta = now_cmp - start_dt
    target = end_dt + delta
    return target, duration, delta, None


def remaining_seconds(
    target_time: datetime,
    now: Optional[datetime] = None,
) -> float:
    """目标时刻相对 now 的剩余秒数，下限 0。"""
    if now is None:
        now = datetime.now()
    return max(0.0, (target_time - now).total_seconds())


def target_from_remaining(
    remaining: float,
    now: Optional[datetime] = None,
) -> datetime:
    """从冻结的剩余秒数恢复目标时刻。"""
    if now is None:
        now = datetime.now()
    try:
        rem = max(0.0, float(remaining))
    except (TypeError, ValueError):
        rem = 0.0
    return now + timedelta(seconds=rem)


def inputs_locked_for_state(state: str) -> bool:
    """仅 running 时锁定到期时间与快捷预设；paused 可改时间后按新目标继续。"""
    return state == STATE_RUNNING


def format_remaining(total_seconds: int) -> str:
    """剩余秒数格式化为 HH:MM:SS。"""
    total = int(total_seconds)
    if total < 0:
        total = 0
    hours, remainder = divmod(total, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def progress_ratio(remaining_seconds: float, total_seconds: float) -> float:
    """
    倒计时进度比：已过 / 总时长，夹紧到 [0, 1]。
    remaining 为剩余秒数；total 为总时长秒数。
    total <= 0 时返回 1.0（视为已完成，避免除零）。
    """
    try:
        remaining = float(remaining_seconds)
        total = float(total_seconds)
    except (TypeError, ValueError):
        return 0.0
    if total <= 0:
        return 1.0
    ratio = 1.0 - (remaining / total)
    if ratio < 0.0:
        return 0.0
    if ratio > 1.0:
        return 1.0
    return ratio


def format_target_label(
    target: datetime,
    now: Optional[datetime] = None,
) -> str:
    """跨日显示「明日 HH:MM:SS」，否则「HH:MM:SS」。"""
    if now is None:
        now = datetime.now()
    day_hint = "明日 " if target.date() > now.date() else ""
    return f"{day_hint}{target.strftime('%H:%M:%S')}"


def parse_mini_geometry(geo: str) -> Optional[Tuple[int, int]]:
    """从 Tk geometry `WxH±X±Y` 或 `±X±Y` 解析位置。

    支持负坐标（如 ``220x48-100+200``、``+10-20``），不能仅用 ``split('+')``。
    """
    if not geo or not isinstance(geo, str):
        return None
    try:
        m = re.search(r"([+-]\d+)([+-]\d+)\s*$", geo.strip())
        if not m:
            return None
        return int(m.group(1)), int(m.group(2))
    except (TypeError, ValueError):
        return None


def parse_mini_size(geo: str) -> Optional[Tuple[int, int]]:
    """从 Tk geometry `WxH±X±Y` 或 `WxH` 解析宽高。

    与 parse_mini_geometry 一致：支持负坐标（如 ``220x48-100+200``），
    不能仅用 ``split('+')``，否则 ``-100`` 会并入高度段。
    """
    if not geo or not isinstance(geo, str):
        return None
    try:
        m = re.match(r"^\s*(\d+)x(\d+)", geo.strip())
        if not m:
            return None
        w, h = int(m.group(1)), int(m.group(2))
        if w <= 0 or h <= 0:
            return None
        return w, h
    except (TypeError, ValueError):
        return None


def normalize_mini_size(
    size: Optional[Union[Tuple[int, int], list]],
    min_w: int,
    min_h: int,
    max_w: int,
    max_h: int,
) -> Optional[Tuple[int, int]]:
    """校验并钳制 mini 尺寸；非法则返回 None。"""
    if size is None:
        return None
    try:
        if not isinstance(size, (list, tuple)) or len(size) != 2:
            return None
        w, h = int(size[0]), int(size[1])
    except (TypeError, ValueError):
        return None
    if w <= 0 or h <= 0:
        return None
    w = max(min_w, min(max_w, w))
    h = max(min_h, min(max_h, h))
    return w, h


def mini_content_scale(
    width: int,
    height: int,
    base_w: int,
    base_h: int,
    min_scale: float = 0.55,
    max_scale: float = 3.0,
) -> float:
    """相对默认 Mini 尺寸计算内容缩放比（取宽高比中较小者，保证装得下）。"""
    try:
        w, h = int(width), int(height)
        bw, bh = int(base_w), int(base_h)
    except (TypeError, ValueError):
        return 1.0
    if w <= 0 or h <= 0 or bw <= 0 or bh <= 0:
        return 1.0
    scale = min(w / float(bw), h / float(bh))
    if scale < min_scale:
        return min_scale
    if scale > max_scale:
        return max_scale
    return scale


class ConfigCorruptError(OSError):
    """配置文件存在但 JSON 损坏或根节点不是对象。

    调用方应备份原文件并拒绝用默认值覆盖，避免用户数据丢失。
    """


def backup_corrupt_config(path: str) -> Optional[str]:
    """把损坏的配置改名为备份。

    优先 ``config.json.bak``；已存在则用 ``config.json.bak.1``，
    再冲突则带时间戳。返回备份路径；原文件已不存在时返回 None。
    """
    if not path or not os.path.isfile(path):
        return None
    candidates = [path + ".bak", path + ".bak.1"]
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    candidates.append(f"{path}.bak.{stamp}")
    dest = candidates[-1]
    for candidate in candidates:
        if not os.path.exists(candidate):
            dest = candidate
            break
    try:
        os.replace(path, dest)
    except OSError:
        logger.exception("备份损坏配置失败: %s", path)
        raise
    logger.warning("配置已损坏，已备份到 %s", dest)
    return dest


def load_config_dict(path: str) -> Dict[str, Any]:
    """读取 JSON 配置。

    文件不存在返回空 dict（首次运行）。
    JSON 损坏或根节点不是 dict 时备份原文件并抛出 ConfigCorruptError，
    不把损坏结果伪装成成功的空配置。
    """
    if not path or not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError, TypeError, ValueError) as exc:
        backup_corrupt_config(path)
        raise ConfigCorruptError(f"配置文件损坏: {path}") from exc
    if not isinstance(loaded, dict):
        backup_corrupt_config(path)
        raise ConfigCorruptError(f"配置根节点不是对象: {path}")
    return loaded


def merge_mini_position(
    config: Optional[Dict[str, Any]],
    mini_pos: Optional[Union[Tuple[int, int], list]],
) -> Dict[str, Any]:
    """合并 mini 位置到配置副本，不丢其它字段。

    mini_pos 为 None/空 时删除配置中的 mini_position（表示恢复默认位置）。
    """
    result: Dict[str, Any] = dict(config) if isinstance(config, dict) else {}
    if mini_pos:
        result["mini_position"] = list(mini_pos)
    else:
        result.pop("mini_position", None)
    return result


def merge_mini_size(
    config: Optional[Dict[str, Any]],
    mini_size: Optional[Union[Tuple[int, int], list]],
) -> Dict[str, Any]:
    """合并 mini 尺寸到配置副本，不丢其它字段。

    mini_size 为 None 时删除配置中的 mini_size（表示恢复默认尺寸）。
    """
    result: Dict[str, Any] = dict(config) if isinstance(config, dict) else {}
    if mini_size:
        result["mini_size"] = list(mini_size)
    else:
        result.pop("mini_size", None)
    return result


# Mini 字色：允许的主题色键（适合前景）
MINI_TEXT_COLOR_KEYS = (
    "text",
    "text_dim",
    "text_muted",
    "accent",
    "accent_glow",
    "white",
    "success",
    "warning",
    "error",
)

# Mini 字色角色 → 默认主题键
MINI_STYLES = {"ring": "环形进度", "capsule": "灵动胶囊", "dashboard": "时间仪表盘", "minimal": "极简增强"}

MINI_TEXT_DEFAULTS = {
    "clock": "text_dim",
    "countdown_running": "text",
    "countdown_paused": "text_dim",
    "countdown_finished": "success",
}

MINI_TEXT_ROLES = tuple(MINI_TEXT_DEFAULTS.keys())

# 菜单显示名（中文）
MINI_TEXT_ROLE_LABELS = {
    "clock": "结束时间",
    "countdown_running": "倒计时·运行中",
    "countdown_paused": "倒计时·暂停",
    "countdown_finished": "倒计时·结束",
}

MINI_TEXT_COLOR_LABELS = {
    "text": "正文",
    "text_dim": "次要",
    "text_muted": "弱化",
    "accent": "强调",
    "accent_glow": "强调亮",
    "white": "白色",
    "success": "成功",
    "warning": "警告",
    "error": "错误",
}


def normalize_mini_text(raw: Any) -> Dict[str, str]:
    """校验 mini_text：只保留合法角色与色键，返回干净 dict（可为空）。"""
    if not isinstance(raw, dict):
        return {}
    result: Dict[str, str] = {}
    allowed = set(MINI_TEXT_COLOR_KEYS)
    for role in MINI_TEXT_ROLES:
        val = raw.get(role)
        if isinstance(val, str) and val in allowed:
            result[role] = val
    return result


def merge_mini_text(
    config: Optional[Dict[str, Any]],
    mini_text: Optional[Dict[str, str]],
) -> Dict[str, Any]:
    """合并 mini_text 到配置副本。

    mini_text 为 None 或 {} 时删除配置键（恢复默认）。
    """
    result: Dict[str, Any] = dict(config) if isinstance(config, dict) else {}
    cleaned = normalize_mini_text(mini_text) if mini_text else {}
    if cleaned:
        result["mini_text"] = cleaned
    else:
        result.pop("mini_text", None)
    return result


def resolve_mini_text_color(
    colors: Optional[Dict[str, Any]],
    mini_text: Optional[Dict[str, str]],
    role: str,
) -> str:
    """按角色从当前主题色板解析最终 hex。

    优先 mini_text[role] 合法键；否则 MINI_TEXT_DEFAULTS；
    再从 colors 取色；键缺失时回退 white / #FFFFFF。
    """
    palette = colors if isinstance(colors, dict) else {}
    cfg = normalize_mini_text(mini_text) if mini_text else {}
    default_key = MINI_TEXT_DEFAULTS.get(role, "white")
    key = cfg.get(role, default_key)
    if key not in MINI_TEXT_COLOR_KEYS:
        key = default_key
    hex_val = palette.get(key)
    if isinstance(hex_val, str) and hex_val:
        return hex_val
    fallback = palette.get("white")
    if isinstance(fallback, str) and fallback:
        return fallback
    return "#FFFFFF"


# 默认启动模式：remember | full | mini
STARTUP_MODE_REMEMBER = "remember"
STARTUP_MODE_FULL = "full"
STARTUP_MODE_MINI = "mini"
VALID_STARTUP_MODES = (
    STARTUP_MODE_REMEMBER,
    STARTUP_MODE_FULL,
    STARTUP_MODE_MINI,
)


def normalize_startup_mode(value: Any) -> str:
    """解析 startup_mode；非法或缺省为 remember。"""
    if isinstance(value, str) and value in VALID_STARTUP_MODES:
        return value
    return STARTUP_MODE_REMEMBER


def should_start_mini(
    startup_mode: Any,
    last_mode: Any,
    *,
    has_last_mode: bool,
    system: Optional[str] = None,
) -> bool:
    """根据启动偏好与 last_mode 决定是否进入 Mini。

    - full：始终完整模式
    - mini：始终 Mini
    - remember：沿用 last_mode；无 last_mode 时非 Darwin 进 Mini（兼容旧行为），
      Darwin 保持完整模式
    """
    mode = normalize_startup_mode(startup_mode)
    if mode == STARTUP_MODE_FULL:
        return False
    if mode == STARTUP_MODE_MINI:
        return True
    # remember
    sys_name = system if system is not None else platform.system()
    if sys_name == "Darwin":
        return False
    if has_last_mode:
        return last_mode == "mini"
    return True


def merge_config(
    config: Optional[Dict[str, Any]],
    **updates: Any,
) -> Dict[str, Any]:
    """
    合并配置字段到副本，不丢其它字段。
    值为 None 的 key 不写入（保留原值）。

    常用字段：
    - mini_position / mini_size / transparent_mode / last_mode
    - startup_mode: Optional[str]  # remember | full | mini
    - autostart: Optional[bool]
    - theme_id: Optional[str]
    - theme_custom: Optional[dict]（仅 non-None 时写入；可传 {} 清空自定义色）
    - sound_muted: Optional[bool]
    - sound_id: Optional[str]  # system | soft | chime | alert | custom
    - sound_path: Optional[str]  # 自定义音效绝对路径（用户 sounds 目录副本）
    - sound_history: Optional[list]  # [{path, name}, ...] 历史自定义音效
    - check_update_on_start: Optional[bool]
    - last_update_check: Optional[str]  # YYYY-MM-DD
    - ignored_update_version: Optional[str]  # 用户忽略的版本号
    - shift_enabled: Optional[bool]  # 是否启用班次顺延
    - shift_start: Optional[str]  # 计划开始 HH:MM 或 HH:MM:SS
    - shift_end: Optional[str]  # 计划结束 HH:MM 或 HH:MM:SS
    - auto_start_shift: Optional[bool]  # 启动时自动按班次倒计时
    """
    result: Dict[str, Any] = dict(config) if isinstance(config, dict) else {}
    for key, value in updates.items():
        if value is not None:
            result[key] = value
    return result


def save_config_dict(path: str, config: Dict[str, Any]) -> None:
    """原子写入 JSON 配置（同目录临时文件 + os.replace）。"""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    data = config if isinstance(config, dict) else {}
    payload = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    tmp_path = path + ".tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(payload)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
        os.replace(tmp_path, path)
    except (OSError, TypeError, ValueError):
        try:
            if os.path.isfile(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise


# ------------------------------------------------------------------
# 弱锁 / PID 检测（非 Windows 或无 fcntl 路径）
# ------------------------------------------------------------------


def is_process_alive(pid: int) -> bool:
    """
    判断 PID 是否仍存活。
    Windows：OpenProcess；其他：os.kill(pid, 0)。
    无效 pid 返回 False。
    """
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    system = platform.system()
    if system == "Windows":
        try:
            import ctypes
            from ctypes import wintypes

            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(
                PROCESS_QUERY_LIMITED_INFORMATION, False, wintypes.DWORD(pid)
            )
            if handle:
                kernel32.CloseHandle(handle)
                return True
            return False
        except (OSError, AttributeError, ValueError, TypeError):
            return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        # 无权限但进程存在
        return True
    except OSError:
        return False


def read_lock_pid(path: str) -> Optional[int]:
    """从锁文件读取 PID；失败返回 None。"""
    try:
        if not path or not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            content = f.read().strip()
        if not content:
            return None
        return int(content.split()[0])
    except (TypeError, ValueError, OSError):
        return None


def write_lock_pid(path: str, pid: Optional[int] = None) -> None:
    """将 PID 写入锁文件（覆盖）。"""
    if pid is None:
        pid = os.getpid()
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(str(int(pid)))
        f.flush()


def try_acquire_weak_lock(lock_path: str, pid: Optional[int] = None) -> bool:
    """
    弱锁获取：O_EXCL 创建；若已存在则检查 PID。
    死进程残留锁会删除后重试；活进程返回 False。
    成功写入当前 pid 并返回 True。
    """
    if pid is None:
        pid = os.getpid()
    parent = os.path.dirname(lock_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    def _create_exclusive() -> bool:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            try:
                os.write(fd, str(int(pid)).encode("utf-8"))
            finally:
                os.close(fd)
            return True
        except FileExistsError:
            return False

    if _create_exclusive():
        return True

    existing = read_lock_pid(lock_path)
    if existing is not None and is_process_alive(existing):
        return False

    # 残留或损坏：删除后重试
    try:
        os.remove(lock_path)
    except OSError:
        pass
    return _create_exclusive()
