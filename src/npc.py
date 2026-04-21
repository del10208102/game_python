"""简单 NPC：对话队列 + 站立占位渲染。"""

from __future__ import annotations

import pygame

from src.config import Config


class NPC:
    def __init__(self, x: float, y: float, npc_id: str = "default") -> None:
        self.x = x - 14
        self.y = y - 14
        self.width = 28
        self.height = 28
        self.interactive = True
        self._lines = ["……你终于来了。", "前方的弹幕不会留情。", "祝你好运。"]
        self._idx = -1
        self._show = False

    def start_dialogue(self) -> None:
        self._idx = 0
        self._show = True

    def is_showing_dialogue(self) -> bool:
        return self._show and 0 <= self._idx < len(self._lines)

    def get_current_dialogue(self) -> str:
        if self.is_showing_dialogue():
            return self._lines[self._idx]
        return ""

    def next_dialogue(self) -> None:
        if self._show:
            self._idx += 1
            if self._idx >= len(self._lines):
                self._show = False

    def update(self, player) -> None:
        return

    def render(self, screen: pygame.Surface) -> None:
        pygame.draw.circle(
            screen, (120, 200, 160), (int(self.x + self.width / 2), int(self.y + self.height / 2)), 16, 2
        )
        pygame.draw.circle(
            screen, Config.COLORS["LIGHT_GRAY"],
            (int(self.x + self.width / 2), int(self.y + self.height / 2)), 12,
        )
