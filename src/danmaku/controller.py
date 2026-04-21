"""
弹幕模式控制器：按 Boss 阶段切换组合，支持串行/混合发弹。
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.danmaku import patterns
from src.danmaku.config import DanmakuGlobalConfig


class DanmakuPatternController:
    """驱动多种弹幕样式轮换与叠加。"""

    def __init__(self, cfg: DanmakuGlobalConfig):
        self.cfg = cfg
        self._pattern_timer_ms = 0.0
        self._spiral_phase = 0.0
        self._ring_spin = 0.0
        self._combo_step = 0

    def reset(self) -> None:
        self._pattern_timer_ms = 0.0
        self._spiral_phase = 0.0
        self._ring_spin = 0.0
        self._combo_step = 0

    def tick(
        self,
        enemy,
        player,
        bullets: List[Dict[str, Any]],
        pool,
        boss_phase: int,
        speed_mult: float,
        density_mult: float,
    ) -> None:
        p = self.cfg.pattern
        base_speed = p.bullet_speed * speed_mult
        ring_n = int(p.ring_count * density_mult)
        scatter_n = int(p.scatter_count * density_mult)
        wave_rows = max(3, int(p.wave_rows * min(1.2, density_mult)))
        lock_n = max(3, int(p.lockon_burst * density_mult))
        spiral_shots = max(1, int(p.spiral_bullets_per_tick * min(1.3, density_mult)))

        dmg = getattr(enemy, "damage", 1)
        rad = self.cfg.base_bullet_radius
        sk = "round"

        # 阶段越高，越倾向复合弹幕
        if boss_phase <= 1:
            patterns.emit_ring_spread(
                enemy, player, bullets, pool, base_speed * 0.85, ring_n, dmg, rad, sk,
                base_angle=self._ring_spin,
            )
            self._ring_spin += 0.08
        elif boss_phase == 2:
            patterns.emit_spiral_track(
                enemy, player, bullets, pool, base_speed * 0.9, p.spiral_arms, spiral_shots,
                self._spiral_phase, dmg, rad, sk,
            )
            self._spiral_phase += 0.45
        elif boss_phase == 3:
            patterns.emit_directional_wave(
                enemy, player, bullets, pool, base_speed * 0.95, wave_rows, p.wave_spread, dmg, rad, sk,
            )
        elif boss_phase == 4:
            patterns.emit_random_scatter(
                enemy, player, bullets, pool, base_speed * 0.55, base_speed * 1.05, scatter_n, dmg, rad, "shard",
            )
        elif boss_phase == 5:
            patterns.emit_lockon_burst(
                enemy, player, bullets, pool, base_speed * 0.88, lock_n, p.lockon_spread, dmg, rad, sk,
            )
        else:
            self._emit_combo(enemy, player, bullets, pool, boss_phase, base_speed, ring_n, scatter_n, dmg, rad)

    def _emit_combo(
        self,
        enemy,
        player,
        bullets: List[Dict[str, Any]],
        pool,
        boss_phase: int,
        base_speed: float,
        ring_n: int,
        scatter_n: int,
        dmg: float,
        rad: int,
    ) -> None:
        step = self._combo_step % 4
        self._combo_step += 1
        if step == 0:
            patterns.emit_ring_spread(
                enemy, player, bullets, pool, base_speed * 0.75, max(12, ring_n // 2), dmg, rad, "round",
                base_angle=self._ring_spin,
            )
            self._ring_spin += 0.12
        elif step == 1:
            patterns.emit_spiral_track(
                enemy, player, bullets, pool, base_speed, 3, 4, self._spiral_phase, dmg, rad, "shard",
            )
            self._spiral_phase += 0.5
        elif step == 2:
            patterns.emit_directional_wave(
                enemy, player, bullets, pool, base_speed * 0.92, 7, 0.42, dmg, rad, "round",
            )
        else:
            patterns.emit_lockon_burst(
                enemy, player, bullets, pool, base_speed * 0.9, max(6, int(9 * 0.8)), 0.14, dmg, rad, "round",
            )
            patterns.emit_random_scatter(
                enemy, player, bullets, pool, base_speed * 0.5, base_speed, max(6, scatter_n // 2), dmg, rad, "shard",
            )
