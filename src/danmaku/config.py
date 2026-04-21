"""Boss 弹幕全局参数（供 DanmakuPatternController 使用）。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PatternParams:
    bullet_speed: float = 3.8
    ring_count: int = 18
    scatter_count: int = 16
    wave_rows: int = 7
    lockon_burst: int = 9
    spiral_bullets_per_tick: int = 4
    wave_spread: float = 0.42
    lockon_spread: float = 0.14
    spiral_arms: int = 5


@dataclass
class DanmakuGlobalConfig:
    pattern: PatternParams
    base_bullet_radius: int = 5

    @classmethod
    def default(cls) -> "DanmakuGlobalConfig":
        return cls(pattern=PatternParams(), base_bullet_radius=5)
