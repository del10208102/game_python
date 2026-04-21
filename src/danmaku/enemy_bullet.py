"""
敌弹基类与子类：判定写在子弹侧（东方式扩展）。
圆形先 AABB 预筛再精确距离；矩形用 AABB；激光用线段距离；曲线激光用点列折线。
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple

import pygame

from src.config import Config


def player_hitbox_center(player) -> Tuple[float, float]:
    return (
        player.x + player.width * 0.5,
        player.y + player.height * (2.0 / 3.0),
    )


def _aabb_circle_overlap(
    cx: float, cy: float, r: float, px: float, py: float, pr: float
) -> bool:
    """外接正方形粗测：弹与判定点外接框是否重叠。"""
    left, right = cx - r, cx + r
    top, bottom = cy - r, cy + r
    pl, prr = px - pr, px + pr
    pt, pbt = py - pr, py + pr
    return not (right < pl or left > prr or bottom < pt or top > pbt)


def _point_segment_distance(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    qx, qy = x1 + t * dx, y1 + t * dy
    return math.hypot(px - qx, py - qy)


class EnemyBullet(ABC):
    """敌弹抽象基类：update 负责运动；check_collision 负责判定。"""

    damage: float = 1.0

    @abstractmethod
    def update(self, dt_ms: float, player) -> None:
        pass

    @abstractmethod
    def check_collision(self, player) -> bool:
        pass

    @abstractmethod
    def is_offscreen(self) -> bool:
        pass

    def hit_fx_position(self) -> Tuple[float, float]:
        """命中特效坐标（子类可重写）。"""
        return (0.0, 0.0)

    def draw(self, screen: pygame.Surface, bullet_surface: Optional[pygame.Surface], color: Tuple[int, int, int]) -> None:
        """默认绘制：子类可重写。"""
        pass

    def reset(self) -> None:
        """对象池回收前重置。"""
        pass


class CircleEnemyBullet(EnemyBullet):
    """圆形判定弹：AABB 预筛 + 距离。"""

    __slots__ = (
        "x",
        "y",
        "dx",
        "dy",
        "damage",
        "radius",
        "age_ms",
        "movement",
        "movement_params",
        "base_angle",
        "color",
        "_trail",
    )

    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.dx = 0.0
        self.dy = 0.0
        self.damage = 1.0
        self.radius = 4
        self.age_ms = 0.0
        self.movement = "linear"
        self.movement_params: dict = {}
        self.base_angle = 0.0
        self.color = (255, 200, 200)
        self._trail: List[Tuple[float, float]] = []

    def reset(self) -> None:
        self._trail.clear()
        self.age_ms = 0.0

    def configure(
        self,
        x: float,
        y: float,
        dx: float,
        dy: float,
        damage: float,
        radius: int,
        movement: str,
        movement_params: Optional[dict],
        color: Tuple[int, int, int],
    ) -> None:
        self.x, self.y = x, y
        self.dx, self.dy = dx, dy
        self.damage = damage
        self.radius = max(1, int(radius))
        self.age_ms = 0.0
        self.movement = movement or "linear"
        self.movement_params = movement_params or {}
        self.base_angle = math.atan2(dy, dx)
        self.color = color
        self._trail.clear()

    def update(self, dt_ms: float, player) -> None:
        self.age_ms += dt_ms
        scale = max(0.25, dt_ms / 16.0)
        mp = self.movement_params

        if self.movement == "linear":
            pass

        elif self.movement == "sine":
            freq = float(mp.get("frequency", 0.03))
            amp = float(mp.get("amplitude", 2.5))
            ba = self.base_angle
            perp = ba + math.pi / 2
            t = self.age_ms * freq
            ox = math.cos(perp) * math.sin(t) * amp * scale
            oy = math.sin(perp) * math.sin(t) * amp * scale
            self.x += ox
            self.y += oy
            sp = math.hypot(self.dx, self.dy)
            self.dx = math.cos(ba) * sp
            self.dy = math.sin(ba) * sp

        elif self.movement == "spiral":
            turn = float(mp.get("turn_rate", 0.004)) * dt_ms
            c, s = math.cos(turn), math.sin(turn)
            ndx = self.dx * c - self.dy * s
            ndy = self.dx * s + self.dy * c
            self.dx, self.dy = ndx, ndy
            self.base_angle = math.atan2(self.dy, self.dx)

        elif self.movement == "snake":
            freq = float(mp.get("frequency", 0.04))
            amp = float(mp.get("amplitude", 3.0))
            ba = self.base_angle
            perp = ba + math.pi / 2
            t = self.age_ms * freq
            self.x += math.cos(perp) * math.cos(t) * amp * 0.08 * scale
            self.y += math.sin(perp) * math.cos(t) * amp * 0.08 * scale

        elif self.movement == "petal":
            k = float(mp.get("lobes", 3))
            omega = float(mp.get("omega", 0.003))
            ba = self.base_angle
            perp = ba + math.pi / 2
            t = self.age_ms * omega
            wobble = math.sin(k * t) * float(mp.get("petal_amp", 2.0))
            self.x += math.cos(perp) * wobble * 0.12 * scale
            self.y += math.sin(perp) * wobble * 0.12 * scale

        elif self.movement == "accel":
            rate = float(mp.get("rate", 1.0008))
            sp = math.hypot(self.dx, self.dy) * (rate ** (dt_ms / 16.0))
            ba = math.atan2(self.dy, self.dx)
            self.dx = math.cos(ba) * sp
            self.dy = math.sin(ba) * sp

        self.x += self.dx * scale
        self.y += self.dy * scale

        if len(self._trail) < 5 and int(self.age_ms) % 24 < int(dt_ms):
            self._trail.append((self.x, self.y))
            if len(self._trail) > 5:
                self._trail.pop(0)

    def check_collision(self, player) -> bool:
        px, py = player_hitbox_center(player)
        pr = float(getattr(player, "hitbox_radius", 5))
        if not _aabb_circle_overlap(self.x, self.y, float(self.radius), px, py, pr):
            return False
        return math.hypot(self.x - px, self.y - py) < float(self.radius) + pr

    def is_offscreen(self) -> bool:
        m = 64
        return (
            self.x < -m
            or self.x > Config.SCREEN_WIDTH + m
            or self.y < -m
            or self.y > Config.SCREEN_HEIGHT + m
        )

    def hit_fx_position(self) -> Tuple[float, float]:
        return (self.x, self.y)

    def draw(self, screen: pygame.Surface, bullet_surface: Optional[pygame.Surface], color: Tuple[int, int, int]) -> None:
        for tx, ty in self._trail:
            pygame.draw.circle(screen, color, (int(tx), int(ty)), max(1, self.radius - 1))
        if bullet_surface:
            r = bullet_surface.get_rect(center=(int(self.x), int(self.y)))
            screen.blit(bullet_surface, r)
        else:
            pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.radius)


class RectEnemyBullet(EnemyBullet):
    """小矩形判定（无开根）：用于极小弹或近似菱形弹。"""

    __slots__ = ("x", "y", "dx", "dy", "damage", "half_w", "half_h", "age_ms", "movement", "movement_params", "base_angle", "color")

    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.dx = 0.0
        self.dy = 0.0
        self.damage = 1.0
        self.half_w = 3.0
        self.half_h = 3.0
        self.age_ms = 0.0
        self.movement = "linear"
        self.movement_params = {}
        self.base_angle = 0.0
        self.color = (255, 220, 180)

    def reset(self) -> None:
        self.age_ms = 0.0

    def configure(
        self,
        x: float,
        y: float,
        dx: float,
        dy: float,
        damage: float,
        half_w: float,
        half_h: float,
        movement: str,
        movement_params: Optional[dict],
        color: Tuple[int, int, int],
    ) -> None:
        self.x, self.y = x, y
        self.dx, self.dy = dx, dy
        self.damage = damage
        self.half_w = max(0.5, half_w)
        self.half_h = max(0.5, half_h)
        self.age_ms = 0.0
        self.movement = movement or "linear"
        self.movement_params = movement_params or {}
        self.base_angle = math.atan2(dy, dx)
        self.color = color

    def update(self, dt_ms: float, player) -> None:
        self.age_ms += dt_ms
        scale = max(0.25, dt_ms / 16.0)
        if self.movement == "sine":
            mp = self.movement_params
            freq = float(mp.get("frequency", 0.03))
            amp = float(mp.get("amplitude", 2.0))
            ba = self.base_angle
            perp = ba + math.pi / 2
            t = self.age_ms * freq
            ox = math.cos(perp) * math.sin(t) * amp * scale
            oy = math.sin(perp) * math.sin(t) * amp * scale
            self.x += ox
            self.y += oy
        self.x += self.dx * scale
        self.y += self.dy * scale

    def check_collision(self, player) -> bool:
        px, py = player_hitbox_center(player)
        pr = float(getattr(player, "hitbox_radius", 5))
        if not _aabb_circle_overlap(self.x, self.y, max(self.half_w, self.half_h), px, py, pr):
            return False
        left, right = self.x - self.half_w, self.x + self.half_w
        top, bottom = self.y - self.half_h, self.y + self.half_h
        cpx = max(left, min(px, right))
        cpy = max(top, min(py, bottom))
        d = math.hypot(px - cpx, py - cpy)
        return d < pr

    def is_offscreen(self) -> bool:
        m = 64
        return (
            self.x < -m
            or self.x > Config.SCREEN_WIDTH + m
            or self.y < -m
            or self.y > Config.SCREEN_HEIGHT + m
        )

    def hit_fx_position(self) -> Tuple[float, float]:
        return (self.x, self.y)

    def draw(self, screen: pygame.Surface, bullet_surface: Optional[pygame.Surface], color: Tuple[int, int, int]) -> None:
        rw, rh = int(self.half_w * 2), int(self.half_h * 2)
        pygame.draw.rect(
            screen,
            color,
            (int(self.x - self.half_w), int(self.y - self.half_h), max(1, rw), max(1, rh)),
        )


class SegmentLaserBullet(EnemyBullet):
    """定向粗线段（胶囊近似）：用点到线段距离 + 半宽，适合短束 / 魔炮切片。"""

    __slots__ = (
        "x1",
        "y1",
        "x2",
        "y2",
        "half_width",
        "damage",
        "age_ms",
        "life_ms",
        "vx",
        "vy",
    )

    def __init__(self):
        self.x1 = self.y1 = self.x2 = self.y2 = 0.0
        self.half_width = 6.0
        self.damage = 1.0
        self.age_ms = 0.0
        self.life_ms = 400.0
        self.vx = self.vy = 0.0

    def reset(self) -> None:
        self.age_ms = 0.0

    def configure(
        self,
        x: float,
        y: float,
        angle: float,
        length: float,
        half_width: float,
        damage: float,
        life_ms: float,
        drift_vx: float,
        drift_vy: float,
    ) -> None:
        self.x1, self.y1 = x, y
        self.x2 = x + math.cos(angle) * length
        self.y2 = y + math.sin(angle) * length
        self.half_width = max(2.0, half_width)
        self.damage = damage
        self.age_ms = 0.0
        self.life_ms = life_ms
        self.vx, self.vy = drift_vx, drift_vy

    def update(self, dt_ms: float, player) -> None:
        self.age_ms += dt_ms
        scale = max(0.25, dt_ms / 16.0)
        self.x1 += self.vx * scale
        self.y1 += self.vy * scale
        self.x2 += self.vx * scale
        self.y2 += self.vy * scale

    def check_collision(self, player) -> bool:
        px, py = player_hitbox_center(player)
        pr = float(getattr(player, "hitbox_radius", 5))
        d = _point_segment_distance(px, py, self.x1, self.y1, self.x2, self.y2)
        return d < self.half_width + pr

    def is_offscreen(self) -> bool:
        if self.age_ms >= self.life_ms:
            return True
        m = 100
        return (
            max(self.x1, self.x2) < -m
            or min(self.x1, self.x2) > Config.SCREEN_WIDTH + m
            or max(self.y1, self.y2) < -m
            or min(self.y1, self.y2) > Config.SCREEN_HEIGHT + m
        )

    def hit_fx_position(self) -> Tuple[float, float]:
        return ((self.x1 + self.x2) * 0.5, (self.y1 + self.y2) * 0.5)

    def draw(self, screen: pygame.Surface, bullet_surface: Optional[pygame.Surface], color: Tuple[int, int, int]) -> None:
        pygame.draw.line(screen, color, (int(self.x1), int(self.y1)), (int(self.x2), int(self.y2)), max(2, int(self.half_width)))


class CurvedLaserBullet(EnemyBullet):
    """曲线激光：点序列 + 折线段距离判定（简化东方曲线激光）。"""

    __slots__ = ("points", "max_points", "damage", "half_width", "vx", "vy", "spawn_interval_ms", "_accum", "age_ms")

    def __init__(self):
        self.points: List[Tuple[float, float]] = []
        self.max_points = 32
        self.damage = 1.0
        self.half_width = 4.0
        self.vx = self.vy = 0.0
        self.spawn_interval_ms = 18.0
        self._accum = 0.0
        self.age_ms = 0.0

    def reset(self) -> None:
        self.points.clear()
        self._accum = 0.0
        self.age_ms = 0.0

    def configure(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        damage: float,
        half_width: float,
        max_points: int,
        spawn_interval_ms: float,
    ) -> None:
        self.points = [(x, y)]
        self.vx, self.vy = vx, vy
        self.damage = damage
        self.half_width = max(1.5, half_width)
        self.max_points = max(4, max_points)
        self.spawn_interval_ms = spawn_interval_ms
        self._accum = 0.0
        self.age_ms = 0.0

    def update(self, dt_ms: float, player) -> None:
        self.age_ms += dt_ms
        scale = max(0.25, dt_ms / 16.0)
        self._accum += dt_ms
        if not self.points:
            return
        lx, ly = self.points[-1]
        nx = lx + self.vx * scale
        ny = ly + self.vy * scale
        if self._accum >= self.spawn_interval_ms:
            self._accum = 0.0
            self.points.append((nx, ny))
            while len(self.points) > self.max_points:
                self.points.pop(0)
        else:
            self.points[-1] = (nx, ny)

    def check_collision(self, player) -> bool:
        if len(self.points) < 2:
            return False
        px, py = player_hitbox_center(player)
        pr = float(getattr(player, "hitbox_radius", 5))
        for i in range(len(self.points) - 1):
            x1, y1 = self.points[i]
            x2, y2 = self.points[i + 1]
            d = _point_segment_distance(px, py, x1, y1, x2, y2)
            if d < self.half_width + pr:
                return True
        return False

    def is_offscreen(self) -> bool:
        if not self.points:
            return True
        m = 120
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        return max(xs) < -m or min(xs) > Config.SCREEN_WIDTH + m or max(ys) < -m or min(ys) > Config.SCREEN_HEIGHT + m

    def hit_fx_position(self) -> Tuple[float, float]:
        if not self.points:
            return (0.0, 0.0)
        return self.points[-1]

    def draw(self, screen: pygame.Surface, bullet_surface: Optional[pygame.Surface], color: Tuple[int, int, int]) -> None:
        if len(self.points) >= 2:
            pygame.draw.lines(screen, color, False, [(int(a), int(b)) for a, b in self.points], max(2, int(self.half_width)))


def check_straight_laser_hit(
    enemy,
    player,
    laser_length: float = 500.0,
) -> bool:
    """敌人本体激光（非子弹列表）：线段距离，供 game 复用。"""
    sx = enemy.x + enemy.width * 0.5
    sy = enemy.y + enemy.height * 0.5
    ex = sx + math.cos(enemy.laser_direction) * laser_length
    ey = sy + math.sin(enemy.laser_direction) * laser_length
    px, py = player_hitbox_center(player)
    pr = float(getattr(player, "hitbox_radius", 5))
    d = _point_segment_distance(px, py, sx, sy, ex, ey)
    return d < pr + 3.0
