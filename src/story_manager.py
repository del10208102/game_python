"""剧情：支持 main_story_manifest.json（章/场景/块）与纯文本回退。"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.config import Config


class StoryManager:
    def __init__(self) -> None:
        self._title: str = ""
        self._blocks: List[Dict[str, Any]] = []
        self._index: int = 0
        self._source_path: Optional[Path] = None

    def clear(self) -> None:
        """清空已加载块与进度（新游戏开局不应预载主线，避免与分段剧情/索引竞态）。"""
        self._title = ""
        self._blocks = []
        self._index = 0
        self._source_path = None

    def load_story(self, path: str | Path) -> bool:
        p = Path(path)
        self._source_path = p
        self._blocks = []
        self._index = 0
        try:
            if p.suffix.lower() == ".json":
                data = json.loads(p.read_text(encoding="utf-8"))
                self._ingest_json(data)
            else:
                text = p.read_text(encoding="utf-8", errors="ignore")
                self._ingest_plain_text(text)
        except Exception:
            return False
        self._title = self._title or "剧情"
        return bool(self._blocks)

    def _ingest_json(self, data: Any) -> None:
        if isinstance(data, dict) and "chapters" in data:
            self._title = str(data.get("title") or "剧情")
            manifest_dir = self._source_path.parent if self._source_path else Config.PROJECT_ROOT
            bid = 0
            for ch in data.get("chapters") or []:
                if isinstance(ch, dict) and ch.get("file"):
                    fp = manifest_dir / str(ch["file"])
                    if fp.is_file():
                        try:
                            ch = json.loads(fp.read_text(encoding="utf-8"))
                        except Exception:
                            ch = {}
                    else:
                        continue
                if not isinstance(ch, dict):
                    continue
                ct = str(ch.get("title") or "")
                for sc in ch.get("scenes") or []:
                    sd = str(sc.get("description") or "")
                    for blk in sc.get("blocks") or []:
                        if not isinstance(blk, dict):
                            continue
                        b = dict(blk)
                        if "id" not in b:
                            bid += 1
                            b["id"] = f"b{bid}"
                        b["_chapter_title"] = ct
                        b["_scene_desc"] = sd
                        self._blocks.append(b)
            return
        if isinstance(data, dict) and "blocks" in data:
            self._title = str(data.get("title") or "剧情")
            self._blocks = [dict(x) for x in data.get("blocks") or [] if isinstance(x, dict)]
            return
        self._blocks = []

    def _ingest_plain_text(self, text: str) -> None:
        self._title = "文本剧情"
        parts = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]
        for i, chunk in enumerate(parts):
            self._blocks.append(
                {
                    "id": f"txt{i+1}",
                    "type": "narration",
                    "text": chunk,
                    "_chapter_title": "",
                    "_scene_desc": "",
                }
            )

    def get_current_content(self) -> Optional[Dict[str, Any]]:
        if self._index < 0 or self._index >= len(self._blocks):
            return None
        return self._blocks[self._index]

    def has_next(self) -> bool:
        return self._index < len(self._blocks) - 1

    def next_content(self) -> None:
        if self.has_next():
            self._index += 1

    def get_current_chapter(self) -> Optional[Dict[str, str]]:
        b = self.get_current_content()
        if not b:
            return None
        t = b.get("_chapter_title", "")
        return {"title": t} if t else {"title": ""}

    def get_current_scene(self) -> Optional[Dict[str, str]]:
        b = self.get_current_content()
        if not b:
            return None
        d = b.get("_scene_desc", "")
        return {"description": d} if d else {"description": ""}

    def get_story_title(self) -> str:
        return self._title

    def get_progress_percentage(self) -> float:
        if not self._blocks:
            return 0.0
        return min(100.0, max(0.0, (self._index + 1) / len(self._blocks) * 100.0))

    def apply_option_choice(
        self, choice_index: int, narrative: Any = None
    ) -> None:
        b = self.get_current_content()
        if not b or b.get("type") != "options":
            return
        choices = b.get("choices") or b.get("options") or []
        if not (0 <= choice_index < len(choices)):
            return
        ch = choices[choice_index]
        if isinstance(ch, dict) and narrative is not None:
            upd = ch.get("set_flags") or ch.get("narrative_flags")
            if isinstance(upd, dict) and hasattr(narrative, "merge_flags"):
                narrative.merge_flags(upd)  # type: ignore[union-attr]
            dpt = ch.get("dream_points")
            if dpt is not None and hasattr(narrative, "dream_points"):
                try:
                    narrative.dream_points = int(  # type: ignore[union-attr]
                        (getattr(narrative, "dream_points", 0) or 0) + int(dpt)
                    )
                except (TypeError, ValueError):
                    pass
        self.next_content()

    def save_progress(self, slot: int) -> bool:
        try:
            root = Path(Config.PROJECT_ROOT)
            d = root / "assets" / "story" / "saves"
            d.mkdir(parents=True, exist_ok=True)
            fp = d / f"slot_{int(slot)}.json"
            payload = {
                "index": self._index,
                "path": str(self._source_path) if self._source_path else "",
            }
            fp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            return True
        except Exception:
            return False

    def load_progress(self, slot: int) -> bool:
        try:
            root = Path(Config.PROJECT_ROOT)
            fp = root / "assets" / "story" / "saves" / f"slot_{int(slot)}.json"
            if not fp.is_file():
                return False
            payload = json.loads(fp.read_text(encoding="utf-8"))
            idx = int(payload.get("index", 0))
            path_s = payload.get("path")
            if path_s:
                if not self.load_story(path_s):
                    return False
            self._index = max(0, min(len(self._blocks) - 1, idx))
            return True
        except Exception:
            return False

    def skip_entire_story(self) -> bool:
        if not self._blocks:
            return False
        self._index = len(self._blocks)
        return True
