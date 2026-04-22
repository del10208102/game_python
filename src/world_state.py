"""全局叙事/结局：与开题 2.1.1 剧情、多结局与全存档 flags 一致。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class NarrativeWorld:
    """与 SaveManager 同序列化的叙事/分支状态。"""

    # 开题 2.1.1：多结局、分支
    flags: Dict[str, Any] = field(default_factory=dict)
    deaths: int = 0
    boss_defeats: int = 0
    rooms_cleared_total: int = 0
    # 开题/周报：可扩展结局计量
    dream_points: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "flags": dict(self.flags or {}),
            "deaths": int(self.deaths or 0),
            "boss_defeats": int(self.boss_defeats or 0),
            "rooms_cleared_total": int(self.rooms_cleared_total or 0),
            "dream_points": int(self.dream_points or 0),
        }

    @classmethod
    def from_dict(cls, d: Any) -> "NarrativeWorld":
        if not isinstance(d, dict):
            return cls()
        fl = d.get("flags")
        if not isinstance(fl, dict):
            fl = {}
        return cls(
            flags={str(k): v for k, v in fl.items()},
            deaths=int(d.get("deaths", 0) or 0),
            boss_defeats=int(d.get("boss_defeats", 0) or 0),
            rooms_cleared_total=int(d.get("rooms_cleared_total", 0) or 0),
            dream_points=int(d.get("dream_points", 0) or 0),
        )

    def merge_flags(self, updates: Dict[str, Any] | None) -> None:
        if not updates:
            return
        for k, v in updates.items():
            self.flags[str(k)] = v


def resolve_ending_id(n: NarrativeWorld) -> str:
    """三结局 id：与 TASKS/开题可对照（可在剧情 JSON 里写入 truth_ending 等 key）。"""
    f = n.flags or {}
    if f.get("truth_ending") or f.get("true_path") or f.get("sealed_witness"):
        return "true"  # 理式/真
    if int(n.deaths) >= 2 or f.get("nightmare_ending") or f.get("gave_in"):
        return "bad"  # 噩梦/侵蚀
    if int(n.boss_defeats) >= 1 or int(n.dream_points) >= 1:
        return "neutral"  # 梦醒/中性（通关向）
    return "neutral"
