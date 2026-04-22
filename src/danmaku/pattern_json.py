"""
JSON 驱动的普通敌人弹幕参数：策划可改 JSON 而无需改引擎。
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.config import Config
from src.danmaku.enemy_bullet import (
    CircleEnemyBullet,
    CurvedLaserBullet,
    EnemyBullet,
    RectEnemyBullet,
    SegmentLaserBullet,
)
from src.danmaku.enemy_bullet_pool import EnemyBulletObjectPool


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def default_pattern_path() -> Path:
    return _project_root() / "assets" / "danmaku" / "enemy_patterns.json"


def load_pattern_data(path: Optional[Path] = None) -> Dict[str, Any]:
    p = path or default_pattern_path()
    if not p.is_file():
        p.parent.mkdir(parents=True, exist_ok=True)
        data = _builtin_pattern_data()
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return data
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def _builtin_pattern_data() -> Dict[str, Any]:
    return {
        "version": 1,
        "defaults": {"damage_scale": 1.0, "speed_scale": 1.0},
        "enemies": {
            "shooter_single": {
                "emit_interval_ms": 1200,
                "shot_groups": [
                    {
                        "repeat": 1,
                        "bullets": [
                            {
                                "count": 1,
                                "speed": 4.8,
                                "angle_mode": "to_player",
                                "movement": {"type": "linear"},
                                "hit": {"shape": "circle", "radius": 4},
                                "color": [255, 160, 140],
                            }
                        ],
                    }
                ],
            },
            "shooter_fan": {
                "emit_interval_ms": 1800,
                "shot_groups": [
                    {
                        "repeat": 1,
                        "bullets": [
                            {
                                "count": 5,
                                "spread": 0.55,
                                "speed": 3.9,
                                "angle_mode": "to_player",
                                "movement": {"type": "sine", "frequency": 0.022, "amplitude": 2.8},
                                "hit": {"shape": "circle", "radius": 3},
                                "color": [220, 160, 255],
                            }
                        ],
                    }
                ],
            },
            "shooter_laser": {"emit_interval_ms": 2000, "shot_groups": []},
        },
    }


def _tuple_color(c: Any, fallback: Tuple[int, int, int]) -> Tuple[int, int, int]:
    if isinstance(c, (list, tuple)) and len(c) >= 3:
        return (int(c[0]), int(c[1]), int(c[2]))
    return fallback


def _resolve_base_angle(
    enemy, player, angle_mode: str, offset_angle: float, index: int, count: int, spread: float
) -> float:
    cx = enemy.x + enemy.width * 0.5
    cy = enemy.y + enemy.height * 0.5
    px = player.x + player.width * 0.5
    py = player.y + player.height * (2.0 / 3.0)
    aim = math.atan2(py - cy, px - cx)
    if angle_mode == "to_player":
        if count <= 1:
            return aim + offset_angle
        step = spread / max(1, count - 1)
        t = index - (count - 1) / 2.0
        return aim + t * step + offset_angle
    if angle_mode == "fixed":
        return float(offset_angle)
    if angle_mode == "ring":
        return (index / max(1, count)) * math.pi * 2 + offset_angle
    return aim


def spawn_bullets_from_group(
    enemy,
    player,
    group: Dict[str, Any],
    pool: EnemyBulletObjectPool,
    out: List[EnemyBullet],
    damage: float,
    defaults: Dict[str, Any],
) -> None:
    dmg_scale = float(defaults.get("damage_scale", 1.0))
    spd_scale = float(defaults.get("speed_scale", 1.0))
    d = damage * dmg_scale

    for spec in group.get("bullets", []):
        stype = spec.get("type", "orb")
        if stype == "segment_laser":
            _spawn_segment(enemy, player, spec, pool, out, d, spd_scale)
            continue
        if stype == "curved_laser":
            _spawn_curve(enemy, player, spec, pool, out, d, spd_scale)
            continue

        count = max(1, int(spec.get("count", 1)))
        spread = float(spec.get("spread", 0.4))
        speed = float(spec.get("speed", Config.BULLET_SPEED * 0.75)) * spd_scale
        angle_mode = spec.get("angle_mode", "to_player")
        offset_angle = float(spec.get("offset_angle", 0.0))
        movement = spec.get("movement") or {"type": "linear"}
        mtype = movement.get("type", "linear")
        mparams = {k: v for k, v in movement.items() if k != "type"}
        hit = spec.get("hit") or {"shape": "circle", "radius": 4}
        color = _tuple_color(spec.get("color"), (255, 200, 200))

        cx = enemy.x + enemy.width * 0.5
        cy = enemy.y + enemy.height * 0.5

        for i in range(count):
            ang = _resolve_base_angle(enemy, player, angle_mode, offset_angle, i, count, spread)
            dx = math.cos(ang) * speed
            dy = math.sin(ang) * speed
            shape = hit.get("shape", "circle")

            if shape == "rect":
                b = pool.acquire_rect()
                half_w = float(hit.get("half_w", 3))
                half_h = float(hit.get("half_h", 3))
                b.configure(cx, cy, dx, dy, d, half_w, half_h, mtype, mparams, color)
                out.append(b)
            else:
                b = pool.acquire_circle()
                rad = int(hit.get("radius", 4))
                b.configure(cx, cy, dx, dy, d, rad, mtype, mparams, color)
                out.append(b)


def _spawn_segment(
    enemy, player, spec: Dict[str, Any], pool: EnemyBulletObjectPool, out: List[EnemyBullet], damage: float, spd_scale: float
) -> None:
    cx = enemy.x + enemy.width * 0.5
    cy = enemy.y + enemy.height * 0.5
    px = player.x + player.width * 0.5
    py = player.y + player.height * (2.0 / 3.0)
    angle = spec.get("angle", "to_player")
    if angle == "to_player":
        ang = math.atan2(py - cy, px - cx)
    else:
        ang = float(angle)
    length = float(spec.get("length", 120)) * spd_scale
    half_w = float(spec.get("half_width", 8))
    life = float(spec.get("life_ms", 380))
    drift = spec.get("drift", [0.0, 0.0])
    b = pool.acquire_segment()
    b.configure(cx, cy, ang, length, half_w, damage, life, float(drift[0]), float(drift[1]))
    out.append(b)


def _spawn_curve(
    enemy, player, spec: Dict[str, Any], pool: EnemyBulletObjectPool, out: List[EnemyBullet], damage: float, spd_scale: float
) -> None:
    cx = enemy.x + enemy.width * 0.5
    cy = enemy.y + enemy.height * 0.5
    px = player.x + player.width * 0.5
    py = player.y + player.height * (2.0 / 3.0)
    ang = math.atan2(py - cy, px - cx) if spec.get("aim_player", True) else float(spec.get("angle", 0))
    sp = float(spec.get("speed", 4.0)) * spd_scale
    vx, vy = math.cos(ang) * sp, math.sin(ang) * sp
    b = pool.acquire_curve()
    b.configure(
        cx,
        cy,
        vx,
        vy,
        damage,
        float(spec.get("half_width", 5)),
        int(spec.get("max_points", 36)),
        float(spec.get("spawn_interval_ms", 16)),
    )
    out.append(b)


def _pattern_key_for(enemy_type: str, enemies_cfg: Dict[str, Any]) -> str:
    if enemy_type in enemies_cfg:
        return enemy_type
    if enemy_type == "elite_shooter":
        return "shooter_single"
    return enemy_type


def emit_pattern_for_enemy(
    enemy,
    player,
    pattern_data: Dict[str, Any],
    pool: EnemyBulletObjectPool,
    bullets: List[EnemyBullet],
) -> None:
    enemies_cfg = pattern_data.get("enemies") or {}
    key = _pattern_key_for(enemy.enemy_type, enemies_cfg)
    cfg = enemies_cfg.get(key)
    if not cfg:
        return
    defaults = pattern_data.get("defaults") or {}
    for group in cfg.get("shot_groups", []):
        repeat = max(1, int(group.get("repeat", 1)))
        for _ in range(repeat):
            spawn_bullets_from_group(enemy, player, group, pool, bullets, enemy.damage, defaults)


def get_emit_interval_ms(enemy_type: str, pattern_data: Dict[str, Any], fallback: int) -> int:
    ec = pattern_data.get("enemies") or {}
    k = _pattern_key_for(enemy_type, ec)
    cfg = ec.get(k)
    if not cfg:
        return fallback
    return int(cfg.get("emit_interval_ms", fallback))
