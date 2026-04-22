"""
房间类
管理房间生成、连接与内容（地图使用 DFS 回溯生成可遍历迷宫，与开题一致）
"""

from __future__ import annotations

import random
from collections import deque
from typing import Deque, List, Optional, Set, Tuple

import pygame
from src.config import Config
from src.enemy import Enemy

Coord = Tuple[int, int]
DIR_SPEC = [
    (-1, 0, "left", "right"),
    (1, 0, "right", "left"),
    (0, -1, "up", "down"),
    (0, 1, "down", "up"),
]


def _bfs_path(
    map_size: int, rooms: List["Room"], start: Coord, end: Coord
) -> Optional[List[Coord]]:
    if start == end:
        return [start]
    q: Deque[Tuple[int, int, List[Coord]]] = deque()
    q.append((start[0], start[1], [start]))
    seen: Set[Coord] = {start}
    while q:
        x, y, path = q.popleft()
        r = rooms[y * map_size + x]
        for dx, dy, a, b in DIR_SPEC:
            if not r.connections.get(a, False):
                continue
            nx, ny = x + dx, y + dy
            if 0 > nx or nx >= map_size or 0 > ny or ny >= map_size:
                continue
            nxt: Coord = (nx, ny)
            if nxt in seen:
                continue
            npath = path + [nxt]
            if nxt == end:
                return npath
            seen.add(nxt)
            q.append((nx, ny, npath))
    return None


