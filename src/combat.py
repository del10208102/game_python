"""战斗数值：暴击、元素克制（开题 2.1.1 可扩展，由 Player / Game 调用）。"""

from __future__ import annotations

import math
import random
from src.config import Config

# 与开题“理性/情绪”叙事对应，用敌人类型归纳弱点（非完整属性系统）
ORDER_WEAK_ENEMY = frozenset(
    {
        "rusher",
        "shooter_fan",
    }
)
EMO_WEAK_ENEMY = frozenset(
    {
        "tracker",
        "shooter_laser",
    }
)
ELITE_ORDER_WEAK = frozenset(
    {
        "elite_shooter",
    }
)
ELITE_EMO_WEAK = frozenset(
    {
        "elite_tracker",
    }
)


def element_damage_multiplier(affinity: str, enemy_type: str) -> float:
    if affinity == Config.ELEMENT_TYPE_ORDER:
        if enemy_type in ORDER_WEAK_ENEMY or enemy_type in ELITE_ORDER_WEAK:
            return float(Config.ELEMENT_BONUS_V_ORDER_WEAK)
    if affinity == Config.ELEMENT_TYPE_EMO:
        if enemy_type in EMO_WEAK_ENEMY or enemy_type in ELITE_EMO_WEAK:
            return float(Config.ELEMENT_BONUS_V_EMO_WEAK)
    return 1.0


def pre_roll_crit(luck: float) -> bool:
    """发弹时只判定一次暴击，命中时再乘元素。"""
    p = min(
        float(Config.CRIT_CHANCE_CAP),
        float(Config.CRIT_CHANCE_BASE)
        + max(0.0, float(luck)) * float(Config.CRIT_LUCK_PER_POINT),
    )
    return random.random() < p


def final_damage_on_hit(
    base_damage: int, crit: bool, affinity: str, enemy_type: str
) -> int:
    m_crit = float(Config.CRIT_DAMAGE_MULT) if crit else 1.0
    m_elem = element_damage_multiplier(affinity, enemy_type)
    return int(max(1, round(max(1, base_damage) * m_crit * m_elem)))


def knockback_from_bullet(bullet_dx: float, bullet_dy: float) -> tuple[float, float]:
    d = math.hypot(bullet_dx, bullet_dy)
    if d < 1e-4:
        return 0.0, 0.0
    s = float(Config.HIT_KNOCKBACK_STRENGTH) / d
    return bullet_dx * s, bullet_dy * s
