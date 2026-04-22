"""Boss 弹幕全局参数（供 DanmakuPatternController 使用）。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Tuple

from src.config import Config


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


def _boss_config_path() -> Path:
    return Config.PROJECT_ROOT / "assets" / "danmaku" / "boss_danmaku_config.json"


def load_boss_danmaku_config() -> Tuple[DanmakuGlobalConfig, float]:
    """从 JSON 加载 Boss 弹幕参数与基础发弹间隔（对象池与 pattern 仍由 bridge 维护）。"""
    p = _boss_config_path()
    if not p.is_file():
        p.parent.mkdir(parents=True, exist_ok=True)
        cfg, ms = default_boss_danmaku_tuples()
        with open(p, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "version": 1,
                    "fire_interval_ms": ms,
                    "base_bullet_radius": cfg.base_bullet_radius,
                    "pattern": {
                        "bullet_speed": cfg.pattern.bullet_speed,
                        "ring_count": cfg.pattern.ring_count,
                        "scatter_count": cfg.pattern.scatter_count,
                        "wave_rows": cfg.pattern.wave_rows,
                        "lockon_burst": cfg.pattern.lockon_burst,
                        "spiral_bullets_per_tick": cfg.pattern.spiral_bullets_per_tick,
                        "wave_spread": cfg.pattern.wave_spread,
                        "lockon_spread": cfg.pattern.lockon_spread,
                        "spiral_arms": cfg.pattern.spiral_arms,
                    },
                },
                f,
                ensure_ascii=False,
                indent=2,
            )
        return cfg, float(ms)
    with open(p, "r", encoding="utf-8") as f:
        data: Dict[str, Any] = json.load(f)
    pr = data.get("pattern") or {}
    pat = PatternParams(
        bullet_speed=float(pr.get("bullet_speed", 3.8)),
        ring_count=int(pr.get("ring_count", 18)),
        scatter_count=int(pr.get("scatter_count", 16)),
        wave_rows=int(pr.get("wave_rows", 7)),
        lockon_burst=int(pr.get("lockon_burst", 9)),
        spiral_bullets_per_tick=int(pr.get("spiral_bullets_per_tick", 4)),
        wave_spread=float(pr.get("wave_spread", 0.42)),
        lockon_spread=float(pr.get("lockon_spread", 0.14)),
        spiral_arms=int(pr.get("spiral_arms", 5)),
    )
    cfg = DanmakuGlobalConfig(
        pattern=pat, base_bullet_radius=int(data.get("base_bullet_radius", 5) or 5)
    )
    return cfg, float(data.get("fire_interval_ms", 380) or 380)


def default_boss_danmaku_tuples() -> Tuple[DanmakuGlobalConfig, float]:
    c = DanmakuGlobalConfig.default()
    return c, 380.0
