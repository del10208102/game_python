"""
玩家类
管理玩家的属性、行为和渲染
"""

import pygame
import math
import os
from pathlib import Path
from typing import List, Tuple

import pygame.surfarray as surfarray

from src.combat import pre_roll_crit
from src.config import Config
from src.item import ItemEffects

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None  # type: ignore

class Player:
    """玩家类"""

    @staticmethod
    def _resolve_sprite_sheet_path(assets_dir: Path) -> Path:
        """`Config.PLAYER_SPRITE_SHEET` 存在则用；否则选 images 下最新的 Generated 长图或任意 png。"""
        name = str(getattr(Config, "PLAYER_SPRITE_SHEET", "") or "").strip()
        if name:
            p = assets_dir / name
            if p.is_file():
                return p
        cands: list[Path] = list(assets_dir.glob("Generated Image*.png"))
        if not cands:
            skip = {
                "bullet1.png",
                "判定点.png",
            }
            cands = [p for p in assets_dir.glob("*.png") if p.name not in skip]
        if cands:
            cands.sort(key=lambda q: (q.stat().st_mtime, q.name), reverse=True)
            return cands[0]
        return assets_dir / (name or "player_sheet.png")

    def __init__(self, x, y):
        """初始化玩家
        
        Args:
            x: 初始x坐标
            y: 初始y坐标
        """
        # 位置和大小
        self.x = x
        self.y = y
        
        # 立绘多帧 + 回退单张
        assets_dir = Path(__file__).parent.parent / "assets" / "images"
        bullet_image_path = assets_dir / "bullet1.png"
        hitbox_image_path = assets_dir / "判定点.png"
        sheet_path = Player._resolve_sprite_sheet_path(assets_dir)
        classic_path = assets_dir / "古明地恋像素绘.png"

        self.image = None
        self.bullet_image = None
        self.hitbox_image = None
        self.width = 30
        self.height = 30
        # {"idle": [Surf...], "walk": [...], "jump": [...]}
        self._anim_frames: dict[str, list] = {
            "idle": [],
            "walk": [],
            "jump": [],
        }
        self._anim_row: str = "idle"
        self._last_anim_row: str = "idle"
        self._frame_index: int = 0
        self._last_anim_tick_ms: int = 0
        self._is_moving: bool = False
        self._hurt_anim_ms: float = 0.0

        if sheet_path.is_file():
            if self._load_sprite_sheet(sheet_path):
                print(f"[玩家] 已加载差分立绘长图: {sheet_path.name}")
        if not self._anim_frames.get("idle"):
            try:
                if classic_path.exists():
                    im = pygame.image.load(str(classic_path)).convert_alpha()
                    im = pygame.transform.scale(im, (60, 60))
                    self._anim_frames = {"idle": [im], "walk": [im], "jump": [im]}
                    self.width, self.height = im.get_size()
                    self.image = im
                    print(f"[玩家] 使用单张立绘: {classic_path.name}")
            except Exception as e:
                print(f"[玩家] 回退单张立绘失败: {e}")
        if self._anim_frames.get("idle") and self.image is None:
            self.image = self._anim_frames["idle"][0]
            self.width, self.height = self.image.get_size()
        
        try:
            if bullet_image_path.exists():
                self.bullet_image = pygame.image.load(str(bullet_image_path)).convert_alpha()
                # 优化子弹图像尺寸
                bullet_size = 10
                self.bullet_image = pygame.transform.scale(self.bullet_image, (bullet_size, bullet_size))
                print(f"[玩家] 成功加载并缩放子弹图像: {bullet_image_path}")
            else:
                print(f"[玩家] 子弹图像文件不存在: {bullet_image_path}")
        except Exception as e:
            print(f"[玩家] 加载子弹图像失败: {e}")
        
        try:
            if hitbox_image_path.exists():
                self.hitbox_image = pygame.image.load(str(hitbox_image_path)).convert_alpha()
                # 优化判定点图像尺寸
                hitbox_size = 20
                self.hitbox_image = pygame.transform.scale(self.hitbox_image, (hitbox_size, hitbox_size))
                print(f"[玩家] 成功加载并缩放判定点图像: {hitbox_image_path}")
            else:
                print(f"[玩家] 判定点图像文件不存在: {hitbox_image_path}")
        except Exception as e:
            print(f"[玩家] 加载判定点图像失败: {e}")
        
        # 基础属性
        self.health = Config.PLAYER_HEALTH
        self.max_health = Config.PLAYER_HEALTH
        self.damage = Config.PLAYER_DAMAGE
        self.speed = Config.PLAYER_SPEED
        self.fire_rate = Config.PLAYER_FIRE_RATE
        self.luck = 1.0
        
        # 等级和经验
        self.level = 1
        self.exp = 0
        self.exp_to_next_level = Config.EXP_PER_LEVEL
        self.skill_points = 0
        
        # 射击相关
        self.bullets = []
        self.last_shot_time = 0
        
        # 背包
        self.inventory = []
        self.max_inventory_size = Config.INVENTORY_SIZE
        
        # 增益效果
        self.buffs = []
        
        # 战斗统计
        self.kills = 0
        
        # 移动方向
        self.direction = 'right'
        
        # 低速状态
        self.slow_mode = False
        
        # 判定点与贴图腰区对齐，半径与开题/Config 一致
        self.hitbox_radius = int(Config.HITBOX_RADIUS)
        # 自机弹元素相性：可由 Buff/特殊物品改为 order / emotion；默认无克制
        self.bullet_affinity: str = "neutral"
        # 每帧由 Game 更新，供按住连发瞄准
        self.aim_pos: tuple[float, float] = (float(x), float(y))
        # 特殊类：护盾条、额外命、元素相性限时
        self.barrier: float = 0.0
        self.extra_lives: int = 0
        self.affinity_revert_time: int = 0
        
        # 颜色（备用）
        self.color = Config.COLORS['BLUE']

    @staticmethod
    def _dematte_baked_transparency(surf: pygame.Surface) -> pygame.Surface:
        """部分工具把灰白格画进 RGB、alpha 仍为 255；按亮度+色差清成真正透明。"""
        if not getattr(Config, "PLAYER_SPRITE_BG_DEMAATTE", True):
            return surf
        if np is None:
            return surf
        s = surf.copy().convert_alpha()
        try:
            rgb = surfarray.array3d(s)
            r = rgb[:, :, 0].astype(np.int32)
            g = rgb[:, :, 1].astype(np.int32)
            b = rgb[:, :, 2].astype(np.int32)
            mx = np.maximum(np.maximum(r, g), b)
            mn = np.minimum(np.minimum(r, g), b)
            chroma = mx - mn
            luma = (r + g + b) // 3
            l1 = int(getattr(Config, "PLAYER_SPRITE_BG_LUMA_MIN", 158))
            c1 = int(getattr(Config, "PLAYER_SPRITE_BG_CHROMA_MAX", 32))
            l2 = int(getattr(Config, "PLAYER_SPRITE_BG_LUMA_ALSO", 240))
            c2 = int(getattr(Config, "PLAYER_SPRITE_BG_CHROMA_ALSO", 18))
            bg = (luma >= l1) & (chroma <= c1)
            bg = bg | ((luma >= l2) & (chroma <= c2))
            pa = surfarray.pixels_alpha(s)
            pa[bg] = 0
            del pa
        except Exception:
            pass
        return s

    @staticmethod
    def _row_first_ink_x(
        surf: pygame.Surface, y0: int, y1: int, ink_per_col: int
    ) -> int:
        """从左侧找第一列「深色像素够多」的 x，以跳过行名等文字。"""
        w, h2 = surf.get_size()
        if np is None or y1 <= y0:
            return 0
        y0, y1 = max(0, y0), min(h2, y1)
        try:
            rgb = surfarray.array3d(surf)
            r = rgb[:, y0:y1, 0].astype(np.int32)
            g = rgb[:, y0:y1, 1].astype(np.int32)
            b = rgb[:, y0:y1, 2].astype(np.int32)
            luma = (r + g + b) // 3
            af = surfarray.array_alpha(surf)
            a = af[:, y0:y1]
            dark = (luma < 198) & (a > 8)
            col = dark.sum(axis=1)
            for x in range(w):
                if int(col[x]) >= ink_per_col:
                    return int(x)
        except Exception:
            pass
        return 0

    @staticmethod
    def _scale_to_height(surf: pygame.Surface, target_h: int) -> pygame.Surface:
        """等比缩放到目标高度，保留 alpha（透明底）。"""
        s = surf.copy()
        th = max(8, int(target_h))
        h, w = s.get_height(), s.get_width()
        if h <= 0 or w <= 0:
            return s
        tw = max(1, int(w * th / h))
        return pygame.transform.scale(s, (tw, th))

    @staticmethod
    def _align_on_canvas(
        surf: pygame.Surface,
        canvas_w: int,
        canvas_h: int,
        *,
        align_h: str = "center",
        align_v: str = "bottom",
    ) -> pygame.Surface:
        """将一帧画在固定大小透明画布上，多帧同尺寸、同锚点，局内不抖。"""
        cw = max(1, int(canvas_w))
        ch = max(1, int(canvas_h))
        out = pygame.Surface((cw, ch), pygame.SRCALPHA)
        sw, sh = surf.get_size()
        ah = (align_h or "center").lower()
        av = (align_v or "bottom").lower()
        if ah == "left":
            x = 0
        elif ah == "right":
            x = cw - sw
        else:
            x = (cw - sw) // 2
        if av == "top":
            y = 0
        elif av == "center":
            y = (ch - sh) // 2
        else:
            y = ch - sh
        out.blit(surf, (x, y))
        return out

    def _load_sprite_sheet(self, path: Path) -> bool:
        """三行 = IDLE / WALK / JUMP，每行左侧可能行名，帧数 3/4/3 不等；自左检测内容起再横向等分。"""
        try:
            raw0 = pygame.image.load(str(path)).convert_alpha()
        except Exception as e:
            print(f"[玩家] 无法读取长图: {e}")
            return False
        raw = self._dematte_baked_transparency(raw0)
        w, h = raw.get_size()
        bands: Tuple[Tuple[int, int], ...] = getattr(
            Config,
            "PLAYER_SPRITE_ROW_BANDS",
            ((0, h // 3), (h // 3, 2 * h // 3), (2 * h // 3, h)),
        )
        if len(bands) < 3:
            t = h // 3
            bands = ((0, t), (t, 2 * t), (2 * t, h))
        label_skip = int(getattr(Config, "PLAYER_SPRITE_LABEL_SKIP", 0) or 0)
        disp_h = int(getattr(Config, "PLAYER_SPRITE_DISPLAY_HEIGHT", 72) or 72)
        anchor_h = str(getattr(Config, "PLAYER_SPRITE_ANCHOR_H", "center") or "center")
        anchor_v = str(getattr(Config, "PLAYER_SPRITE_ANCHOR_V", "bottom") or "bottom")
        fpr = getattr(Config, "PLAYER_SPRITE_FRAMES_PER_ROW", (3, 4, 3))
        if not isinstance(fpr, (list, tuple)) or len(fpr) < 3:
            fpr = (3, 4, 3)
        n_idle, n_walk, n_jump = int(fpr[0]), int(fpr[1]), int(fpr[2])
        auto = bool(getattr(Config, "PLAYER_SPRITE_LEFT_AUTODETECT", True))
        ink = int(getattr(Config, "PLAYER_SPRITE_LEFT_INK_PER_COL", 28) or 28)

        def cut_row(
            row_i: int, n_frames: int, key: str
        ) -> List[pygame.Surface]:
            y0, y1 = bands[row_i]
            row_h = y1 - y0
            top = y0 + min(label_skip, max(0, row_h - 2))
            yb = y1
            if yb - top < 2:
                top, yb = y0, y1
            x0 = 0
            if auto:
                x0 = self._row_first_ink_x(raw, top, yb, ink)
            if n_frames < 1:
                return []
            content_w = max(1, w - x0)
            cw = content_w // n_frames
            if cw < 1:
                return []
            out: List[pygame.Surface] = []
            for c in range(n_frames):
                x1 = x0 + c * cw
                x2 = w if c == n_frames - 1 else x0 + (c + 1) * cw
                rr = pygame.Rect(int(x1), int(top), int(x2 - x1), int(yb - top))
                rr.clamp_ip(raw.get_rect())
                if rr.width < 1 or rr.height < 1:
                    continue
                tile = raw.subsurface(rr).copy()
                out.append(self._scale_to_height(tile, disp_h))
            if not out:
                print(f"[玩家] 长图 {key} 行无有效切片，检查 PLAYER_SPRITE_ROW_BANDS/FRAMES")
            return out

        idle = cut_row(0, n_idle, "idle")
        walk = cut_row(1, n_walk, "walk")
        jump = cut_row(2, n_jump, "jump")
        if not idle:
            return False
        if not walk:
            walk = list(idle)
        if not jump:
            jump = list(idle)

        all_tiles: List[pygame.Surface] = [s for s in (idle + walk + jump) if s is not None]
        if not all_tiles:
            return False
        max_w = max(s.get_width() for s in all_tiles)
        max_h = max(s.get_height() for s in all_tiles)

        def pack_row(lst: List[pygame.Surface]) -> List[pygame.Surface]:
            return [
                self._align_on_canvas(
                    s, max_w, max_h, align_h=anchor_h, align_v=anchor_v
                )
                for s in lst
            ]

        self._anim_frames["idle"] = pack_row(idle)
        self._anim_frames["walk"] = pack_row(walk)
        self._anim_frames["jump"] = pack_row(jump)
        self.image = self._anim_frames["idle"][0]
        self.width, self.height = self.image.get_size()
        self._last_anim_tick_ms = pygame.time.get_ticks()
        return True

    def _pick_anim_row(self) -> str:
        if self._hurt_anim_ms > 0.0:
            return "jump"
        if self._is_moving:
            return "walk"
        return "idle"

    def _step_animation(self) -> None:
        frames = self._anim_frames.get(self._anim_row) or self._anim_frames.get("idle")
        if not frames:
            return
        if self._anim_row != self._last_anim_row:
            self._frame_index = 0
            self._last_anim_row = self._anim_row
            self._last_anim_tick_ms = pygame.time.get_ticks()
            self.image = frames[0]
            return
        now = pygame.time.get_ticks()
        ms = int(getattr(Config, "PLAYER_ANIM_FRAME_MS", 110) or 110)
        if now - self._last_anim_tick_ms < ms:
            return
        self._last_anim_tick_ms = now
        self._frame_index = (self._frame_index + 1) % len(frames)
        self.image = frames[self._frame_index]

    def update(self):
        """更新玩家状态"""
        if self._hurt_anim_ms > 0.0:
            self._hurt_anim_ms = max(0.0, self._hurt_anim_ms - 1000.0 / max(1, int(getattr(Config, "FPS", 60))))
        # 处理移动
        self._handle_movement()
        self._anim_row = self._pick_anim_row()
        self._step_animation()
        
        # 更新子弹
        self._update_bullets()
        
        # 更新增益效果
        self._update_buffs()
        self._sync_affinity_window()
        
        # 边界检查
        self._check_boundaries()
    
    def _handle_movement(self):
        """处理玩家移动"""
        keys = pygame.key.get_pressed()
        
        # 检查低速状态
        self.slow_mode = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        
        # 计算移动速度
        move_speed = self.speed * 0.5 if self.slow_mode else self.speed
        
        dx = 0
        dy = 0
        
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy = -move_speed
            self.direction = 'up'
        
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy = move_speed
            self.direction = 'down'
        
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx = -move_speed
            self.direction = 'left'
        
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx = move_speed
            self.direction = 'right'
        
        # 应用移动
        self.x += dx
        self.y += dy
        self._is_moving = dx != 0.0 or dy != 0.0
    
    def _weapon_tier(self) -> int:
        """随等级略放大弹体（武器成长）。"""
        return min(4, 1 + int(self.level) // 4)
    
    def _update_bullets(self):
        """更新子弹"""
        for bullet in self.bullets[:]:
            # 移动子弹
            bullet['x'] += bullet['dx']
            bullet['y'] += bullet['dy']
            
            # 移除出界的子弹
            if (bullet['x'] < 0 or bullet['x'] > Config.SCREEN_WIDTH or
                bullet['y'] < 0 or bullet['y'] > Config.SCREEN_HEIGHT):
                self.bullets.remove(bullet)
    
    def _update_buffs(self):
        """更新增益效果"""
        current_time = pygame.time.get_ticks()
        
        # 移除过期的增益
        self.buffs = [buff for buff in self.buffs 
                     if current_time < buff['end_time']]
    
    def _check_boundaries(self):
        """检查边界"""
        self.x = max(0, min(Config.SCREEN_WIDTH - self.width, self.x))
        self.y = max(0, min(Config.SCREEN_HEIGHT - self.height, self.y))
    
    def try_shoot_at(self, target_pos) -> bool:
        """向目标方向发射一发自机弹（开题：俯视角 + 索敌方向）；发弹时只判定一次暴击。

        Returns:
            bool: 本帧是否实际产生子弹
        """
        current_time = pygame.time.get_ticks()
        if current_time - self.last_shot_time < self.fire_rate:
            return False
        ax = self.x + self.width / 2
        ay = self.y + self.height / 2
        dx = float(target_pos[0]) - ax
        dy = float(target_pos[1]) - ay
        distance = math.hypot(dx, dy)
        if distance < 1e-3:
            return False
        dx /= distance
        dy /= distance
        crit = pre_roll_crit(self.luck)
        tier = self._weapon_tier()
        rad = 2 + int(tier)
        bullet: dict = {
            "x": float(ax),
            "y": float(ay),
            "dx": dx * float(Config.BULLET_SPEED),
            "dy": dy * float(Config.BULLET_SPEED),
            "damage_base": int(self.damage),
            "crit": bool(crit),
            "affinity": str(self.bullet_affinity or "neutral"),
            "radius": float(rad),
        }
        self.bullets.append(bullet)
        self.last_shot_time = current_time
        return True

    def shoot(self, target_pos) -> bool:
        """与 try_shoot_at 相同，便于事件入口调用。"""
        return self.try_shoot_at(target_pos)
    
    def take_damage(self, damage):
        """受到伤害（护盾 `barrier` 先吸收，再计防御与 Buff）。"""
        d = float(damage)
        if d <= 0:
            return
        if self.barrier > 0.0:
            if self.barrier >= d:
                self.barrier = float(self.barrier) - d
                return
            d = float(d) - float(self.barrier)
            self.barrier = 0.0
        defense_reduction = 1.0
        for b in self.buffs:
            eff = b.get("effect") or {}
            if "defense" in eff:
                try:
                    defense_reduction *= float(eff["defense"])
                except (TypeError, ValueError):
                    pass
        actual_damage = int(d * float(defense_reduction))
        if actual_damage <= 0:
            return
        self.health = float(self.health) - float(actual_damage)
        self._hurt_anim_ms = max(self._hurt_anim_ms, 420.0)
        if self.health <= 0:
            self.health = 0.0

    def _exp_buff_mult(self) -> float:
        """经验类 Buff 叠乘（与 DDA 在 gain_exp 中分步相乘）。"""
        t = pygame.time.get_ticks()
        m = 1.0
        for b in self.buffs:
            if t >= int(b.get("end_time", 0)):
                continue
            eff = b.get("effect") or {}
            if "exp_incoming" in eff:
                m *= max(0.0, float(eff.get("exp_incoming", 1.0)))
        return m

    def gain_exp(self, base_amount, *, dda_mult: float = 1.0) -> int:
        """获得经验：乘 DDA 与 Buff 中 exp_incoming（开题 2.1.1(4)、DDA 联动）。"""
        am = int(
            max(0, int(base_amount))
            * max(0.0, float(dda_mult))
            * self._exp_buff_mult()
        )
        if am <= 0:
            return 0
        self.exp = int(self.exp) + am
        while int(self.exp) >= int(self.exp_to_next_level):
            self.exp = int(self.exp) - int(self.exp_to_next_level)
            self.level_up()
        return am

    def _sync_affinity_window(self) -> None:
        t = pygame.time.get_ticks()
        if self.affinity_revert_time and t >= int(self.affinity_revert_time) > 0:
            self.bullet_affinity = "neutral"
            self.affinity_revert_time = 0
    
    def level_up(self):
        """升级：每级 1 能力点，经验需求指数增长（开题 2.1.1(4)）。"""
        self.level += 1
        self.skill_points += 1
        self.exp_to_next_level = int(self.exp_to_next_level * float(Config.EXP_MULTIPLIER))
        self.health = min(float(self.health) + 20.0, float(self.max_health))
    
    def allocate_stat_point(self, stat_name):
        """分配属性点
        
        Args:
            stat_name: 属性名称 ('max_health', 'damage', 'speed', 'fire_rate', 'luck')
        
        Returns:
            bool: 是否成功分配
        """
        if self.skill_points <= 0:
            return False
        
        stat_increments = {
            'max_health': 10,
            'damage': 2,
            'speed': 0.2,
            'fire_rate': -10,  # 负数表示减少冷却时间
            'luck': 0.1
        }
        
        if stat_name not in stat_increments:
            return False
        
        increment = stat_increments[stat_name]
        
        if stat_name == 'max_health':
            self.max_health += increment
            self.health += increment
        elif stat_name == 'damage':
            self.damage += increment
        elif stat_name == 'speed':
            self.speed += increment
        elif stat_name == 'fire_rate':
            self.fire_rate = max(50, self.fire_rate + increment)
        elif stat_name == 'luck':
            self.luck += increment
        
        self.skill_points -= 1
        return True
    
    def get_stat_value(self, stat_name):
        """获取属性值
        
        Args:
            stat_name: 属性名称
        
        Returns:
            属性值
        """
        stat_mapping = {
            'max_health': self.max_health,
            'damage': self.damage,
            'speed': self.speed,
            'fire_rate': self.fire_rate,
            'luck': self.luck
        }
        return stat_mapping.get(stat_name, 0)
    
    def pickup_item(self, item):
        """拾取物品
        
        Args:
            item: 物品对象
        
        Returns:
            bool: 是否成功拾取
        """
        if len(self.inventory) >= self.max_inventory_size:
            return False
        
        self.inventory.append(item)
        return True
    
    def use_item(self, index):
        """使用物品（四类 + ItemEffects 策略表）。"""
        if index < 0 or index >= len(self.inventory):
            return
        item = self.inventory[index]
        if not ItemEffects.apply_to_player(item, self):
            return
        self.inventory.pop(index)
    
    def _apply_buff(self, effect: dict) -> None:
        eff = dict(effect)
        now = pygame.time.get_ticks()
        duration = int(eff.get("duration", 30000) or 30000)
        buff = {
            "effect": eff,
            "end_time": now + max(0, duration),
        }
        self.buffs.append(buff)
        if "exp_incoming" in eff:
            return
        if "speed" in eff:
            self.speed = float(self.speed) * float(eff["speed"])
        if "damage" in eff and eff.get("is_stat_buff"):
            self.damage = int(int(self.damage) * float(eff["damage"]))
        if "fire_rate" in eff:
            fr = eff["fire_rate"]
            if fr < 0:
                self.fire_rate = max(50, int(self.fire_rate) + int(fr))
            else:
                self.fire_rate = int(max(50, int(self.fire_rate) * float(fr)))
    
    def collides_with(self, other):
        """检查碰撞
        
        Args:
            other: 另一个对象
        
        Returns:
            bool: 是否碰撞
        """
        # 使用圆形碰撞检测，碰撞点调整到腰部区域
        player_center_x = self.x + self.width / 2
        player_center_y = self.y + self.height * 2 / 3
        
        if hasattr(other, 'x') and hasattr(other, 'y'):
            if hasattr(other, 'width') and hasattr(other, 'height'):
                # 矩形对象（敌人）
                other_center_x = other.x + other.width / 2
                other_center_y = other.y + other.height / 2
                other_radius = max(other.width, other.height) / 2
            elif hasattr(other, 'radius'):
                # 圆形对象（子弹、掉落物等）
                other_center_x = other.x
                other_center_y = other.y
                other_radius = other.radius
            else:
                return False
            
            # 计算距离
            dx = player_center_x - other_center_x
            dy = player_center_y - other_center_y
            distance = math.sqrt(dx * dx + dy * dy)
            
            # 检查碰撞
            return distance < (self.hitbox_radius + other_radius)
        
        return False
    
    def render(self, screen):
        """渲染玩家
        
        Args:
            screen: Pygame屏幕对象
        """
        # 绘制玩家
        if self.image:
            screen.blit(self.image, (self.x, self.y))
        else:
            # 备用绘制
            pygame.draw.rect(screen, self.color, 
                            (self.x, self.y, self.width, self.height))
        
        # 绘制生命值条
        health_bar_width = self.width
        health_bar_height = 5
        health_ratio = self.health / self.max_health
        
        # 背景
        pygame.draw.rect(screen, Config.COLORS['DARK_GRAY'],
                        (self.x, self.y - 10, health_bar_width, health_bar_height))
        
        # 当前生命值
        pygame.draw.rect(screen, Config.COLORS['RED'],
                        (self.x, self.y - 10, 
                         int(health_bar_width * health_ratio), health_bar_height))
        
        # 绘制子弹
        for bullet in self.bullets:
            if self.bullet_image:
                bullet_rect = self.bullet_image.get_rect(center=(int(bullet['x']), int(bullet['y'])))
                screen.blit(self.bullet_image, bullet_rect)
            else:
                # 备用绘制
                pygame.draw.circle(
                    screen,
                    Config.COLORS['YELLOW'],
                    (int(bullet['x']), int(bullet['y'])),
                    int(bullet.get('radius', 4)),
                )
        
        # 绘制判定点（低速状态下）
        if self.slow_mode:
            # 判定点位置调整到角色腰部区域（高度的2/3处）
            player_center_x = self.x + self.width / 2
            player_center_y = self.y + self.height * 2 / 3
            
            if self.hitbox_image:
                # 使用判定点图像
                hitbox_rect = self.hitbox_image.get_rect(center=(int(player_center_x), int(player_center_y)))
                # 半透明显示
                hitbox_surface = self.hitbox_image.copy()
                hitbox_surface.set_alpha(128)
                screen.blit(hitbox_surface, hitbox_rect)
            else:
                # 备用绘制
                pygame.draw.circle(screen, (255, 255, 255, 128),
                                 (int(player_center_x), int(player_center_y)), self.hitbox_radius)
