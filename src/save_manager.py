"""全游戏存档：玩家、地图房间状态、敌人与掉落物（与周报「一键存读」对齐）。"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.config import Config
from src.enemy import Enemy
from src.item import Item
from src.npc import NPC
from src.world_state import NarrativeWorld
def _item_to_dict(it: Item) -> Dict[str, Any]:
    return {
        "x": it.x,
        "y": it.y,
        "width": it.width,
        "height": it.height,
        "radius": it.radius,
        "color": list(it.color),
        "item_type": it.item_type,
        "name": it.name,
        "effect": dict(it.effect),
        "rarity": str(getattr(it, "rarity", "common") or "common"),
    }


def _item_from_dict(d: Dict[str, Any]) -> Item:
    c = d.get("color") or [243, 156, 18]
    return Item(
        float(d["x"]),
        float(d["y"]),
        int(d.get("width", 24)),
        int(d.get("height", 24)),
        int(d.get("radius", 14)),
        (int(c[0]), int(c[1]), int(c[2])),
        str(d.get("item_type", Config.ITEM_TYPES["HEALING"])),
        str(d.get("name", "物品")),
        dict(d.get("effect") or {}),
        str(d.get("rarity", "common") or "common"),
    )


def _enemy_to_dict(e: Enemy) -> Dict[str, Any]:
    return {
        "enemy_type": e.enemy_type,
        "x": e.x,
        "y": e.y,
        "health": e.health,
        "max_health": getattr(e, "max_health", e.health),
        "boss_phase": getattr(e, "boss_phase", 1),
        "total_health": getattr(e, "total_health", e.health),
        "phase_health": getattr(e, "phase_health", 100),
        "max_boss_phases": getattr(e, "max_boss_phases", 6),
        "is_invincible": getattr(e, "is_invincible", False),
        "laser_active": getattr(e, "laser_active", False),
    }


def _enemy_from_dict(d: Dict[str, Any]) -> Enemy:
    e = Enemy(float(d["x"]), float(d["y"]), str(d["enemy_type"]))
    e.health = float(d.get("health", e.health))
    if hasattr(e, "max_health"):
        e.max_health = float(d.get("max_health", e.max_health))
    if getattr(e, "enemy_type", "") == "boss":
        e.boss_phase = int(d.get("boss_phase", 1))
        e.total_health = float(d.get("total_health", e.total_health))
        e.phase_health = float(d.get("phase_health", e.phase_health))
        e.max_boss_phases = int(d.get("max_boss_phases", e.max_boss_phases))
        e.is_invincible = bool(d.get("is_invincible", False))
    e.laser_active = bool(d.get("laser_active", False))
    e.bullets = []
    return e


def _player_to_dict(p: Any) -> Dict[str, Any]:
    return {
        "x": p.x,
        "y": p.y,
        "health": p.health,
        "max_health": p.max_health,
        "damage": p.damage,
        "speed": p.speed,
        "fire_rate": p.fire_rate,
        "luck": p.luck,
        "level": p.level,
        "exp": p.exp,
        "exp_to_next_level": p.exp_to_next_level,
        "skill_points": p.skill_points,
        "kills": p.kills,
        "barrier": float(getattr(p, "barrier", 0.0)),
        "extra_lives": int(getattr(p, "extra_lives", 0) or 0),
        "bullet_affinity": str(getattr(p, "bullet_affinity", "neutral") or "neutral"),
        "affinity_revert_time": int(getattr(p, "affinity_revert_time", 0) or 0),
        "inventory": [_item_to_dict(i) for i in p.inventory],
    }


def _apply_player_dict(p: Any, d: Dict[str, Any]) -> None:
    p.x = float(d["x"])
    p.y = float(d["y"])
    p.health = float(d["health"])
    p.max_health = float(d["max_health"])
    p.damage = int(d["damage"])
    p.speed = float(d["speed"])
    p.fire_rate = int(d["fire_rate"])
    p.luck = float(d.get("luck", 1.0))
    p.level = int(d["level"])
    p.exp = int(d["exp"])
    p.exp_to_next_level = int(d["exp_to_next_level"])
    p.skill_points = int(d.get("skill_points", 0))
    p.kills = int(d.get("kills", 0))
    p.barrier = float(d.get("barrier", 0.0) or 0.0)
    p.extra_lives = int(d.get("extra_lives", 0) or 0)
    p.bullet_affinity = str(d.get("bullet_affinity", "neutral") or "neutral")
    p.affinity_revert_time = int(d.get("affinity_revert_time", 0) or 0)
    p.inventory = [_item_from_dict(x) for x in d.get("inventory") or []]


class SaveManager:
    def __init__(self) -> None:
        self._root = Path(getattr(Config, "SAVE_DIR_ROOT", Config.PROJECT_ROOT / "saves"))
        self._root.mkdir(parents=True, exist_ok=True)
        # 误删前旧路径：读档时兼容
        self._legacy_root = Config.PROJECT_ROOT / "assets" / "saves"

    def _path_for_slot(self, slot: int) -> Path:
        return self._root / f"game_slot_{int(slot)}.json"

    def _resolve_read_path(self, slot: int) -> Optional[Path]:
        p = self._path_for_slot(int(slot))
        if p.is_file():
            return p
        old = self._legacy_root / f"game_slot_{int(slot)}.json"
        if old.is_file():
            return old
        return None

    def save_game(self, game: Any, slot: int = 1) -> bool:
        try:
            rm = game.room_manager
            rooms_data: List[Dict[str, Any]] = []
            for room in rm.rooms:
                rooms_data.append(
                    {
                        "x": room.x,
                        "y": room.y,
                        "room_type": room.room_type,
                        "cleared": room.cleared,
                        "explored": room.explored,
                        "connections": dict(room.connections),
                        "enemies": [_enemy_to_dict(e) for e in room.enemies],
                        "items": [_item_to_dict(i) for i in room.items],
                        "has_npc": len(room.npcs) > 0,
                    }
                )
            pl = 2
            if hasattr(game, "narrative") and game.narrative is not None:
                pl = 3
            payload = {
                "version": pl,
                "map_gen_seed": rm.map_gen_seed,
                "current_floor": int(getattr(rm, "current_floor", 1) or 1),
                "score": game.score,
                "level": game.level,
                "game_time": game.game_time,
                "map_size": rm.map_size,
                "current_position": dict(rm.current_position),
                "rooms": rooms_data,
                "player": _player_to_dict(game.player),
            }
            if pl >= 3 and hasattr(game, "narrative") and game.narrative is not None:
                payload["narrative"] = game.narrative.to_dict()
            self._path_for_slot(slot).write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            return True
        except Exception:
            return False

    def load_game(self, game: Any, slot: int = 1) -> bool:
        fp = self._resolve_read_path(slot)
        if fp is None or not fp.is_file():
            return False
        try:
            payload = json.loads(fp.read_text(encoding="utf-8"))
            rm = game.room_manager
            rooms_in = payload.get("rooms") or []
            rm.map_size = int(payload.get("map_size", Config.MAP_SIZE))
            if payload.get("version", 1) >= 2:
                rm.map_gen_seed = payload.get("map_gen_seed")
                rm.current_floor = int(payload.get("current_floor", 1) or 1)
            else:
                rm.map_gen_seed = payload.get("map_gen_seed")
                rm.current_floor = 1
            if rm.map_gen_seed is not None:
                rm._map_rng = random.Random(int(rm.map_gen_seed))
            rm.rooms = []
            from src.room import Room

            for rd in rooms_in:
                room = Room(int(rd["x"]), int(rd["y"]), str(rd["room_type"]))
                room.cleared = bool(rd.get("cleared"))
                room.explored = bool(rd.get("explored"))
                room.connections = dict(rd.get("connections") or room.connections)
                room.enemies = [_enemy_from_dict(e) for e in rd.get("enemies") or []]
                room.items = [_item_from_dict(i) for i in rd.get("items") or []]
                room.npcs = []
                if rd.get("has_npc"):
                    room.npcs.append(NPC(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2, "default"))
                rm.rooms.append(room)
            rm.current_position = {
                "x": int(payload["current_position"]["x"]),
                "y": int(payload["current_position"]["y"]),
            }
            rm.current_room = rm.get_room(rm.current_position["x"], rm.current_position["y"])
            rm.refresh_level_portals()
            game.score = int(payload.get("score", 0))
            if int(payload.get("version", 1)) >= 2:
                game.level = int(rm.current_floor)
            else:
                game.level = int(payload.get("level", 1))
            game.game_time = float(payload.get("game_time", 0))
            _apply_player_dict(game.player, payload["player"])
            try:
                from src.dda import RuntimeBalance

                if hasattr(game, "runtime_balance"):
                    game.runtime_balance = RuntimeBalance()
                    game.runtime_balance.tick(game.player)
            except Exception:
                pass
            if int(payload.get("version", 0)) >= 3:
                game.narrative = NarrativeWorld.from_dict(payload.get("narrative") or {})
            else:
                game.narrative = getattr(game, "narrative", None) or NarrativeWorld()
            if hasattr(game, "runtime_balance"):
                game.runtime_balance.on_room_enter()
                if hasattr(game, "_room_enter_time"):
                    game._room_enter_time = float(getattr(game, "game_time", 0) or 0.0)
                if hasattr(game, "_dda_settled"):
                    game._dda_settled = set()
            game.state = type(game.state).PLAYING
            return True
        except Exception:
            return False
