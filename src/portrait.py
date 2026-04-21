"""立绘资源：无图片时返回 None，界面会跳过绘制。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

import pygame

from src.config import Config


class PortraitImage:
    def __init__(self, name: str, surface: pygame.Surface) -> None:
        self.name = name
        self._surface = surface

    def get_scaled_image(self, max_width: int, max_height: int) -> pygame.Surface:
        w, h = self._surface.get_size()
        if w <= 0 or h <= 0:
            return self._surface
        scale = min(max_width / w, max_height / h, 1.0)
        nw = max(1, int(w * scale))
        nh = max(1, int(h * scale))
        return pygame.transform.smoothscale(self._surface, (nw, nh))


class PortraitManager:
    def __init__(self) -> None:
        self._portraits: List[PortraitImage] = []
        self._index = 0
        root = Path(Config.PROJECT_ROOT)
        pd = root / "assets" / "portraits"
        if pd.is_dir():
            for fn in sorted(os.listdir(pd)):
                if fn.lower().endswith((".png", ".jpg", ".webp")):
                    try:
                        surf = pygame.image.load(str(pd / fn)).convert_alpha()
                        self._portraits.append(PortraitImage(fn.rsplit(".", 1)[0], surf))
                    except Exception:
                        pass

    def get_current_portrait(self) -> Optional[PortraitImage]:
        if not self._portraits:
            return None
        self._index %= len(self._portraits)
        return self._portraits[self._index]

    def get_portrait(self, name: str) -> Optional[PortraitImage]:
        for p in self._portraits:
            if p.name == name:
                return p
        return None

    def next_portrait(self) -> None:
        if self._portraits:
            self._index = (self._index + 1) % len(self._portraits)

    def prev_portrait(self) -> None:
        if self._portraits:
            self._index = (self._index - 1) % len(self._portraits)