class Room:
    """房间类"""

    def __init__(self, x, y, room_type="normal"):
        self.x = x
        self.y = y
        self.room_type = room_type

        self.connections = {
            "up": False,
            "down": False,
            "left": False,
            "right": False,
        }

        self.explored = False
        self.cleared = False
        self.enemies = []
        self.items = []
        self.npcs = []

        self.level_portal_active = False
        self.level_portal_rect: Optional[pygame.Rect] = None

    def generate_content(self, player, spawn_rng: Optional[random.Random] = None, dda=None):
        r = spawn_rng or random
        if self.room_type in [Config.ROOM_TYPES["START"], Config.ROOM_TYPES["END"]]:
            return
        if self.room_type == Config.ROOM_TYPES["BOSS"]:
            self._generate_boss()
        else:
            self._generate_normal_enemies(r, dda=dda)

    def _generate_normal_enemies(self, r: random.Random, dda=None) -> None:
        lo = int(Config.NORMAL_ENEMY_COUNT_MIN)
        hi = int(Config.NORMAL_ENEMY_COUNT_MAX)
        enemy_count = r.randint(lo, max(lo, hi))
        if dda is not None and hasattr(dda, "enemy_count_factor"):
            try:
                f = float(dda.enemy_count_factor())  # type: ignore[union-attr]
                enemy_count = int(round(enemy_count * f))
            except (TypeError, ValueError):
                pass
        enemy_count = max(lo, min(hi, enemy_count))
        for _ in range(enemy_count):
            enemy_type = r.choice(
                [
                    "tracker",
                    "shooter_single",
                    "shooter_laser",
                    "shooter_fan",
                    "elite_tracker",
                    "elite_shooter",
                    "rusher",
                ]
            )
            ex = r.randint(100, Config.SCREEN_WIDTH - 100)
            ey = r.randint(100, Config.SCREEN_HEIGHT - 100)
            self.enemies.append(Enemy(ex, ey, enemy_type))

    def _generate_boss(self) -> None:
        x = Config.SCREEN_WIDTH // 2
        y = Config.SCREEN_HEIGHT // 2
        self.enemies.append(Enemy(x, y, "boss"))

    def update(self, player):
        for enemy in self.enemies:
            enemy.update(player, 16)
        for npc in self.npcs:
            npc.update(player)
        if not self.cleared and len(self.enemies) == 0:
            self.cleared = True

    def render(self, screen):
        self._render_background(screen)
        self._render_level_portal(screen)
        self._render_doors(screen)
        self._render_items(screen)
        self._render_enemies(screen)
        self._render_npcs(screen)

    def _render_background(self, screen):
        for y in range(Config.SCREEN_HEIGHT):
            ratio = y / Config.SCREEN_HEIGHT
            color = (
                int(26 + ratio * 18),
                int(37 + ratio * 17),
                int(47 + ratio * 32),
            )
            pygame.draw.line(screen, color, (0, y), (Config.SCREEN_WIDTH, y))

    def _render_level_portal(self, screen) -> None:
        if not self.level_portal_active or self.level_portal_rect is None:
            return
        if self.room_type != Config.ROOM_TYPES["END"]:
            return
        rect = self.level_portal_rect
        pygame.draw.rect(
            screen, (200, 180, 40), rect, border_radius=6
        )
        pygame.draw.rect(
            screen, (255, 220, 80), rect, 2, border_radius=6
        )
        # 无字体依赖：提示由 game HUD / 近距交互负责

    def _render_doors(self, screen):
        door_size = 80
        door_margin = 10
        can_leave = self.cleared or self.room_type == Config.ROOM_TYPES["START"]
        if can_leave:
            door_color = (52, 152, 219)
        else:
            door_color = (100, 100, 100)

        if self.connections["up"]:
            pygame.draw.rect(
                screen,
                door_color,
                (Config.SCREEN_WIDTH // 2 - door_size // 2, 0, door_size, door_margin),
            )
        if self.connections["down"]:
            pygame.draw.rect(
                screen,
                door_color,
                (
                    Config.SCREEN_WIDTH // 2 - door_size // 2,
                    Config.SCREEN_HEIGHT - door_margin,
                    door_size,
                    door_margin,
                ),
            )
        if self.connections["left"]:
            pygame.draw.rect(
                screen,
                door_color,
                (0, Config.SCREEN_HEIGHT // 2 - door_size // 2, door_margin, door_size),
            )
        if self.connections["right"]:
            pygame.draw.rect(
                screen,
                door_color,
                (
                    Config.SCREEN_WIDTH - door_margin,
                    Config.SCREEN_HEIGHT // 2 - door_size // 2,
                    door_margin,
                    door_size,
                ),
            )

    def _render_items(self, screen):
        for item in self.items:
            pygame.draw.circle(
                screen, (243, 156, 18), (int(item.x), int(item.y)), 15
            )
            pygame.draw.circle(
                screen, item.color, (int(item.x), int(item.y)), 10
            )

    def _render_enemies(self, screen):
        for enemy in self.enemies:
            enemy.render(screen)

    def _render_npcs(self, screen):
        for npc in self.npcs:
            npc.render(screen)


class RoomManager:
    """房间管理器：DFS 迷宫、地图种子、楼层"""

    def __init__(self) -> None:
        self.rooms: List[Room] = []
        self.current_room: Optional[Room] = None
        self.current_position = {"x": 0, "y": 0}
        self.map_size = Config.MAP_SIZE
        self.map_gen_seed: Optional[int] = None
        self.current_floor: int = 1
        self._map_rng: random.Random = random.Random()

    @staticmethod
    def _get_room(rooms: List[Room], map_size: int, x: int, y: int) -> Optional[Room]:
        if x < 0 or x >= map_size or y < 0 or y >= map_size:
            return None
        return rooms[y * map_size + x]

    def _dfs_carve_maze(
        self, rooms: List[Room], map_size: int, rng: random.Random
    ) -> None:
        """在整幅网格上 DFS 回溯，生成连通、无回路的迷宫；再为房间保留类型赋值。"""
        for r in rooms:
            for k in r.connections:
                r.connections[k] = False

        cx, cy = rng.randrange(0, map_size), rng.randrange(0, map_size)
        stack: List[Coord] = [(cx, cy)]
        visited: Set[Coord] = {(cx, cy)}

        while stack:
            x, y = stack[-1]
            neighbors: List[Tuple[int, int, str, str]] = []
            for dx, dy, cdir, odir in DIR_SPEC:
                nx, ny = x + dx, y + dy
                if 0 <= nx < map_size and 0 <= ny < map_size and (nx, ny) not in visited:
                    neighbors.append((nx, ny, cdir, odir))
            if neighbors:
                nx, ny, cdir, odir = neighbors[rng.randrange(0, len(neighbors))]
                r1 = self._get_room(rooms, map_size, x, y)
                r2 = self._get_room(rooms, map_size, nx, ny)
                if r1 and r2:
                    r1.connections[cdir] = True
                    r2.connections[odir] = True
                visited.add((nx, ny))
                stack.append((nx, ny))
            else:
                stack.pop()

    def _apply_room_types(
        self, rooms: List[Room], map_size: int, rng: random.Random
    ) -> None:
        coords: List[Coord] = [
            (x, y) for y in range(map_size) for x in range(map_size)
        ]
        rng.shuffle(coords)
        start, end = coords[0], coords[1]
        for r in rooms:
            r.room_type = Config.ROOM_TYPES["NORMAL"]
        s_idx = self._get_room(rooms, map_size, start[0], start[1])
        e_idx = self._get_room(rooms, map_size, end[0], end[1])
        if s_idx:
            s_idx.room_type = Config.ROOM_TYPES["START"]
        if e_idx:
            e_idx.room_type = Config.ROOM_TYPES["END"]
        path = _bfs_path(map_size, rooms, start, end) or [start, end]
        internal = [c for c in path if c not in (start, end)]
        if internal:
            bx, by = internal[len(internal) // 2]
        else:
            pool = [c for c in coords[2:] if c not in (start, end)]
            if not pool:
                pool = [c for c in coords if c not in (start, end)]
            bx, by = pool[rng.randrange(0, len(pool))]
        br = self._get_room(rooms, map_size, bx, by)
        if br and br.room_type == Config.ROOM_TYPES["NORMAL"]:
            br.room_type = Config.ROOM_TYPES["BOSS"]

    def _setup_end_portals(self) -> None:
        w, h = 160, 40
        for r in self.rooms:
            r.level_portal_active = False
            r.level_portal_rect = None
        if self.current_floor >= int(Config.MAX_FLOOR):
            return
        for r in self.rooms:
            if r.room_type == Config.ROOM_TYPES["END"]:
                r.level_portal_active = True
                r.level_portal_rect = pygame.Rect(
                    (Config.SCREEN_WIDTH - w) // 2, Config.SCREEN_HEIGHT - 88, w, h
                )
                break

    def refresh_level_portals(self) -> None:
        """读档后重算终点房下楼传送区（不随 JSON 存具体 Rect）。"""
        self._setup_end_portals()

    def generate_map(self, seed: Optional[int] = None, floor: int = 1) -> None:
        """生成 5x5 一层地图：DFS 迷宫 + 类型分配；`seed` 相同时可复现同一层布局。"""
        if seed is None:
            self.map_gen_seed = random.randrange(0, 1 << 30)
        else:
            self.map_gen_seed = int(seed) & 0x7FFFFFFF
        self.current_floor = int(floor)
        self._map_rng = random.Random(self.map_gen_seed)
        rng = self._map_rng
        m = self.map_size

        self.rooms = []
        for y in range(m):
            for x in range(m):
                self.rooms.append(Room(x, y, Config.ROOM_TYPES["NORMAL"]))

        self._dfs_carve_maze(self.rooms, m, rng)
        self._apply_room_types(self.rooms, m, rng)
        self._setup_end_portals()

        # 进入点：起点格
        start_rc: Optional[Coord] = None
        for r in self.rooms:
            if r.room_type == Config.ROOM_TYPES["START"]:
                start_rc = (r.x, r.y)
                break
        if not start_rc:
            self.rooms[0].room_type = Config.ROOM_TYPES["START"]
            start_rc = (0, 0)

        self.current_position = {"x": start_rc[0], "y": start_rc[1]}
        self.current_room = self.get_room(start_rc[0], start_rc[1])
        if self.current_room:
            self.current_room.explored = True

    def descend_to_next_floor(self) -> bool:
        if self.current_floor >= int(Config.MAX_FLOOR):
            return False
        nxt = self.current_floor + 1
        s = (self.map_gen_seed or 0) * 1_000_003 + 17 * nxt
        new_seed = s & 0x7FFFFFFF
        self.generate_map(seed=new_seed, floor=nxt)
        return True

    def get_room(self, x, y):
        if x < 0 or x >= self.map_size or y < 0 or y >= self.map_size:
            return None
        return self.rooms[y * self.map_size + x]

    def transition_room(self, direction, dda=None) -> None:
        dx, dy = 0, 0
        if direction == "up":
            dy = -1
        elif direction == "down":
            dy = 1
        elif direction == "left":
            dx = -1
        elif direction == "right":
            dx = 1
        new_x = self.current_position["x"] + dx
        new_y = self.current_position["y"] + dy
        new_room = self.get_room(new_x, new_y)
        if not new_room:
            return
        self.current_position = {"x": new_x, "y": new_y}
        self.current_room = new_room
        new_room.explored = True
        if (not new_room.cleared) and len(new_room.enemies) == 0:
            if new_room.room_type not in [Config.ROOM_TYPES["START"], Config.ROOM_TYPES["END"]]:
                new_room.generate_content(None, self._map_rng, dda=dda)

    def update(self, player) -> None:
        if self.current_room:
            self.current_room.update(player)

    def render(self, screen) -> None:
        if self.current_room:
            self.current_room.render(screen)
