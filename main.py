"""入口：从项目根运行 python main.py"""

from __future__ import annotations

import pygame

from src.config import Config
from src.game import Game


def main() -> None:
    pygame.init()
    pygame.display.set_caption(Config.GAME_TITLE)
    screen = pygame.display.set_mode((Config.SCREEN_WIDTH, Config.SCREEN_HEIGHT))
    clock = pygame.time.Clock()
    game = Game(screen, clock)
    game.run()
    pygame.quit()


if __name__ == "__main__":
    main()
