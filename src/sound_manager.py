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
        self._sound_dir = root / "assets" / "sounds"
        self._load_optional()

    def _load_optional(self) -> None:
        if not self._sound_dir.is_dir():
            return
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
            p = self._sound_dir / fname
            if p.is_file():
                try:
                    self._sounds[key] = pygame.mixer.Sound(str(p))
                except Exception:
                    pass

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
