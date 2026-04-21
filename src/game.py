"""
游戏主类
管理游戏的主循环、状态和场景
"""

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

class GameState(Enum):
    """游戏状态枚举"""
    MENU = 'menu'
    PLAYING = 'playing'
    PAUSED = 'paused'
    GAME_OVER = 'game_over'
    INVENTORY = 'inventory'
    STATS = 'stats'
    STORY = 'story'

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
        
        # 生成新地图
        self.room_manager.generate_map()
        
        # 在起始房间添加NPC
        from src.npc import NPC
        start_room = self.room_manager.current_room
        if start_room and start_room.room_type == Config.ROOM_TYPES['START']:
            npc = NPC(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2, 'default')
            start_room.npcs.append(npc)
        
        # 播放按钮音效
        self.sound_manager.play_button_sound()
        
        # 加载并显示第一段剧情
        self._start_first_story()
        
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
    
    def _start_boss_room_story(self):
        """加载并显示Boss房间的剧情"""
        story_file = str(Config.STORY_JSON_BOSS_ROOM)
        if self.story_manager.load_story(story_file):
            self.ui.reset_story_gal_state()
            self.state = GameState.STORY
        else:
            print("加载Boss房间剧情失败")
    
    def _start_boss_defeat_story(self):
        """加载并显示Boss被击败后的剧情"""
        story_file = str(Config.STORY_JSON_BOSS_DEFEAT)
        if self.story_manager.load_story(story_file):
            self.ui.reset_story_gal_state()
            self.state = GameState.STORY
        else:
            print("加载Boss击败剧情失败")
    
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
            elif self.state == GameState.MENU:
                self.running = False
        
        elif key == pygame.K_SPACE:
            if self.state == GameState.MENU:
                self.new_game()
            elif self.state == GameState.GAME_OVER:
                self.new_game()
            elif self.state == GameState.STORY:
                if self.story_manager.get_current_content() is None:
                    self.state = GameState.PLAYING
                    self.sound_manager.play_button_sound()
                elif not self.ui.text_display_complete:
                    self.ui.skip_text_display()
                else:
                    if not self.story_manager.has_next():
                        self.state = GameState.PLAYING
                        self.sound_manager.play_button_sound()
                    else:
                        self.story_manager.next_content()
        elif key == pygame.K_LCTRL or key == pygame.K_RCTRL:
            if self.state == GameState.STORY:
                if self.story_manager.get_current_content() is None:
                    self.state = GameState.PLAYING
                elif self.ui.text_display_complete:
                    if self.story_manager.has_next():
                        self.story_manager.next_content()
                    else:
                        self.state = GameState.PLAYING
                        self.sound_manager.play_button_sound()
                else:
                    self.ui.skip_text_display()
            elif self.state == GameState.PLAYING:
                # 检查是否有NPC正在显示对话
                current_room = self.room_manager.current_room
                if current_room:
                    for npc in current_room.npcs:
                        if npc.is_showing_dialogue():
                            # 继续下一段对话
                            npc.next_dialogue()
                            self.sound_manager.play_button_sound()
                            return
        
        elif key == pygame.K_t:
            if self.state == GameState.MENU:
                # 按T键启动剧情
                self.start_story()
        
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
            # 拾取物品
            if self.state == GameState.PLAYING:
                # 检查是否可以与NPC交互
                current_room = self.room_manager.current_room
                if current_room:
                    for npc in current_room.npcs:
                        if npc.interactive:
                            npc.start_dialogue()
                            self.sound_manager.play_button_sound()
                            return
                # 检查是否可以通过通道
                if self.nearby_exit:
                    self._transition_room(self.nearby_exit)
                    self.sound_manager.play_button_sound()
                    return
                # 否则拾取物品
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
                        self.story_manager.apply_option_choice(index)
                        self.sound_manager.play_button_sound()
        
        elif key == pygame.K_RETURN:
            if self.state == GameState.INVENTORY:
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
            if self.state == GameState.PLAYING:
                # 玩家射击
                self.player.shoot(pos)
                self.sound_manager.play_shoot_sound()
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
            
            # 更新玩家
            self.player.update()
            
            # 更新房间
            self.room_manager.update(self.player)
            
            # 检查碰撞
            self._check_collisions()
            
            # 检查附近物品
            self._check_nearby_items()
            
            # 检查房间切换和通道交互
            self._check_room_transition()
            
            # 检查游戏结束
            if self.player.health <= 0:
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
                    enemy.take_damage(bullet['damage'])
                    
                    if bullet in self.player.bullets:
                        self.player.bullets.remove(bullet)
                    
                    if enemy.health <= 0:
                        current_room.enemies.remove(enemy)
                        self.score += 100
                        self.player.gain_exp(enemy.exp_value)
                        self.player.kills += 1
                        
                        if enemy.should_drop_item():
                            item = ItemGenerator.generate_random_item(
                                enemy.x, enemy.y,
                                self.player.luck,
                                enemy.enemy_type == 'boss'
                            )
                            current_room.items.append(item)
                        
                        # 检查是否是Boss被击败
                        if enemy.enemy_type == 'boss':
                            # Boss被完全击败，触发第三段剧情
                            self._start_boss_defeat_story()
                    
                    break
        
        # 检查敌人子弹与玩家碰撞（判定在子弹类 check_collision 内）
        for enemy in current_room.enemies:
            for bullet in enemy.bullets[:]:
                if isinstance(bullet, EnemyBullet):
                    if bullet.check_collision(self.player):
                        self.player.take_damage(bullet.damage)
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
                    self.player.take_damage(bullet["damage"])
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
                    self.player.take_damage(0.5)
                    self.sound_manager.play_laser_sound()
        
        # 检查普通敌人与玩家的物理碰撞
        current_time = pygame.time.get_ticks()
        for enemy in current_room.enemies:
            if enemy.enemy_type != 'boss':  # 只对普通敌人进行碰撞检测
                if self._circle_rect_collision(
                    self.player.x + self.player.width / 2,
                    self.player.y + self.player.height * 2 / 3,
                    self.player.hitbox_radius,
                    enemy
                ):
                    # 检查碰撞冷却时间
                    if current_time - enemy.last_collision_time > enemy.collision_cooldown:
                        # 普通敌人碰撞造成1点伤害
                        self.player.take_damage(1)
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
        
        # 切换房间
        self.room_manager.transition_room(direction)
        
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
        
        # 检查是否进入Boss房间
        new_room = self.room_manager.current_room
        if new_room and new_room.room_type == Config.ROOM_TYPES['BOSS']:
            # 进入Boss房间，触发第二段剧情
            self._start_boss_room_story()
    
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
            
            self.ui.render_game_ui(
                self.player,
                self.room_manager.current_room,
                self.score,
                self.level,
            )
        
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
            self.ui.render_game_over(self.score)
        
        elif self.state == GameState.STORY:
            # 渲染剧情界面
            self.ui.render_story(self.story_manager)
        
        pygame.display.flip()
