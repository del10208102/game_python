"""
子弹运动学（Boss 字典弹 `update_bullet`）：

linear / spiral_track / wave / homing / accelerating / legacy_*。
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

from src.config import Config


def _clamp_screen_margin(x: float, y: float, margin: int = 80) -> bool:
    return (
        x < -margin
        or x > Config.SCREEN_WIDTH + margin
        or y < -margin
        or y > Config.SCREEN_HEIGHT + margin
    )


def _rotate_vec(dx: float, dy: float, omega: float) -> Tuple[float, float]:
    ca, sa = math.cos(omega), math.sin(omega)
    return dx * ca - dy * sa, dx * sa + dy * ca


def update_bullet(
    bullet: Dict[str, Any],
    dt_ms: float,
    player,
    trail_interval_ms: int,
) -> None:
    movement = bullet.get("movement", "linear")
    bullet["age_ms"] = bullet.get("age_ms", 0.0) + dt_ms

    px = player.x + player.width * 0.5
    py = player.y + player.height * (2.0 / 3.0)

    if movement == "spiral_track":
        turn = bullet.get("spiral_turn", 0.0042) * dt_ms
        bullet["dx"], bullet["dy"] = _rotate_vec(bullet["dx"], bullet["dy"], turn)
        hx = px - bullet["x"]
        hy = py - bullet["y"]
        dist = math.hypot(hx, hy) or 1.0
        pull = bullet.get("homing_pull", 0.018) * (dt_ms / 16.0)
        bullet["dx"] += (hx / dist) * pull * abs(bullet.get("base_speed", 4.0))
        bullet["dy"] += (hy / dist) * pull * abs(bullet.get("base_speed", 4.0))
        sp = math.hypot(bullet["dx"], bullet["dy"]) or 1.0
        cap = abs(bullet.get("base_speed", 4.0)) * bullet.get("speed_cap_mult", 1.35)
        if sp > cap:
            f = cap / sp
            bullet["dx"] *= f
            bullet["dy"] *= f

    elif movement == "wave":
        base_angle = bullet.get("base_angle", math.atan2(bullet["dy"], bullet["dx"]))
        speed = bullet.get("base_speed", 4.0)
        t = bullet["age_ms"] * bullet.get("wave_freq", 0.012)
        amp = bullet.get("wave_amp", 2.4)
        perp = base_angle + math.pi / 2
        ox = math.cos(perp) * math.sin(t) * amp * (dt_ms / 16.0)
        oy = math.sin(perp) * math.sin(t) * amp * (dt_ms / 16.0)
        bullet["x"] += ox
        bullet["y"] += oy
        bullet["dx"] = math.cos(base_angle) * speed
        bullet["dy"] = math.sin(base_angle) * speed

    elif movement == "homing":
        hx = px - bullet["x"]
        hy = py - bullet["y"]
        dist = math.hypot(hx, hy) or 1.0
        cur = math.atan2(bullet["dy"], bullet["dx"])
        target = math.atan2(hy, hx)
        turn_cap = bullet.get("turn_cap", 0.045) * (dt_ms / 16.0)
        diff = (target - cur + math.pi * 3) % (math.pi * 2) - math.pi
        diff = max(-turn_cap, min(turn_cap, diff))
        new_a = cur + diff
        sp = bullet.get("base_speed", math.hypot(bullet["dx"], bullet["dy"]) or 4.0)
        bullet["dx"] = math.cos(new_a) * sp
        bullet["dy"] = math.sin(new_a) * sp

    elif movement == "accelerating":
        sp = math.hypot(bullet["dx"], bullet["dy"])
        sp *= 1.0 + bullet.get("accel", 0.0018) * dt_ms
        ang = math.atan2(bullet["dy"], bullet["dx"])
        bullet["dx"] = math.cos(ang) * sp
        bullet["dy"] = math.sin(ang) * sp

    elif movement == "legacy_spiral":
        ang = bullet["age_ms"] * 0.05
        sp = math.hypot(bullet["dx"], bullet["dy"]) or 1.0
        bullet["dx"] = math.cos(ang) * sp
        bullet["dy"] = math.sin(ang) * sp

    elif movement == "legacy_sinusoidal":
        t = bullet["age_ms"] * 0.03
        bullet["dy"] += math.sin(t) * 2.0 * (dt_ms / 16.0)

    bullet["x"] += bullet["dx"] * (dt_ms / 16.0)
    bullet["y"] += bullet["dy"] * (dt_ms / 16.0)

    # 拖尾采样
    last_t = bullet.get("_trail_accum", 0.0) + dt_ms
    bullet["_trail_accum"] = last_t
    if last_t >= trail_interval_ms:
        bullet["_trail_accum"] = 0.0
        trail: List[Tuple[float, float]] = bullet.get("trail", [])
        trail.append((bullet["x"], bullet["y"]))
        maxp = bullet.get("trail_max", 6)
        while len(trail) > maxp:
            trail.pop(0)
        bullet["trail"] = trail

    life = bullet.get("life_ms")
    if life is not None and bullet["age_ms"] >= life:
        bullet["_expired"] = True


def bullet_offscreen(bullet: Dict[str, Any]) -> bool:
    return _clamp_screen_margin(bullet["x"], bullet["y"])


def hue_shift_color(base: Tuple[int, int, int], age_ms: float, speed: float) -> Tuple[int, int, int]:
    r, g, b = base
    shift = int((age_ms * speed) % 360)
    # 简易色相旋转近似
    if shift < 120:
        t = shift / 120.0
        return (int(r + (255 - r) * t * 0.15), int(g * (1 - 0.1 * t)), b)
    if shift < 240:
        t = (shift - 120) / 120.0
        return (int(255 - 40 * t), int(g + (255 - g) * 0.12 * t), int(b + 30 * t))
    t = (shift - 240) / 120.0
    return (int(200 + 55 * t), g, int(255 - 80 * t))
