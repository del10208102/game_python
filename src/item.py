"""掉落物、四类物品与加权表；效果应用策略在 ItemEffects（供 Player 调用）。"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from src.config import Config

# 可扩展：后续改为从 assets/data 加载 JSON
SPECIAL_CATALOG: List[Dict[str, Any]] = [
    {
        "name": "梦境护壳",
        "color": (180, 220, 255),
        "weight": 1.0,
        "effect": {"barrier": 22},
    },
    {
        "name": "回涌残响",
        "color": (200, 160, 255),
        "weight": 0.45,
        "effect": {"extra_lives": 1},
    },
    {
        "name": "理式残片",
        "color": (120, 200, 255),
        "weight": 0.9,
        "effect": {"bullet_affinity": "order", "duration_ms": 50000},
    },
    {
        "name": "熵能糖果",
        "color": (255, 200, 120),
        "weight": 0.85,
        "effect": {"exp_incoming": 1.12, "duration": 80000, "is_stat_buff": True},
    },
    {
        "name": "意识火花",
        "color": (255, 255, 200),
        "weight": 0.4,
        "effect": {"skill_points": 1},
    },
    {
        "name": "心像血清",
        "color": (255, 100, 160),
        "weight": 0.75,
        "effect": {"full_heal": True},
    },
]


@dataclass
class Item:
    x: float
    y: float
    width: int = 24
    height: int = 24
    radius: int = 14
    color: tuple[int, int, int] = (243, 156, 18)
    item_type: str = field(default_factory=lambda: Config.ITEM_TYPES["HEALING"])
    name: str = "物品"
    effect: Dict[str, Any] = field(default_factory=dict)
    # UI 用稀有度：common / uncommon / rare / epic / legendary
    rarity: str = "common"

    def description_text(self) -> str:
        """背包详情区用；无长文案时由 effect 拼一行，避免 UI 访问不存在的 description。"""
        e = self.effect
        if not e:
            return str(self.name)
        return " ".join(f"{k}: {v}" for k, v in e.items())


class ItemGenerator:
    @staticmethod
    def get_rarity_color(rarity: str) -> tuple[int, int, int]:
        """与背包/拾取提示边框颜色一致；未知稀有度回退为 common。"""
        r = str(rarity or "common").strip().lower()
        m: Dict[str, tuple[int, int, int]] = {
            "common": Config.COLORS.get("GRAY", (149, 165, 166)),
            "uncommon": Config.COLORS.get("GREEN", (46, 204, 113)),
            "rare": Config.COLORS.get("BLUE", (52, 152, 219)),
            "epic": Config.COLORS.get("PURPLE", (155, 89, 182)),
            "legendary": Config.COLORS.get("GOLD", (255, 215, 0)),
        }
        return m.get(r, m["common"])

    @staticmethod
    def generate_random_item(
        x: float,
        y: float,
        luck: float = 1.0,
        is_boss: bool = False,
        floor: int = 1,
        player_level: int = 1,
        dda: Any = None,
    ) -> Item:
        """
        四类物品加权抽取；`luck` 抬高稀有/特殊倾向，`floor`/`player_level` 推进后略提高特殊；
        DDA 影响治疗权重与特殊倍率（见 dda.py）。
        """
        from src.dda import RuntimeBalance

        rb = RuntimeBalance.from_optional(dda)
        w_heal = float(Config.ITEM_WEIGHT_HEALING) + float(rb.healing_drop_tilt())
        w_buf = float(Config.ITEM_WEIGHT_BUFF)
        w_wpn = float(Config.ITEM_WEIGHT_WEAPON)
        w_spc = float(Config.ITEM_WEIGHT_SPECIAL) * float(rb.rare_item_bias())

        prog = min(1.0, (max(1, int(floor)) - 1) * 0.1 + (max(1, int(player_level)) - 1) * 0.03)
        w_spc += prog * 0.08 + min(1.2, max(0.0, float(luck)) - 1.0) * 0.12
        if is_boss:
            w_spc += 0.1
            w_buf += 0.04

        # 归一化
        s = w_heal + w_buf + w_wpn + w_spc
        w_heal, w_buf, w_wpn, w_spc = w_heal / s, w_buf / s, w_wpn / s, w_spc / s

        r = random.random()
        if r < w_heal:
            return ItemGenerator._healing_item(x, y, is_boss)
        r -= w_heal
        if r < w_buf:
            return ItemGenerator._buff_item(x, y, is_boss)
        r -= w_buf
        if r < w_wpn:
            return ItemGenerator._weapon_item(x, y, is_boss)
        return ItemGenerator._special_item(x, y)

    @staticmethod
    def _healing_item(x: float, y: float, is_boss: bool) -> Item:
        h = 30 if is_boss else 14
        return Item(
            x,
            y,
            color=(46, 204, 113),
            item_type=Config.ITEM_TYPES["HEALING"],
            name="梦境血清",
            effect={"health": h},
            rarity="uncommon" if is_boss else "common",
        )

    @staticmethod
    def _buff_item(x: float, y: float, is_boss: bool) -> Item:
        # 可扩展为策略表；现提供两种
        if random.random() < 0.55 or is_boss:
            return Item(
                x,
                y,
                color=(52, 152, 219),
                item_type=Config.ITEM_TYPES["BUFF"],
                name="短时专注",
                effect={"fire_rate": 0.9, "duration": 30000, "is_stat_buff": True},
                rarity="rare" if is_boss else "uncommon",
            )
        return Item(
            x,
            y,
            color=(26, 188, 156),
            item_type=Config.ITEM_TYPES["BUFF"],
            name="疾走尘",
            effect={"speed": 1.12, "duration": 20000, "is_stat_buff": True},
            rarity="rare" if is_boss else "uncommon",
        )

    @staticmethod
    def _weapon_item(x: float, y: float, is_boss: bool) -> Item:
        dd = 3 if is_boss else 1
        if random.random() < 0.6:
            return Item(
                x,
                y,
                color=(231, 76, 60),
                item_type=Config.ITEM_TYPES["WEAPON"],
                name="碎片增幅",
                effect={"damage": dd},
                rarity="rare" if is_boss else "uncommon",
            )
        return Item(
            x,
            y,
            color=(241, 196, 15),
            item_type=Config.ITEM_TYPES["WEAPON"],
            name="谐振收束",
            effect={"fire_rate": 0.86},
            rarity="rare" if is_boss else "uncommon",
        )

    @staticmethod
    def _special_item(x: float, y: float) -> Item:
        pool = list(SPECIAL_CATALOG)
        w = [max(0.1, float(p.get("weight", 1.0))) for p in pool]
        pick = random.choices(pool, weights=w, k=1)[0]
        c = pick.get("color") or (200, 200, 200)
        if not isinstance(c, tuple) or len(c) < 3:
            c = (200, 200, 200)
        cc = (int(c[0]), int(c[1]), int(c[2]))
        w0 = max(0.1, float(pick.get("weight", 1.0)))
        rarity = "legendary" if w0 < 0.46 else "epic"
        return Item(
            x,
            y,
            color=cc,
            item_type=Config.ITEM_TYPES["SPECIAL"],
            name=str(pick.get("name", "特殊")),
            effect=dict(pick.get("effect") or {}),
            rarity=rarity,
        )


class ItemEffects:
    """物品效果应用策略：便于扩展新物品时只改本类或 JSON。"""

    @staticmethod
    def apply_to_player(item: Item, player: Any) -> bool:
        """返回是否成功使用（会消耗格）。"""
        it = str(item.item_type)
        if it == Config.ITEM_TYPES["HEALING"]:
            h = int(item.effect.get("health", 0))
            player.health = min(float(player.health) + h, float(player.max_health))
            return True
        if it == Config.ITEM_TYPES["BUFF"]:
            player._apply_buff(dict(item.effect))  # type: ignore[attr-defined]
            return True
        if it == Config.ITEM_TYPES["WEAPON"]:
            eff = item.effect
            if "damage" in eff:
                player.damage = int(player.damage) + int(eff["damage"])
            if "fire_rate" in eff:
                fr = float(eff["fire_rate"])
                if fr < 0:
                    player.fire_rate = max(50, int(player.fire_rate) + int(fr))
                else:
                    player.fire_rate = int(max(50, int(player.fire_rate) * fr))
            return True
        if it == Config.ITEM_TYPES["SPECIAL"]:
            return ItemEffects._apply_special(item, player)
        return False

    @staticmethod
    def _apply_special(item: Item, player: Any) -> bool:
        eff = dict(item.effect)
        if eff.get("full_heal"):
            player.health = float(player.max_health)
            return True
        if "barrier" in eff:
            player.barrier = float(getattr(player, "barrier", 0.0)) + float(eff["barrier"])
            return True
        if "extra_lives" in eff:
            player.extra_lives = int(getattr(player, "extra_lives", 0)) + int(eff["extra_lives"])
            return True
        if "skill_points" in eff:
            player.skill_points = int(getattr(player, "skill_points", 0)) + int(eff["skill_points"])
            return True
        if "bullet_affinity" in eff and "duration_ms" in eff:
            import pygame

            aff = str(eff.get("bullet_affinity") or "neutral")
            if aff in (Config.ELEMENT_TYPE_ORDER, Config.ELEMENT_TYPE_EMO, "neutral"):
                player.bullet_affinity = aff
            ms = int(eff.get("duration_ms", 0))
            if ms > 0:
                t = int(pygame.time.get_ticks() + ms)
                player.affinity_revert_time = max(
                    int(getattr(player, "affinity_revert_time", 0)), t
                )
            return True
        if "exp_incoming" in eff:
            player._apply_buff(dict(eff))  # type: ignore[attr-defined]
            return True
        return False
