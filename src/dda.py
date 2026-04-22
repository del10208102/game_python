"""开题 2.1.1(6) 动态难度：资源/经验、房间结算、正/负反馈与掉落倾斜。"""

from __future__ import annotations

from typing import Any, Optional

from src.config import Config


class RuntimeBalance:
    """根据多维度表现估计难度，输出经验/掉落/遇敌/承伤等修正。"""

    def __init__(self) -> None:
        # 生命值占比的指数滑动平均
        self._hp_ema: float = 1.0
        self._alpha: float = 0.06
        # 简易「连败」感：在濒死时略抬高补给（由掉落侧读取）
        self._near_death_streak: int = 0
        # 房间级表现（多维度、房间结算用）
        self._room_damage_taken: float = 0.0
        self._room_time_sec: float = 0.0
        self._mastery_ema: float = 0.5  # 0~1，高表示「打得顺」
        self._pressure_ema: float = 0.0  # 0~1，承伤/受击压力
        self._last_room_clears: int = 0

    def tick(self, player: Any) -> None:
        mh = float(getattr(player, "max_health", 0) or 1.0)
        h = max(0.0, min(1.0, float(getattr(player, "health", 0)) / mh))
        self._hp_ema = self._alpha * h + (1.0 - self._alpha) * self._hp_ema
        if h < 0.22:
            self._near_death_streak = min(12, int(self._near_death_streak) + 1)
        elif h > 0.45:
            self._near_death_streak = 0

    def on_room_enter(self) -> None:
        """新房间/楼层切换时重置本房计量。"""
        self._room_damage_taken = 0.0
        self._room_time_sec = 0.0

    def add_room_time(self, dt_sec: float) -> None:
        if dt_sec > 0:
            self._room_time_sec += float(dt_sec)

    def record_damage_taken(self, amount: float) -> None:
        """自机本房承伤，用于开题 DDA 负反馈与压力 EMA。"""
        a = max(0.0, float(amount or 0.0))
        if a <= 0:
            return
        self._room_damage_taken += a
        # 负反馈：受击多 → 压力上抬，后续略减敌密度/体碰
        p = 0.04 * min(4.0, a / 8.0)
        self._pressure_ema = 0.14 * p + 0.86 * self._pressure_ema
        m = 0.1 * max(0.0, 1.0 - p * 0.4) + 0.9 * self._mastery_ema
        self._mastery_ema = max(0.05, min(0.95, m))

    def on_room_cleared(self, player: Any, room_time_sec: float, room: Any) -> None:
        """房间清空结算：开题正反馈与负反馈；起终点房不计入。"""
        try:
            rt = str(getattr(room, "room_type", ""))
        except Exception:
            return
        if rt in (str(Config.ROOM_TYPES["START"]), str(Config.ROOM_TYPES["END"])):
            return
        t = max(0.0, float(room_time_sec or 0.0))
        mh = float(getattr(player, "max_health", 0) or 1.0)
        rel = self._room_damage_taken / max(8.0, mh * 0.35)
        if rel < 0.25 and t < 95.0:
            self._mastery_ema = min(0.95, 0.07 + 0.93 * self._mastery_ema)
        elif rel > 0.7:
            self._mastery_ema = max(0.08, self._mastery_ema * 0.95)
        self._last_room_clears += 1

    @property
    def pressure(self) -> float:
        return float(self._pressure_ema)

    @property
    def mastery(self) -> float:
        return float(self._mastery_ema)

    def enemy_count_factor(self) -> float:
        """遇敌量系数：高压力/低熟练略减敌数（负反馈护弱），上顺略加（正反馈）。"""
        lo = float(getattr(Config, "DDA_SPAWN_LO", 0.90))
        hi = float(getattr(Config, "DDA_SPAWN_HI", 1.08))
        f = 1.0
        f -= 0.07 * self._pressure_ema
        f += 0.05 * (self._mastery_ema - 0.5)
        return max(lo, min(hi, f))

    def contact_damage_taken_mult(self) -> float:
        """自机受到的接触类伤害倍率：弱势略降、强势略提。"""
        lo = float(getattr(Config, "DDA_CONTACT_DMG_TAKEN_LO", 0.88))
        hi = float(getattr(Config, "DDA_CONTACT_DMG_TAKEN_HI", 1.04))
        f = 1.0
        f -= 0.11 * (self._mastery_ema - 0.5)
        f += 0.04 * (self._pressure_ema - 0.35)
        return max(lo, min(hi, f))

    @property
    def hp_ema(self) -> float:
        return float(self._hp_ema)

    def exp_gain_multiplier(self) -> float:
        """开题表：低表现略补偿（约 0.8–1.2 内）。"""
        h = self._hp_ema
        lo = float(getattr(Config, "DDA_EXP_MULT_MIN", 0.8))
        hi = float(getattr(Config, "DDA_EXP_MULT_MAX", 1.2))
        # 低血线 → 向 hi 拉；高血线 → 向 lo 轻拉
        t = 1.0 - h
        m = 1.0 + t * 0.18 - max(0.0, h - 0.85) * 0.35
        return max(lo, min(hi, m))

    def healing_drop_tilt(self) -> float:
        """额外加到治疗类权重上（0~）。"""
        if self._hp_ema < 0.32:
            return 0.14 + 0.01 * min(8, self._near_death_streak)
        if self._hp_ema < 0.5:
            return 0.05
        return 0.0

    def rare_item_bias(self) -> float:
        """稀有/特殊物倾向：低血略提，过顺略压。"""
        h = self._hp_ema
        if h < 0.35:
            return 1.12
        if h > 0.9:
            return 0.9
        return 1.0

    @staticmethod
    def from_optional(obj: Optional["RuntimeBalance"]) -> "RuntimeBalance":
        return obj if obj is not None else RuntimeBalance()
