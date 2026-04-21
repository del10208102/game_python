"""掉落物与 ItemGenerator：与 Player.use_item / 背包逻辑配合。"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Dict

from src.config import Config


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


class ItemGenerator:
    @staticmethod
    def generate_random_item(
        x: float, y: float, luck: float = 1.0, is_boss: bool = False
    ) -> Item:
        roll = random.random() / max(0.5, float(luck))
        if roll < 0.55 or is_boss:
            return Item(
                x,
                y,
                color=(46, 204, 113),
                item_type=Config.ITEM_TYPES["HEALING"],
                name="梦境血清",
                effect={"health": 25 if is_boss else 12},
            )
        if roll < 0.8:
            return Item(
                x,
                y,
                color=(52, 152, 219),
                item_type=Config.ITEM_TYPES["BUFF"],
                name="短时专注",
                effect={"fire_rate": 0.92},
            )
        return Item(
            x,
            y,
            color=(231, 76, 60),
            item_type=Config.ITEM_TYPES["WEAPON"],
            name="碎片增幅",
            effect={"damage": 2 if is_boss else 1},
        )
