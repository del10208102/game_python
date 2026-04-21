"""
五种核心弹幕样式：环形扩散、螺旋追踪、定向波状、随机散射、锁定追踪。
"""

from __future__ import annotations

import math
import random
from typing import Any, Callable, Dict, List, Tuple

from src.danmaku.kinematics import hue_shift_color


def _enemy_center(enemy) -> Tuple[float, float]:
    return enemy.x + enemy.width * 0.5, enemy.y + enemy.height * 0.5


def _append_bullet(
    pool,
    bullets: List[Dict[str, Any]],
    payload: Dict[str, Any],
) -> None:
    b = pool.acquire()
    b.update(payload)
    bullets.append(b)


def emit_ring_spread(
    enemy,
    player,
    bullets: List[Dict[str, Any]],
    pool,
    speed: float,
    count: int,
    damage: float,
    radius: int,
    sprite_key: str,
    base_angle: float = 0.0,
    color_base: Tuple[int, int, int] = (255, 120, 160),
    movement: str = "linear",
) -> None:
    cx, cy = _enemy_center(enemy)
    n = max(6, int(count))
    for i in range(n):
        ang = base_angle + (i / n) * math.pi * 2
        col = hue_shift_color(color_base, i * 40, 0.25)
        _append_bullet(
            pool,
            bullets,
            {
                "x": cx,
                "y": cy,
                "dx": math.cos(ang) * speed,
                "dy": math.sin(ang) * speed,
                "damage": damage,
                "radius": radius,
                "movement": movement,
                "age_ms": 0.0,
                "trail": [],
                "color": col,
                "sprite_key": sprite_key,
                "base_speed": speed,
            },
        )


def emit_spiral_track(
    enemy,
    player,
    bullets: List[Dict[str, Any]],
    pool,
    speed: float,
    arms: int,
    shots: int,
    phase: float,
    damage: float,
    radius: int,
    sprite_key: str,
) -> None:
    cx, cy = _enemy_center(enemy)
    arms = max(1, int(arms))
    for a in range(arms):
        base = phase + (a / arms) * math.pi * 2
        for k in range(max(1, int(shots))):
            ang = base + k * 0.35
            col = hue_shift_color((200, 220, 255), int(phase * 80) + k * 30, 0.2)
            _append_bullet(
                pool,
                bullets,
                {
                    "x": cx,
                    "y": cy,
                    "dx": math.cos(ang) * speed,
                    "dy": math.sin(ang) * speed,
                    "damage": damage,
                    "radius": radius,
                    "movement": "spiral_track",
                    "spiral_turn": 0.0038,
                    "homing_pull": 0.014,
                    "speed_cap_mult": 1.32,
                    "age_ms": 0.0,
                    "trail": [],
                    "color": col,
                    "sprite_key": sprite_key,
                    "base_speed": speed,
                },
            )


def emit_directional_wave(
    enemy,
    player,
    bullets: List[Dict[str, Any]],
    pool,
    speed: float,
    rows: int,
    spread: float,
    damage: float,
    radius: int,
    sprite_key: str,
) -> None:
    cx, cy = _enemy_center(enemy)
    px = player.x + player.width * 0.5
    py = player.y + player.height * (2.0 / 3.0)
    aim = math.atan2(py - cy, px - cx)
    rows = max(3, int(rows))
    for i in range(rows):
        t = (i - (rows - 1) / 2) / max(1, (rows - 1) / 2) if rows > 1 else 0
        ang = aim + t * spread
        col = hue_shift_color((255, 200, 120), i * 50, 0.22)
        _append_bullet(
            pool,
            bullets,
            {
                "x": cx,
                "y": cy,
                "dx": math.cos(ang) * speed,
                "dy": math.sin(ang) * speed,
                "damage": damage,
                "radius": radius,
                "movement": "wave",
                "base_angle": ang,
                "base_speed": speed,
                "wave_freq": 0.011 + i * 0.0006,
                "wave_amp": 2.0 + abs(t) * 1.2,
                "age_ms": 0.0,
                "trail": [],
                "color": col,
                "sprite_key": sprite_key,
            },
        )


def emit_random_scatter(
    enemy,
    player,
    bullets: List[Dict[str, Any]],
    pool,
    speed_min: float,
    speed_max: float,
    count: int,
    damage: float,
    radius: int,
    sprite_key: str,
) -> None:
    cx, cy = _enemy_center(enemy)
    n = max(8, int(count))
    for _ in range(n):
        ang = random.uniform(0, math.pi * 2)
        sp = random.uniform(speed_min, speed_max)
        col = (
            random.randint(200, 255),
            random.randint(120, 220),
            random.randint(140, 255),
        )
        _append_bullet(
            pool,
            bullets,
            {
                "x": cx + random.uniform(-6, 6),
                "y": cy + random.uniform(-6, 6),
                "dx": math.cos(ang) * sp,
                "dy": math.sin(ang) * sp,
                "damage": damage,
                "radius": radius,
                "movement": "accelerating",
                "accel": random.uniform(0.0008, 0.0022),
                "age_ms": 0.0,
                "trail": [],
                "color": col,
                "sprite_key": sprite_key,
            },
        )


def emit_lockon_burst(
    enemy,
    player,
    bullets: List[Dict[str, Any]],
    pool,
    speed: float,
    burst: int,
    spread: float,
    damage: float,
    radius: int,
    sprite_key: str,
) -> None:
    cx, cy = _enemy_center(enemy)
    px = player.x + player.width * 0.5
    py = player.y + player.height * (2.0 / 3.0)
    aim = math.atan2(py - cy, px - cx)
    b = max(3, int(burst))
    for i in range(b):
        off = (i - (b - 1) / 2) * spread / max(1, b)
        ang = aim + off
        col = hue_shift_color((255, 80, 90), i * 35, 0.3)
        _append_bullet(
            pool,
            bullets,
            {
                "x": cx,
                "y": cy,
                "dx": math.cos(ang) * speed,
                "dy": math.sin(ang) * speed,
                "damage": damage,
                "radius": radius,
                "movement": "homing",
                "base_speed": speed,
                "turn_cap": 0.052,
                "age_ms": 0.0,
                "trail": [],
                "color": col,
                "sprite_key": sprite_key,
            },
        )


PATTERN_EMITTERS: Dict[str, Callable[..., None]] = {
    "ring_spread": emit_ring_spread,
    "spiral_track": emit_spiral_track,
    "directional_wave": emit_directional_wave,
    "random_scatter": emit_random_scatter,
    "lockon_burst": emit_lockon_burst,
}


def emit_named_pattern(name: str, *args, **kwargs) -> None:
    fn = PATTERN_EMITTERS.get(name)
    if fn is None:
        from src.danmaku.config import get_custom_pattern

        fn = get_custom_pattern(name)
    if fn is None:
        return
    fn(*args, **kwargs)
