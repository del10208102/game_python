"""音效管理：资源缺失时静默跳过，避免阻塞运行。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

import pygame

from src.config import Config


class SoundManager:
    def __init__(self) -> None:
        pygame.mixer.init()
        self._sounds: Dict[str, pygame.mixer.Sound] = {}
        self._channels: Dict[str, Any] = {}
        self._ambient: Optional[pygame.mixer.Sound] = None
        root = Path(Config.PROJECT_ROOT if hasattr(Config, "PROJECT_ROOT") else Path(__file__).resolve().parent.parent)
        # 开题/目录：sounds 为主，audio 为兼容路径（可放同等文件名）
        self._search_dirs: list[Path] = []
        for name in ("sounds", "audio"):
            d = root / "assets" / name
            if d.is_dir():
                self._search_dirs.append(d)
        if not self._search_dirs:
            self._search_dirs = [root / "assets" / "sounds"]
        self._load_optional()

    def _load_optional(self) -> None:
        mapping = {
            "button": "button.wav",
            "shoot": "shoot.wav",
            "death": "death.wav",
            "laser": "laser.wav",
            "pickup": "pickup.wav",
            "story_event": "story_event.wav",
            "story_dialog": "dialog.wav",
            "story_ambient": "ambient.wav",
        }
        for key, fname in mapping.items():
            if key in self._sounds:
                continue
            for base in self._search_dirs:
                p = base / fname
                if p.is_file():
                    try:
                        self._sounds[key] = pygame.mixer.Sound(str(p))
                    except Exception:
                        pass
                    break

    def _play(self, key: str, volume: float = 1.0) -> None:
        s = self._sounds.get(key)
        if not s:
            return
        try:
            ch = s.play()
            if ch:
                ch.set_volume(max(0.0, min(1.0, volume)))
        except Exception:
            pass

    def play_button_sound(self) -> None:
        self._play("button")

    def play_shoot_sound(self) -> None:
        self._play("shoot", 0.45)

    def play_death_sound(self) -> None:
        self._play("death", 0.5)

    def play_laser_sound(self) -> None:
        self._play("laser", 0.35)

    def play_pickup_sound(self) -> None:
        self._play("pickup", 0.55)

    def trigger_story_event(self, kind: str) -> None:
        if kind == "dialog":
            self._play("story_dialog", 0.25)
        elif kind == "ambient":
            self._ambient = self._sounds.get("story_ambient")
            if self._ambient:
                try:
                    self._ambient.play(loops=-1, fade_ms=120)
                except Exception:
                    pass
        else:
            self._play("story_event", 0.3)

    def update_story_sounds(self) -> None:
        return
