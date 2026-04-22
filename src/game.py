"""
游戏主类
管理游戏的主循环、状态和场景
"""

import math
import random

import pygame
from enum import Enum
from src.config import Config
from src.player import Player
from src.room import RoomManager
from src.ui import UI
from src.sound_manager import SoundManager
from src.item import ItemGenerator
from src.story_manager import StoryManager
from src.save_manager import SaveManager
from src.danmaku.enemy_bullet import EnemyBullet, check_straight_laser_hit
from src.combat import final_damage_on_hit, knockback_from_bullet
from src.dda import RuntimeBalance
from src.world_state import NarrativeWorld, resolve_ending_id

class GameState(Enum):
    """游戏状态枚举"""
    MENU = 'menu'
    PLAYING = 'playing'
    PAUSED = 'paused'
    GAME_OVER = 'game_over'
    INVENTORY = 'inventory'
    STATS = 'stats'
    STORY = 'story'
    ENDING = 'ending'

class Game:
    """游戏主类"""
    
    def __init__(self, screen, clock):
        """初始化游戏
        
        Args:
            screen: Pygame屏幕对象
            clock: Pygame时钟对象
        """
        self.screen = screen
        self.clock = clock
        self.running = True
        self.state = GameState.MENU
        
        # 游戏数据
        self.player = None
        self.room_manager = None
        self.ui = None
        self.sound_manager = None
        self.story_manager = None
        
        # 游戏统计
        self.score = 0
        self.level = 1
        self.game_time = 0
        
        # 拾取提示
        self.nearby_item = None
        
        # 通道交互
        self.nearby_exit = None
        self.show_exit_button = False
        self.show_floor_portal = False
        self._last_autofire_sfx_ms = 0
        self.runtime_balance: RuntimeBalance = RuntimeBalance()
        # 多结局/分支（开题 2.1.1 & TASKS 第七节）
        self.narrative: NarrativeWorld = NarrativeWorld()
        # DDA 房间结算：已结算过的 (层,x,y)
        self._dda_settled: set = set()
        self._room_enter_time: float = 0.0
        # 最深层终点：完成本层梦境（无法下楼时）
        self.show_victory_portal: bool = False
        self.ending_id: str = "neutral"
        self.show_fps: bool = False
        # Boss 房「预兆」剧情：按层+格只播一次，且需接近 Boss（进门不播）
        self._boss_cine_shown: set = set()

        # 初始化游戏
        self._init_game()
    
    def _init_game(self):
        """初始化游戏组件"""
        # 初始化音效管理器
        self.sound_manager = SoundManager()
        
        # 初始化UI
        self.ui = UI(self.screen)
        
        # 初始化玩家
        self.player = Player(
            Config.SCREEN_WIDTH // 2,
            Config.SCREEN_HEIGHT // 2
        )
        
        # 初始化房间管理器
        self.room_manager = RoomManager()
        self.ui.set_room_manager(self.room_manager)
        
        # 初始化剧情管理器
        self.story_manager = StoryManager()
        self.save_manager = SaveManager()
    
    def new_game(self):
        """开始新游戏"""
        self.score = 0
        self.level = 1
        self.game_time = 0
        
        # 重置玩家
        self.player = Player(
            Config.SCREEN_WIDTH // 2,
            Config.SCREEN_HEIGHT // 2
        )
        
        # 生成新地图（DFS + 可复现种子）
        self.room_manager.generate_map(seed=random.randrange(0, 1 << 30), floor=1)
        self.level = self.room_manager.current_floor
        self.runtime_balance = RuntimeBalance()
        self.narrative = NarrativeWorld()
        self._dda_settled = set()
        self._room_enter_time = float(self.game_time)
        self.show_victory_portal = False
        self.show_fps = False
        self._boss_cine_shown = set()
        self.runtime_balance.on_room_enter()

        # 在起始房间添加NPC
        from src.npc import NPC
        start_room = self.room_manager.current_room
        if start_room and start_room.room_type == Config.ROOM_TYPES['START']:
            npc = NPC(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2, 'default')
            start_room.npcs.append(npc)
        
        # 播放按钮音效
        self.sound_manager.play_button_sound()
        
        # 开局不预载主线 JSON（原逻辑：load 后立刻被设为 PLAYING，story_manager 仍停留在索引 0，
        # 与房间/Boss 分段剧情易竞态。要看主线用菜单 T 或单独入口；进 Boss 房再 load 分段。）
        self.story_manager.clear()
        self.ui.reset_story_gal_state()  # 同步 GAL/逐字状态，避免上局残留

        # 切换到游戏状态
        self.state = GameState.PLAYING
    
    def start_story(self):
        """开始剧情"""
        story_file = str(Config.STORY_TXT_KOMEIJI)
        if self.story_manager.load_story(story_file):
            self.ui.reset_story_gal_state()
            self.sound_manager.play_button_sound()
            self.state = GameState.STORY
        else:
            print("加载剧情失败")
    
    def _start_first_story(self):
        """加载并显示第一段剧情"""
        story_file = str(Config.STORY_JSON_MAIN)
        if self.story_manager.load_story(story_file):
            self.ui.reset_story_gal_state()
            self.state = GameState.STORY
        else:
            print("加载第一段剧情失败")
    
    def _start_boss_room_story(self) -> bool:
        """加载并显示 Boss 房「预兆」剧情（由接近 Boss 触发，非过门即播）。"""
        story_file = str(Config.STORY_JSON_BOSS_ROOM)
        if self.story_manager.load_story(story_file):
            self.ui.reset_story_gal_state()
            self.state = GameState.STORY
            return True
        print("加载Boss房间剧情失败")
        return False
    
    def _start_boss_defeat_story(self):
        """加载并显示Boss被击败后的剧情"""
        story_file = str(Config.STORY_JSON_BOSS_DEFEAT)
        if self.story_manager.load_story(story_file):
            self.ui.reset_story_gal_state()
            self.state = GameState.STORY
        else:
            print("加载Boss击败剧情失败")

    def _try_advance_npc_dialogue(self) -> bool:
        """PLAYING 时若 NPC 正在显示对话，推进一句。返回是否已处理。"""
        if self.state != GameState.PLAYING:
            return False
        current_room = self.room_manager.current_room
        if not current_room:
            return False
        for npc in current_room.npcs:
            if npc.is_showing_dialogue():
                npc.next_dialogue()
                self.sound_manager.play_button_sound()
                return True
        return False

    def _story_advance(self) -> None:
        """全屏剧情推进：下一句/刷满/结束，由空格/回车/Ctrl/左键共用。"""
        if self.state != GameState.STORY:
            return
        if self.story_manager.get_current_content() is None:
            self.state = GameState.PLAYING
            self.sound_manager.play_button_sound()
            return
        if not self.ui.text_display_complete:
            self.ui.skip_text_display()
            return
        if not self.story_manager.has_next():
            self.state = GameState.PLAYING
            self.sound_manager.play_button_sound()
            return
        self.story_manager.next_content()
    
    def _player_damaged(self, amount: float, *, contact: bool = False) -> None:
        """自机承伤 + DDA 记录；体碰时应用 DDA 接触倍率并取整。"""
        a = max(0.0, float(amount or 0.0))
        if a <= 0.0:
            return
        if contact:
            a = float(a) * float(self.runtime_balance.contact_damage_taken_mult())
            a = float(int(max(1, a)))
        self.runtime_balance.record_damage_taken(a)
        self.player.take_damage(int(a) if contact else a)
    
    def _maybe_dda_on_room_clear(self) -> None:
        """房间首次清空时房间结算，更新叙事清房数。"""
        r = self.room_manager.current_room
        if not r or not r.cleared:
            return
        key = (int(self.room_manager.current_floor), int(r.x), int(r.y))
        if key in self._dda_settled:
            return
        self._dda_settled.add(key)
        t = max(0.0, float(self.game_time) - float(self._room_enter_time))
        self.runtime_balance.on_room_cleared(self.player, t, r)
        self.narrative.rooms_cleared_total = int(self.narrative.rooms_cleared_total or 0) + 1

    def _player_near_npc(self, npc) -> bool:
        """与 NPC 对话需要进入交互距离，避免 E 被全局占用无法切房。"""
        dist = float(getattr(Config, "NPC_INTERACTION_DISTANCE", 80) or 80)
        px = float(self.player.x) + float(self.player.width) * 0.5
        py = float(self.player.y) + float(self.player.height) * (2.0 / 3.0)
        nx = float(npc.x) + float(getattr(npc, "width", 28)) * 0.5
        ny = float(npc.y) + float(getattr(npc, "height", 28)) * 0.5
        return math.hypot(px - nx, py - ny) < dist

    def _maybe_trigger_boss_room_story(self) -> None:
        """在 Boss 房内接近 Boss 时触发一次「预兆」演出（非进入相邻格即播）。"""
        r = self.room_manager.current_room
        if not r or r.room_type != Config.ROOM_TYPES["BOSS"]:
            return
        if not r.enemies:
            return
        key = (int(self.room_manager.current_floor), int(r.x), int(r.y))
        if key in self._boss_cine_shown:
            return
        boss = next((e for e in r.enemies if getattr(e, "enemy_type", None) == "boss"), None)
        if not boss:
            return
        # 接近到「交战距离」内再演（像素）
        eng = 300.0
        px = float(self.player.x) + float(self.player.width) * 0.5
        py = float(self.player.y) + float(self.player.height) * (2.0 / 3.0)
        bx = float(boss.x) + float(boss.width) * 0.5
        by = float(boss.y) + float(boss.height) * 0.5
        if math.hypot(px - bx, py - by) > eng:
            return
        if self._start_boss_room_story():
            self._boss_cine_shown.add(key)

    def _try_complete_run(self) -> bool:
        """最深层（MAX_FLOOR）终点传送：完成本局梦境，进入结局画面。"""
        r = self.room_manager.current_room
        if not r or r.room_type != Config.ROOM_TYPES["END"]:
            return False
        if int(self.room_manager.current_floor) < int(Config.MAX_FLOOR):
            return False
        if not r.level_portal_active or not r.level_portal_rect:
            return False
        pr = r.level_portal_rect
        prect = pygame.Rect(
            int(self.player.x),
            int(self.player.y),
            int(self.player.width),
            int(self.player.height),
        )
        if not (pr.colliderect(prect) or pr.inflate(20, 16).colliderect(prect)):
            return False
        self.ending_id = str(resolve_ending_id(self.narrative))
        self.state = GameState.ENDING
        self.sound_manager.play_button_sound()
        return True

    def run(self):
        """游戏主循环"""
        while self.running:
            # 处理事件
            self._handle_events()
            
            # 更新游戏
            self._update()
            
            # 渲染游戏
            self._render()
            
            # 控制帧率
            self.clock.tick(Config.FPS)
    
    def _handle_events(self):
        """处理游戏事件"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            elif event.type == pygame.KEYDOWN:
                self._handle_keydown(event.key)
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._handle_mouse_click(event.button, event.pos)
    
    def _handle_keydown(self, key):
        """处理键盘按下事件
        
        Args:
            key: 按键代码
        """
        if key == pygame.K_ESCAPE:
            if self.state == GameState.PLAYING:
                self.state = GameState.PAUSED
                self.sound_manager.play_button_sound()
            elif self.state == GameState.PAUSED:
                self.state = GameState.PLAYING
                self.sound_manager.play_button_sound()
            elif self.state == GameState.INVENTORY:
                self.state = GameState.PLAYING
                self.sound_manager.play_button_sound()
            elif self.state == GameState.STATS:
                self.state = GameState.PLAYING
                self.sound_manager.play_button_sound()
            elif self.state == GameState.STORY:
                self.state = GameState.PLAYING
                self.sound_manager.play_button_sound()
            elif self.state == GameState.ENDING:
                self.state = GameState.MENU
                self.sound_manager.play_button_sound()
            elif self.state == GameState.MENU:
                self.running = False
        
        elif key == pygame.K_SPACE:
            if self.state == GameState.MENU:
                self.new_game()
            elif self.state == GameState.GAME_OVER:
                self.new_game()
            elif self.state == GameState.ENDING:
                self.state = GameState.MENU
                self.sound_manager.play_button_sound()
            elif self.state == GameState.PLAYING:
                if self._try_advance_npc_dialogue():
                    return
            elif self.state == GameState.STORY:
                self._story_advance()
        elif key == pygame.K_LCTRL or key == pygame.K_RCTRL:
            if self.state == GameState.STORY:
                self._story_advance()
            elif self.state == GameState.PLAYING:
                if self._try_advance_npc_dialogue():
                    return
        
        elif key == pygame.K_t:
            if self.state == GameState.MENU:
                # 按T键启动剧情
                self.start_story()
        
        elif key == pygame.K_F3:
            if self.state in (GameState.PLAYING, GameState.PAUSED):
                self.show_fps = not self.show_fps
                self.sound_manager.play_button_sound()
        elif key == pygame.K_F5:
            if self.state in (GameState.PLAYING, GameState.PAUSED):
                if self.save_manager.save_game(self, 1):
                    print("已保存游戏进度（槽位 1，assets/saves/）")
                else:
                    print("游戏存档失败")
        
        elif key == pygame.K_F9:
            if self.state in (GameState.PLAYING, GameState.PAUSED):
                if self.save_manager.load_game(self, 1):
                    print("已加载游戏进度（槽位 1）")
                else:
                    print("未找到存档或加载失败")
        
        elif key == pygame.K_s:
            if self.state == GameState.STORY:
                # 按S键保存剧情进度
                save_slot = 1  # 默认保存到槽位1
                if self.story_manager.save_progress(save_slot):
                    print(f"剧情进度已保存到槽位 {save_slot}")
                else:
                    print("保存失败")
        
        elif key == pygame.K_l:
            if self.state == GameState.STORY:
                # 按L键加载剧情进度
                save_slot = 1  # 默认从槽位1加载
                if self.story_manager.load_progress(save_slot):
                    self.ui.reset_story_gal_state()
                    print(f"已从槽位 {save_slot} 加载剧情进度")
                else:
                    print("加载失败")
        
        elif key in (pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET):
            if self.state == GameState.STORY:
                step = -1 if key == pygame.K_LEFTBRACKET else 1
                self.ui.bump_story_read_speed(step)
                self.sound_manager.play_button_sound()
        
        elif key == pygame.K_END:
            if self.state == GameState.STORY:
                if self.story_manager.skip_entire_story():
                    self.ui.on_story_skipped_to_end()
                    self.sound_manager.play_button_sound()
        
        elif key == pygame.K_i:
            if self.state == GameState.PLAYING:
                self.state = GameState.INVENTORY
                self.sound_manager.play_button_sound()
            elif self.state == GameState.PAUSED:
                self.state = GameState.INVENTORY
                self.sound_manager.play_button_sound()
            elif self.state == GameState.INVENTORY:
                self.state = GameState.PLAYING
                self.sound_manager.play_button_sound()
        
        elif key == pygame.K_TAB:
            if self.state == GameState.PLAYING:
                self.state = GameState.STATS
                self.sound_manager.play_button_sound()
            elif self.state == GameState.PAUSED:
                self.state = GameState.STATS
                self.sound_manager.play_button_sound()
            elif self.state == GameState.STATS:
                self.state = GameState.PLAYING
                self.sound_manager.play_button_sound()
        
        elif key == pygame.K_e:
            # 通道 / 楼层传送优先于 NPC，避免「按 E 永远是对话」导致无法过门
            if self.state == GameState.PLAYING:
                if self.show_victory_portal and self._try_complete_run():
                    return
                if self.show_floor_portal and self._try_descend_floor():
                    return
                if self.nearby_exit:
                    self._transition_room(self.nearby_exit)
                    self.sound_manager.play_button_sound()
                    return
                current_room = self.room_manager.current_room
                if current_room:
                    for npc in current_room.npcs:
                        if not getattr(npc, "interactive", True):
                            continue
                        if self._player_near_npc(npc):
                            npc.start_dialogue()
                            self.sound_manager.play_button_sound()
                            return
                self._pickup_items()
            # 暂停状态下切换立绘
            elif self.state == GameState.PAUSED:
                self.ui.switch_portrait_next()
                self.sound_manager.play_button_sound()
        
        elif key == pygame.K_q:
            # 暂停状态下切换立绘
            if self.state == GameState.PAUSED:
                self.ui.switch_portrait_prev()
                self.sound_manager.play_button_sound()
        
        elif key == pygame.K_p:
            # 暂停状态下切换立绘信息显示
            if self.state == GameState.PAUSED:
                self.ui.toggle_portrait_info()
                self.sound_manager.play_button_sound()
        
        # 物品栏交互：数字键选择物品
        elif key in [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5,
                     pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9]:
            if self.state == GameState.INVENTORY:
                index = key - pygame.K_1
                self.ui.select_inventory_item(index, self.player.inventory)
            elif self.state == GameState.STORY:
                current_content = self.story_manager.get_current_content()
                if current_content and current_content.get("type") == "options":
                    index = key - pygame.K_1
                    choices = current_content.get("choices") or []
                    n = len(choices) if choices else len(current_content.get("options") or [])
                    if 0 <= index < n:
                        self.story_manager.apply_option_choice(index, self.narrative)
                        self.sound_manager.play_button_sound()
        
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.state == GameState.STORY:
                self._story_advance()
            elif self.state == GameState.INVENTORY:
                self.ui.use_selected_item(self.player.inventory, self.player)
            elif self.state == GameState.STATS:
                if self.ui.has_pending_stats():
                    self.ui.apply_pending_stats(self.player)
                    self.sound_manager.play_button_sound()
        
        # 删除键丢弃物品
        elif key == pygame.K_DELETE or key == pygame.K_BACKSPACE:
            if self.state == GameState.INVENTORY:
                if self.ui.selected_item_index >= 0 and self.ui.selected_item_index < len(self.player.inventory):
                    self.player.inventory.pop(self.ui.selected_item_index)
                    self.sound_manager.play_button_sound()
                    if self.ui.selected_item_index >= len(self.player.inventory):
                        self.ui.selected_item_index = len(self.player.inventory) - 1
    
    def _handle_mouse_click(self, button, pos):
        """处理鼠标点击事件
        
        Args:
            button: 鼠标按钮
            pos: 鼠标位置
        """
        if button == 1:  # 左键
            if self.state == GameState.STORY:
                self._story_advance()
            elif self.state == GameState.PLAYING:
                # 自机射击在 _update 中按住连发，此处不重复发弹以免双发
                pass
            elif self.state == GameState.PAUSED:
                # 处理立绘区域点击
                if self.ui.handle_portrait_click(pos):
                    self.sound_manager.play_button_sound()
            elif self.state == GameState.STATS:
                # 处理属性点分配按钮点击
                if self.ui.handle_stat_click(pos, self.player):
                    self.sound_manager.play_button_sound()
    
    def _update(self):
        """更新游戏状态"""
        if self.state == GameState.PLAYING:
            # 更新游戏时间
            self.game_time += 1 / Config.FPS
            self.runtime_balance.tick(self.player)
            self.runtime_balance.add_room_time(1.0 / float(Config.FPS))
            # 开题：俯视角、鼠标指向 + 左键连发
            self.player.aim_pos = (
                float(pygame.mouse.get_pos()[0]),
                float(pygame.mouse.get_pos()[1]),
            )
            m_left, _, _ = pygame.mouse.get_pressed()
            if m_left and self.player.try_shoot_at(self.player.aim_pos):
                now_ms = pygame.time.get_ticks()
                if now_ms - self._last_autofire_sfx_ms >= 80:
                    self.sound_manager.play_shoot_sound()
                    self._last_autofire_sfx_ms = now_ms
            
            # 更新玩家
            self.player.update()
            
            # 更新房间
            self.room_manager.update(self.player)
            self._maybe_dda_on_room_clear()
            self._maybe_trigger_boss_room_story()
            
            # 检查碰撞
            self._check_collisions()
            
            # 检查附近物品
            self._check_nearby_items()
            
            # 检查房间切换和通道交互
            self._check_room_transition()
            self._check_end_portal()
            
            # 检查游戏结束 / 特殊：额外命
            if self.player.health <= 0:
                ex = int(getattr(self.player, "extra_lives", 0) or 0)
                if ex > 0:
                    self.player.extra_lives = ex - 1
                    self.player.health = float(self.player.max_health) * 0.45
                    self.player.barrier = max(float(self.player.barrier), 12.0)
                    self.runtime_balance.tick(self.player)
                    self.sound_manager.play_button_sound()
                else:
                    self.narrative.deaths = int(self.narrative.deaths or 0) + 1
                    self.state = GameState.GAME_OVER
                    self.sound_manager.play_death_sound()
        
        elif self.state == GameState.STORY:
            # 更新剧情文本显示（Gal：分镜淡入淡出 + 仅在有当前块时跑逐字/自动下一句）
            delta_time = 1 / Config.FPS
            self.ui.update_background_fade(delta_time)
            self.ui.update_story_crossfade(delta_time)
            self.sound_manager.update_story_sounds()
            if self.story_manager.get_current_content() is not None:
                if self.ui.update_story_text(delta_time):
                    if self.story_manager.has_next():
                        self.story_manager.next_content()
                    else:
                        current_room = self.room_manager.current_room
                        if current_room and current_room.room_type == Config.ROOM_TYPES['BOSS']:
                            self.state = GameState.PLAYING
                        else:
                            self.state = GameState.PLAYING
    
    def _check_nearby_items(self):
        """检查玩家附近的物品"""
        current_room = self.room_manager.current_room
        if not current_room:
            self.nearby_item = None
            return
        
        # 检查玩家是否靠近任何物品
        pickup_range = 60
        self.nearby_item = None
        
        for item in current_room.items:
            distance = ((self.player.x - item.x) ** 2 + (self.player.y - item.y) ** 2) ** 0.5
            if distance < pickup_range:
                self.nearby_item = item
                break
    
    def _check_collisions(self):
        """检查碰撞"""
        current_room = self.room_manager.current_room
        if not current_room:
            return
        
        # 检查玩家子弹与敌人碰撞
        for bullet in self.player.bullets[:]:
            bullet_x = bullet['x']
            bullet_y = bullet['y']
            bullet_radius = bullet.get('radius', 4)
            
            for enemy in current_room.enemies[:]:
                if self._circle_rect_collision(bullet_x, bullet_y, bullet_radius, enemy):
                    if 'damage_base' in bullet:
                        dmg = final_damage_on_hit(
                            int(bullet['damage_base']),
                            bool(bullet.get('crit', False)),
                            str(bullet.get('affinity', 'neutral')),
                            enemy.enemy_type,
                        )
                        kx, ky = knockback_from_bullet(
                            float(bullet.get('dx', 0.0)), float(bullet.get('dy', 0.0))
                        )
                        enemy.take_damage(dmg, knock_vx=kx, knock_vy=ky)
                    else:
                        enemy.take_damage(
                            int(bullet.get('damage', 0)), knock_vx=0.0, knock_vy=0.0
                        )
                    
                    if bullet in self.player.bullets:
                        self.player.bullets.remove(bullet)
                    
                    if enemy.health <= 0:
                        current_room.enemies.remove(enemy)
                        self.score += 100
                        self.player.gain_exp(
                            int(enemy.exp_value),
                            dda_mult=self.runtime_balance.exp_gain_multiplier(),
                        )
                        self.player.kills += 1
                        
                        if enemy.should_drop_item():
                            item = ItemGenerator.generate_random_item(
                                enemy.x,
                                enemy.y,
                                self.player.luck,
                                enemy.enemy_type == "boss",
                                floor=int(self.room_manager.current_floor),
                                player_level=int(self.player.level),
                                dda=self.runtime_balance,
                            )
                            current_room.items.append(item)
                        
                        # 检查是否是Boss被击败
                        if enemy.enemy_type == 'boss':
                            self.narrative.boss_defeats = int(self.narrative.boss_defeats or 0) + 1
                            self.narrative.dream_points = int(self.narrative.dream_points or 0) + 1
                            # Boss被完全击败，触发第三段剧情
                            self._start_boss_defeat_story()
                    
                    break
        
        # 检查敌人子弹与玩家碰撞（判定在子弹类 check_collision 内）
        for enemy in current_room.enemies:
            for bullet in enemy.bullets[:]:
                if isinstance(bullet, EnemyBullet):
                    if bullet.check_collision(self.player):
                        self._player_damaged(float(bullet.damage))
                        if getattr(enemy, "spawn_danmaku_hit_fx", None):
                            enemy.spawn_danmaku_hit_fx(*bullet.hit_fx_position())
                        if bullet in enemy.bullets:
                            enemy.bullets.remove(bullet)
                        if getattr(enemy, "release_enemy_bullet", None):
                            enemy.release_enemy_bullet(bullet)
                    continue
                bullet_x = bullet["x"]
                bullet_y = bullet["y"]
                bullet_radius = bullet.get("radius", 3)
                if self._circle_rect_collision(bullet_x, bullet_y, bullet_radius, self.player):
                    self._player_damaged(float(bullet.get("damage", 1.0)))
                    if getattr(enemy, "spawn_danmaku_hit_fx", None):
                        enemy.spawn_danmaku_hit_fx(bullet_x, bullet_y)
                    if bullet in enemy.bullets:
                        enemy.bullets.remove(bullet)
                    if getattr(enemy, "release_enemy_bullet", None):
                        enemy.release_enemy_bullet(bullet)
        
        # 检查激光碰撞（线段判定封装在 check_straight_laser_hit）
        for enemy in current_room.enemies:
            if hasattr(enemy, "laser_active") and enemy.laser_active:
                if check_straight_laser_hit(enemy, self.player):
                    self._player_damaged(0.5)
                    self.sound_manager.play_laser_sound()
        
        # 检查普通敌人与玩家的物理碰撞
        current_time = pygame.time.get_ticks()
        for enemy in current_room.enemies:
            if enemy.enemy_type != 'boss':  # 只对普通敌人进行碰撞检测
                if self._circle_rect_collision(
                    self.player.x + self.player.width / 2,
                    self.player.y + self.player.height * 2 / 3,
                    float(self.player.hitbox_radius),
                    enemy
                ):
                    if current_time - enemy.last_collision_time > enemy.collision_cooldown:
                        cdmg = max(
                            1.0,
                            float(
                                max(1, getattr(enemy, "damage", 1))
                                * float(Config.CONTACT_DAMAGE_FRAC)
                            ),
                        )
                        self._player_damaged(cdmg, contact=True)
                        # 更新碰撞时间
                        enemy.last_collision_time = current_time
                        # 播放伤害音效
                        self.sound_manager.play_death_sound()
    
    def _circle_rect_collision(self, cx, cy, radius, rect_obj):
        """检查圆形与矩形的碰撞"""
        # 对于玩家，使用圆形碰撞检测
        if hasattr(rect_obj, 'hitbox_radius'):
            # 玩家对象，使用圆形碰撞，碰撞点调整到腰部区域
            player_center_x = rect_obj.x + rect_obj.width / 2
            player_center_y = rect_obj.y + rect_obj.height * 2 / 3
            distance = ((cx - player_center_x) ** 2 + (cy - player_center_y) ** 2) ** 0.5
            return distance < (radius + rect_obj.hitbox_radius)
        else:
            # 其他对象，使用原来的矩形碰撞
            closest_x = max(rect_obj.x, min(cx, rect_obj.x + rect_obj.width))
            closest_y = max(rect_obj.y, min(cy, rect_obj.y + rect_obj.height))
            
            distance_x = cx - closest_x
            distance_y = cy - closest_y
            distance_squared = distance_x ** 2 + distance_y ** 2
            
            return distance_squared <= radius ** 2
    
    def _point_to_line_distance(self, px, py, x1, y1, x2, y2):
        """计算点到线段的距离"""
        import math
        
        dx = x2 - x1
        dy = y2 - y1
        
        if dx == 0 and dy == 0:
            return math.sqrt((px - x1) ** 2 + (py - y1) ** 2)
        
        t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx ** 2 + dy ** 2)))
        
        closest_x = x1 + t * dx
        closest_y = y1 + t * dy
        
        return math.sqrt((px - closest_x) ** 2 + (py - closest_y) ** 2)
    
    def _pickup_items(self):
        """拾取物品"""
        current_room = self.room_manager.current_room
        if not current_room:
            return
        
        for item in current_room.items[:]:
            if self.player.collides_with(item):
                if self.player.pickup_item(item):
                    current_room.items.remove(item)
                    self.sound_manager.play_pickup_sound()
                    break
    
    def _transition_room(self, direction):
        """切换房间
        
        Args:
            direction: 方向 ('up', 'down', 'left', 'right')
        """
        current_room = self.room_manager.current_room
        if not current_room:
            return
        
        # 切换房间（DDA 影响遇敌生成）
        self.room_manager.transition_room(direction, dda=self.runtime_balance)
        self.runtime_balance.on_room_enter()
        self._room_enter_time = float(self.game_time)
        
        # 放置玩家到新房间的适当位置
        margin = 50
        if direction == 'up':
            self.player.y = Config.SCREEN_HEIGHT - margin
        elif direction == 'down':
            self.player.y = margin
        elif direction == 'left':
            self.player.x = Config.SCREEN_WIDTH - margin
        elif direction == 'right':
            self.player.x = margin
        # Boss 房「预兆」剧情在 _maybe_trigger_boss_room_story 中（接近 Boss 再播，不过门即播）
    
    def _check_room_transition(self):
        """检查房间切换"""
        current_room = self.room_manager.current_room
        
        if not current_room:
            return
        
        can_leave = current_room.cleared or current_room.room_type == Config.ROOM_TYPES['START']
        
        if not can_leave:
            self.nearby_exit = None
            self.show_exit_button = False
            return
        
        margin = 50
        exit_distance = 70  # 通道检测距离
        
        # 检查玩家是否靠近通道
        self.nearby_exit = None
        self.show_exit_button = False
        
        if self.player.y < exit_distance and current_room.connections['up']:
            self.nearby_exit = 'up'
            self.show_exit_button = True
        elif self.player.y > Config.SCREEN_HEIGHT - exit_distance and current_room.connections['down']:
            self.nearby_exit = 'down'
            self.show_exit_button = True
        elif self.player.x < exit_distance and current_room.connections['left']:
            self.nearby_exit = 'left'
            self.show_exit_button = True
        elif self.player.x > Config.SCREEN_WIDTH - exit_distance and current_room.connections['right']:
            self.nearby_exit = 'right'
            self.show_exit_button = True
    
    def _check_end_portal(self) -> None:
        """终点房：中层可下楼；最深层为「完成梦境」终局出口。"""
        self.show_floor_portal = False
        self.show_victory_portal = False
        if self.state != GameState.PLAYING:
            return
        r = self.room_manager.current_room
        if not r or r.room_type != Config.ROOM_TYPES["END"]:
            return
        if not r.level_portal_active or not r.level_portal_rect:
            return
        pr = r.level_portal_rect
        prect = pygame.Rect(
            int(self.player.x),
            int(self.player.y),
            int(self.player.width),
            int(self.player.height),
        )
        in_zone = pr.colliderect(prect) or pr.inflate(20, 16).colliderect(prect)
        if not in_zone:
            return
        if int(self.room_manager.current_floor) >= int(Config.MAX_FLOOR):
            self.show_victory_portal = True
            return
        self.show_floor_portal = True
    
    def _try_descend_floor(self) -> bool:
        """进入下一楼层：重开图、玩家回中心。"""
        r = self.room_manager.current_room
        if not r or r.room_type != Config.ROOM_TYPES["END"]:
            return False
        if not r.level_portal_active:
            return False
        if self.room_manager.current_floor >= int(Config.MAX_FLOOR):
            return False
        if not self.room_manager.descend_to_next_floor():
            return False
        self.player.x = Config.SCREEN_WIDTH // 2
        self.player.y = Config.SCREEN_HEIGHT // 2
        self.level = self.room_manager.current_floor
        self.runtime_balance.on_room_enter()
        self._room_enter_time = float(self.game_time)
        self.show_victory_portal = False
        self.sound_manager.play_button_sound()
        return True
    
    def _render(self):
        """渲染游戏画面"""
        self.screen.fill(Config.COLORS['BLACK'])
        
        if self.state == GameState.MENU:
            self.ui.render_menu()
        
        elif self.state == GameState.PLAYING:
            self.room_manager.render(self.screen)
            self.player.render(self.screen)
            
            # 渲染拾取提示
            if self.nearby_item:
                self.ui.render_pickup_prompt(self.nearby_item, (self.player.x, self.player.y))
            
            # 渲染通道交互按钮
            if self.show_exit_button:
                self.ui.render_exit_button(self.nearby_exit)
            
            # 渲染NPC对话
            current_room = self.room_manager.current_room
            if current_room:
                for npc in current_room.npcs:
                    if npc.is_showing_dialogue():
                        self.ui.render_dialogue(npc.get_current_dialogue())
            
            _fps = None
            if self.show_fps:
                _fps = f"{float(self.clock.get_fps()):.0f} FPS"
            self.ui.render_game_ui(
                self.player,
                self.room_manager.current_room,
                self.score,
                self.level,
                self.room_manager,
                fps_text=_fps,
            )
            if self.show_victory_portal:
                self.ui.render_victory_portal_hint()
            elif self.show_floor_portal:
                self.ui.render_floor_portal_hint()
        
        elif self.state == GameState.PAUSED:
            self.room_manager.render(self.screen)
            self.player.render(self.screen)
            self.ui.render_pause_menu()
        
        elif self.state == GameState.INVENTORY:
            self.room_manager.render(self.screen)
            self.player.render(self.screen)
            self.ui.render_inventory(self.player.inventory)
        
        elif self.state == GameState.STATS:
            self.room_manager.render(self.screen)
            self.player.render(self.screen)
            self.ui.render_stats(self.player)
        
        elif self.state == GameState.GAME_OVER:
            self.ui.render_game_over(self.score, self.narrative)
        
        elif self.state == GameState.ENDING:
            self.ui.render_ending(self.ending_id, self.narrative, self.score)
        
        elif self.state == GameState.STORY:
            # 渲染剧情界面
            self.ui.render_story(self.story_manager)
        
        pygame.display.flip()
