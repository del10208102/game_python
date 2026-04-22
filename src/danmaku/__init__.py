"""东方风 Boss 弹幕桥接：把 DanmakuPatternController 接到 Enemy.bullets（字典弹）。"""

from __future__ import annotations

from typing import Any

import pygame

from src.danmaku.config import DanmakuGlobalConfig, load_boss_danmaku_config
from src.danmaku.controller import DanmakuPatternController
from src.danmaku.enemy_bullet_pool import EnemyBulletObjectPool
from src.danmaku.kinematics import bullet_offscreen, update_bullet


class DifficultyScaler:
    """随 Boss 阶段略微提高子弹速度/密度。"""

    def __init__(self, enemy) -> None:
        self._enemy = enemy
        self.speed_mult = 1.0
        self.density_mult = 1.0

    def update(self, dt: float, player) -> None:
        bp = max(1, int(getattr(self._enemy, "boss_phase", 1) or 1))
        self.speed_mult = 0.82 + min(0.55, bp * 0.07)
        self.density_mult = 0.88 + min(0.65, bp * 0.09)


class BossDanmakuBridge:
    def __init__(self, enemy) -> None:
        self._enemy = enemy
        self.difficulty = DifficultyScaler(enemy)
        self._cfg, interval_ms = load_boss_danmaku_config()
        self._controller = DanmakuPatternController(self._cfg)
        self._pool = EnemyBulletObjectPool()
        self._fire_acc = 0.0
        self._interval_ms = float(max(120.0, interval_ms))
        self._sparks: list[dict[str, Any]] = []

    def update_fire(self, enemy, player, dt: float) -> None:
        self._fire_acc += float(dt)
        while self._fire_acc >= self._interval_ms:
            self._fire_acc -= self._interval_ms
            self._controller.tick(
                enemy,
                player,
                enemy.bullets,
                self._pool,
                max(1, int(enemy.boss_phase)),
                self.difficulty.speed_mult,
                self.difficulty.density_mult,
            )

    def update_bullets(self, enemy, player, dt: float) -> None:
        for b in enemy.bullets[:]:
            if not isinstance(b, dict):
                continue
            update_bullet(b, dt, player, 50)
            if b.get("_expired") or bullet_offscreen(b):
                try:
                    enemy.bullets.remove(b)
                except ValueError:
                    pass
                self._pool.release(b)

    def update_sparks(self, dt: float) -> None:
        t = float(dt)
        rest: list[dict[str, Any]] = []
        for s in self._sparks:
            s["life"] = float(s.get("life", 0)) - t
            if s["life"] > 0:
                rest.append(s)
        self._sparks = rest

    def release_bullet(self, bullet) -> None:
        if isinstance(bullet, dict):
            self._pool.release(bullet)

    def spawn_hit_spark(self, x: float, y: float) -> None:
        self._sparks.append({"x": x, "y": y, "life": 220.0})

    def render(self, screen: pygame.Surface) -> None:
        for b in self._enemy.bullets:
            if not isinstance(b, dict):
                continue
            col = b.get("color") or (255, 90, 120)
            r = int(b.get("radius", 4))
            x, y = int(b["x"]), int(b["y"])
            # 外圈柔光 + 内芯，便于 60Hz 下辨识轨迹层次（周报联调感）
            glow = (min(255, int(col[0] * 0.45 + 80)), min(255, int(col[1] * 0.45 + 50)), min(255, int(col[2] * 0.55 + 40)))
            pygame.draw.circle(screen, glow, (x, y), max(2, r + 2), 1)
            pygame.draw.circle(screen, col, (x, y), max(1, r))
        for s in self._sparks:
            a = max(0, min(200, int(s["life"])))
            pygame.draw.circle(
                screen, (255, 220, 160), (int(s["x"]), int(s["y"])), max(2, 4 + a // 60), 1
            )
