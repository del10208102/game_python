"""敌弹对象池：1) Boss 用字典弹 `acquire`/`release`；2) JSON 普通敌弹用 Circle/Rect/Segment/Curve。"""

from __future__ import annotations

from typing import List, Union

from src.danmaku.enemy_bullet import (
    CircleEnemyBullet,
    CurvedLaserBullet,
    RectEnemyBullet,
    SegmentLaserBullet,
)


class EnemyBulletObjectPool:
    """统一池：兼顾 `BossDanmakuBridge` 的 dict 与 `pattern_json` 的强类型弹。"""

    def __init__(self, dict_size: int = 1200) -> None:
        self._free_dict: List[dict] = [{} for _ in range(dict_size)]
        self._cir: List[CircleEnemyBullet] = []
        self._rect: List[RectEnemyBullet] = []
        self._seg: List[SegmentLaserBullet] = []
        self._curv: List[CurvedLaserBullet] = []

    def acquire(self) -> dict:
        if self._free_dict:
            return self._free_dict.pop()
        return {}

    def acquire_circle(self) -> CircleEnemyBullet:
        if self._cir:
            return self._cir.pop()
        return CircleEnemyBullet()

    def acquire_rect(self) -> RectEnemyBullet:
        if self._rect:
            return self._rect.pop()
        return RectEnemyBullet()

    def acquire_segment(self) -> SegmentLaserBullet:
        if self._seg:
            return self._seg.pop()
        return SegmentLaserBullet()

    def acquire_curve(self) -> CurvedLaserBullet:
        if self._curv:
            return self._curv.pop()
        return CurvedLaserBullet()

    def release(self, bullet: Union[dict, CircleEnemyBullet, RectEnemyBullet, SegmentLaserBullet, CurvedLaserBullet]) -> None:
        if isinstance(bullet, dict):
            bullet.clear()
            self._free_dict.append(bullet)
            return
        if isinstance(bullet, CircleEnemyBullet):
            bullet.reset()
            self._cir.append(bullet)
            return
        if isinstance(bullet, RectEnemyBullet):
            bullet.reset()
            self._rect.append(bullet)
            return
        if isinstance(bullet, SegmentLaserBullet):
            bullet.reset()
            self._seg.append(bullet)
            return
        if isinstance(bullet, CurvedLaserBullet):
            bullet.reset()
            self._curv.append(bullet)
            return
