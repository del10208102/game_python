"""
用户界面类
管理游戏的UI渲染，包含角色立绘展示功能
"""

import pygame
import os
from src.config import Config
from src.portrait import PortraitManager
from src.sound_manager import SoundManager
from src.item import ItemGenerator

class UI:
    """用户界面类"""
    
    def __init__(self, screen):
        """初始化UI
        
        Args:
            screen: Pygame屏幕对象
        """
        self.screen = screen
        self.room_manager = None  # 由 Game 注入，供小地图显示全图房间
        
        # 初始化字体
        self._init_fonts()
        
        # 初始化立绘管理器
        self.portrait_manager = PortraitManager()
        
        # 初始化音效管理器
        self.sound_manager = SoundManager()
        
        # 立绘展示状态
        self.portrait_scale = 1.0
        self.show_portrait_info = True
        self.portrait_animation_timer = 0
        
        # 物品栏状态
        self.selected_item_index = -1
        self.inventory_scroll = 0
        
        # 拾取提示状态
        self.pickup_prompt_item = None
        self.pickup_prompt_timer = 0
        
        # 属性点分配状态
        self.pending_stat_changes = {
            'max_health': 0,
            'damage': 0,
            'speed': 0,
            'fire_rate': 0,
            'luck': 0
        }
        self.stat_buttons = []
        
        # 剧情文本显示状态
        self.text_display_timer = 0
        self.text_display_speed = 1.0 / 38.0  # 每字符耗时（秒），约 38 字/秒
        self.current_display_text = ""
        self.full_text = ""
        self.text_display_complete = False
        self.auto_play = False
        self.auto_play_delay = 2.0  # 自动播放延迟
        self.auto_play_timer = 0
        self._last_story_block_id = None
        self._story_body_color = Config.COLORS["WHITE"]
        self._story_speaker_color = Config.COLORS["CYAN"]
        # Gal 分镜：倍速、块间过渡、占位立绘（无图时）
        self.story_read_speed_mult = 1.0
        self._story_base_cps = 38.0
        self.story_crossfade = 0.0
        self.STORY_CROSSFADE_DURATION = 0.22
        self.story_use_image_portrait = False
        
        # 背景场景状态
        self.current_background = None
        self.target_background = None
        self.fade_alpha = 0
        self.fade_duration = 1.0  # 淡入淡出持续时间
        self.fade_timer = 0
        self.fade_direction = 0  # 0: 无, 1: 淡入, -1: 淡出
    
    def set_room_manager(self, room_manager):
        """由 Game 调用，使小地图能遍历 RoomManager.rooms。"""
        self.room_manager = room_manager
    
    def _init_fonts(self):
        """初始化字体"""
        # 尝试加载自定义字体
        font_path = os.path.join('assets', 'font.ttf')
        try:
            self.font = pygame.font.Font(font_path, Config.UI_FONT_SIZE)
            self.title_font = pygame.font.Font(font_path, 48)
            self.large_font = pygame.font.Font(font_path, 32)
            self.small_font = pygame.font.Font(font_path, 14)
            print(f"成功加载自定义字体: {font_path}")
            return
        except Exception as e:
            print(f"加载自定义字体失败: {e}")
        
        # 如果自定义字体加载失败，尝试系统字体
        chinese_fonts = [
            "SimHei",
            "Microsoft YaHei",
            "SimSun",
            "FangSong",
            "KaiTi",
            "Arial Unicode MS",
            "Noto Sans CJK SC",
        ]
        
        font_loaded = False
        for font_name in chinese_fonts:
            try:
                self.font = pygame.font.SysFont(font_name, Config.UI_FONT_SIZE)
                self.title_font = pygame.font.SysFont(font_name, 48)
                self.large_font = pygame.font.SysFont(font_name, 32)
                self.small_font = pygame.font.SysFont(font_name, 14)
                
                test_surface = self.font.render("测试", True, (255, 255, 255))
                if test_surface.get_width() > 10:
                    font_loaded = True
                    break
            except:
                continue
        
        if not font_loaded:
            self.font = pygame.font.Font(None, Config.UI_FONT_SIZE)
            self.title_font = pygame.font.Font(None, 48)
            self.large_font = pygame.font.Font(None, 32)
            self.small_font = pygame.font.Font(None, 14)
    
    def render_menu(self):
        """渲染主菜单"""
        # 深色渐变底
        for y in range(Config.SCREEN_HEIGHT):
            t = y / max(1, Config.SCREEN_HEIGHT - 1)
            r = int(32 + (20 - 32) * t)
            g = int(44 + (28 - 44) * t)
            b = int(58 + (40 - 58) * t)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (Config.SCREEN_WIDTH, y))
        
        # 在主菜单也显示立绘
        self._render_menu_portrait()
        
        # 标题区半透明底
        title_bg = pygame.Surface((min(720, Config.SCREEN_WIDTH - 40), 120), pygame.SRCALPHA)
        title_bg.fill((0, 0, 0, 120))
        tb_rect = title_bg.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 3 + 10))
        self.screen.blit(title_bg, tb_rect)
        
        title = self.title_font.render("AI 梦境迷宫", True, Config.COLORS['GOLD'])
        title_rect = title.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 3 - 8))
        self.screen.blit(title, title_rect)
        
        subtitle = self.font.render("AI Dream Maze", True, Config.COLORS['LIGHT_GRAY'])
        subtitle_rect = subtitle.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 3 + 38))
        self.screen.blit(subtitle, subtitle_rect)
        
        start_text = self.large_font.render("按 SPACE 开始游戏", True, Config.COLORS['WHITE'])
        start_rect = start_text.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2 - 10))
        self.screen.blit(start_text, start_rect)
        
        controls = [
            "WASD / 方向键 — 移动",
            "鼠标左键 — 射击",
            "ESC — 暂停 / 继续（游戏中）",
            "E — 拾取 / 对话 / 使用通道",
            "I — 背包    TAB — 属性",
            "T — 文本剧情（主菜单）",
            "剧情中：[ ] 倍速　End 全跳过　Ctrl 连进",
            "ESC — 退出（主菜单）",
        ]
        
        line_h = 22
        base_y = Config.SCREEN_HEIGHT // 2 + 55
        for i, text in enumerate(controls):
            control_text = self.font.render(text, True, Config.COLORS['LIGHT_GRAY'])
            control_rect = control_text.get_rect(center=(Config.SCREEN_WIDTH // 2, base_y + i * line_h))
            self.screen.blit(control_text, control_rect)
    
    def _render_menu_portrait(self):
        """在主菜单渲染角色立绘"""
        portrait = self.portrait_manager.get_current_portrait()
        if portrait:
            # 在右侧显示立绘
            portrait_width = 250
            portrait_height = 400
            portrait_x = Config.SCREEN_WIDTH - portrait_width - 30
            portrait_y = Config.SCREEN_HEIGHT - portrait_height - 30
            
            # 获取缩放后的立绘
            portrait_image = portrait.get_scaled_image(portrait_width, portrait_height)
            
            # 绘制立绘背景框
            bg_rect = pygame.Rect(portrait_x - 10, portrait_y - 10, 
                                 portrait_width + 20, portrait_height + 20)
            pygame.draw.rect(self.screen, (101, 67, 33), bg_rect, border_radius=10)
            pygame.draw.rect(self.screen, (139, 69, 19), bg_rect, 3, border_radius=10)
            
            # 绘制立绘
            self.screen.blit(portrait_image, (portrait_x, portrait_y))
            
            # 显示角色名称
            name_text = self.font.render(portrait.name, True, Config.COLORS['GOLD'])
            name_rect = name_text.get_rect(centerx=portrait_x + portrait_width // 2, 
                                          top=portrait_y - 35)
            self.screen.blit(name_text, name_rect)
    
    def render_game_ui(self, player, current_room, score, level, room_manager=None, fps_text=None):
        """渲染游戏 HUD（左上信息 + 血条/经验条 + 小地图 + 可选 FPS）"""
        ui_rect = pygame.Rect(8, 8, 218, 168)
        hud = pygame.Surface((ui_rect.width, ui_rect.height), pygame.SRCALPHA)
        hud.fill((25, 32, 48, 220))
        pygame.draw.rect(hud, (120, 140, 170), hud.get_rect(), 2, border_radius=10)
        self.screen.blit(hud, ui_rect.topleft)
        
        pad_x, y = 18, 16
        rm = room_manager or self.room_manager
        floor_n = int(rm.current_floor) if rm else int(level)
        max_f = int(Config.MAX_FLOOR)
        level_text = self.font.render(
            f"第 {floor_n} 层 / 共 {max_f} 层", True, Config.COLORS["WHITE"]
        )
        self.screen.blit(level_text, (pad_x, y))
        
        y += 26
        if current_room:
            room_text = self.font.render(f"房间 Room ({current_room.x}, {current_room.y})", True, Config.COLORS['LIGHT_GRAY'])
            self.screen.blit(room_text, (pad_x, y))
            y += 24
        
        score_text = self.font.render(f"分数 Score {score}", True, Config.COLORS['WHITE'])
        self.screen.blit(score_text, (pad_x, y))
        y += 24
        extra = []
        b = float(getattr(player, "barrier", 0.0) or 0.0)
        if b > 0.1:
            extra.append(f"护 {int(b)}")
        el = int(getattr(player, "extra_lives", 0) or 0)
        if el > 0:
            extra.append(f"命+{el}")
        if extra:
            ex = self.small_font.render(" · ".join(extra), True, Config.COLORS['CYAN'])
            self.screen.blit(ex, (pad_x, y))
            y += 20
        
        hp_ratio = 0.0
        if getattr(player, "max_health", 0) > 0:
            hp_ratio = max(0.0, min(1.0, player.health / player.max_health))
        bar_w, bar_h = 190, 12
        bx, by = pad_x - 2, y
        pygame.draw.rect(self.screen, (40, 40, 50), (bx, by, bar_w, bar_h), border_radius=4)
        fill_w = max(0, int(bar_w * hp_ratio))
        hp_color = (46, 204, 113) if hp_ratio > 0.35 else (241, 196, 15) if hp_ratio > 0.15 else (231, 76, 60)
        if fill_w > 0:
            pygame.draw.rect(self.screen, hp_color, (bx, by, fill_w, bar_h), border_radius=4)
        pygame.draw.rect(self.screen, (90, 100, 120), (bx, by, bar_w, bar_h), 1, border_radius=4)
        health_text = self.small_font.render(f"HP {int(player.health)}/{int(player.max_health)}", True, Config.COLORS['WHITE'])
        self.screen.blit(health_text, (bx + bar_w + 8, by - 2))
        y += bar_h + 10
        
        exp_denom = max(1, int(player.exp_to_next_level))
        exp_ratio = max(0.0, min(1.0, player.exp / exp_denom))
        ex_w, ex_h = 190, 8
        pygame.draw.rect(self.screen, (40, 40, 50), (pad_x - 2, y, ex_w, ex_h), border_radius=3)
        ex_fill = max(0, int(ex_w * exp_ratio))
        if ex_fill > 0:
            pygame.draw.rect(self.screen, (100, 180, 255), (pad_x - 2, y, ex_fill, ex_h), border_radius=3)
        exp_text = self.small_font.render(f"Lv{player.level} EXP {player.exp}/{player.exp_to_next_level}", True, Config.COLORS['LIGHT_GRAY'])
        self.screen.blit(exp_text, (pad_x - 2, y + ex_h + 4))
        
        if fps_text:
            ft = self.small_font.render(str(fps_text), True, Config.COLORS["CYAN"])
            self.screen.blit(ft, (pad_x, Config.SCREEN_HEIGHT - 24))
        self._render_minimap(current_room)
    
    def render_floor_portal_hint(self) -> None:
        """终点房下楼提示（与 room 中传送区配合）。"""
        t = self.small_font.render(
            "按 E 键 · 前往下一层", True, Config.COLORS["YELLOW"]
        )
        rect = t.get_rect(centerx=Config.SCREEN_WIDTH // 2, bottom=Config.SCREEN_HEIGHT - 24)
        self.screen.blit(t, rect)

    def render_victory_portal_hint(self) -> None:
        """最深层终点：无下层可下时，完成本局与结局（TASKS 第七节多结局）。"""
        t = self.small_font.render(
            "按 E 键 · 完成梦境并观看结局", True, Config.COLORS["GOLD"]
        )
        rect = t.get_rect(centerx=Config.SCREEN_WIDTH // 2, bottom=Config.SCREEN_HEIGHT - 24)
        self.screen.blit(t, rect)
    
    def _render_minimap(self, current_room):
        """渲染小地图 - 优化版本：显示已探索房间"""
        minimap_x, minimap_y = Config.MINIMAP_POSITION
        minimap_size = Config.MINIMAP_SIZE
        cell_size = minimap_size // Config.MAP_SIZE
        
        # 创建半透明表面
        minimap_surface = pygame.Surface((minimap_size, minimap_size), pygame.SRCALPHA)
        
        # 绘制背景（半透明深蓝色）
        pygame.draw.rect(minimap_surface, (30, 40, 60, 180), 
                        (0, 0, minimap_size, minimap_size), border_radius=10)
        
        rooms = self.room_manager.rooms if self.room_manager else []
        
        # 绘制所有房间
        for room in rooms:
            # 计算房间在地图上的位置
            room_map_x = room.x * cell_size
            room_map_y = room.y * cell_size
            
            
            # 区分已探索和未探索
            if room.explored:
                # 已探索房间 - 绿色填充
                room_color = (46, 204, 113, 180)
                # 绘制房间方块
                room_rect = pygame.Rect(room_map_x, room_map_y, cell_size - 2, cell_size - 2)
                pygame.draw.rect(minimap_surface, room_color, room_rect, border_radius=3)
            else:
                # 未探索房间 - 深色填充
                room_color = (52, 73, 94, 180)
                # 绘制房间方块（空心）
                room_rect = pygame.Rect(room_map_x, room_map_y, cell_size - 2, cell_size - 2)
                pygame.draw.rect(minimap_surface, room_color, room_rect, 1, border_radius=3)
            
            # 当前房间 - 黄色高亮
            if current_room and room.x == current_room.x and room.y == current_room.y:
                # 高亮当前房间
                highlight_rect = pygame.Rect(room_map_x, room_map_y, cell_size, cell_size)
                pygame.draw.rect(minimap_surface, (255, 215, 0), highlight_rect, border_radius=4)
        
        # 绘制边框
        pygame.draw.rect(minimap_surface, (100, 100, 120), 
                        (0, 0, minimap_size, minimap_size), 2, border_radius=10)
        
        # 将表面绘制到屏幕
        self.screen.blit(minimap_surface, (minimap_x, minimap_y))
        map_label = self.small_font.render("地图", True, Config.COLORS['LIGHT_GRAY'])
        self.screen.blit(map_label, (minimap_x + 6, minimap_y + minimap_size + 4))
    
    def render_pause_menu(self):
        """渲染暂停菜单（带角色立绘展示）"""
        # 半透明遮罩
        overlay = pygame.Surface((Config.SCREEN_WIDTH, Config.SCREEN_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(180)
        self.screen.blit(overlay, (0, 0))
        
        # 左侧：角色立绘展示区域
        self._render_portrait_panel()
        
        # 右侧：暂停菜单
        self._render_pause_menu_panel()
    
    def _render_portrait_panel(self):
        """渲染角色立绘展示面板"""
        # 面板尺寸和位置
        panel_width = 320
        panel_height = 500
        panel_x = 50
        panel_y = (Config.SCREEN_HEIGHT - panel_height) // 2
        
        # 绘制面板背景
        panel_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        pygame.draw.rect(self.screen, (139, 69, 19), panel_rect, border_radius=15)
        pygame.draw.rect(self.screen, (101, 67, 33), panel_rect, 4, border_radius=15)
        
        # 获取当前立绘
        portrait = self.portrait_manager.get_current_portrait()
        if portrait:
            # 立绘尺寸
            portrait_max_width = panel_width - 40
            portrait_max_height = 350
            
            # 获取缩放后的立绘
            portrait_image = portrait.get_scaled_image(portrait_max_width, portrait_max_height)
            portrait_w, portrait_h = portrait_image.get_size()
            
            # 居中显示立绘
            portrait_x = panel_x + (panel_width - portrait_w) // 2
            portrait_y = panel_y + 60
            
            # 绘制立绘背景
            portrait_bg = pygame.Rect(portrait_x - 5, portrait_y - 5, 
                                     portrait_w + 10, portrait_h + 10)
            pygame.draw.rect(self.screen, (80, 50, 30), portrait_bg, border_radius=8)
            
            # 绘制立绘
            self.screen.blit(portrait_image, (portrait_x, portrait_y))
            
            # 绘制角色名称
            name_text = self.large_font.render(portrait.name, True, Config.COLORS['GOLD'])
            name_rect = name_text.get_rect(centerx=panel_x + panel_width // 2, 
                                          top=panel_y + 15)
            self.screen.blit(name_text, name_rect)
            
            # 绘制角色描述（如果启用）
            if self.show_portrait_info:
                self._render_portrait_description(portrait, panel_x, panel_y + portrait_h + 70, panel_width)
        
        # 绘制切换提示
        hint_text = self.small_font.render("<- Click arrows or Press Q/E to switch ->", True, Config.COLORS['LIGHT_GRAY'])
        hint_rect = hint_text.get_rect(centerx=panel_x + panel_width // 2, 
                                      top=panel_y + panel_height - 30)
        self.screen.blit(hint_text, hint_rect)
        
        # 绘制左右切换按钮
        self._render_navigation_buttons(panel_x, panel_y, panel_width, panel_height)
    
    def _render_portrait_description(self, portrait, x, y, width):
        """渲染角色描述"""
        # 描述背景
        desc_height = 60
        desc_rect = pygame.Rect(x + 10, y, width - 20, desc_height)
        pygame.draw.rect(self.screen, (60, 40, 25), desc_rect, border_radius=5)
        
        # 分行显示描述文字
        words = portrait.description.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + " " + word if current_line else word
            test_surface = self.small_font.render(test_line, True, Config.COLORS['WHITE'])
            
            if test_surface.get_width() > width - 40:
                if current_line:
                    lines.append(current_line)
                current_line = word
            else:
                current_line = test_line
        
        if current_line:
            lines.append(current_line)
        
        # 绘制描述文字
        for i, line in enumerate(lines[:3]):
            line_text = self.small_font.render(line, True, Config.COLORS['LIGHT_GRAY'])
            self.screen.blit(line_text, (x + 15, y + 8 + i * 18))
    
    def _render_navigation_buttons(self, panel_x, panel_y, panel_width, panel_height):
        """渲染导航按钮"""
        button_size = 30
        button_y = panel_y + panel_height // 2 - button_size // 2
        
        # 左按钮
        left_button_rect = pygame.Rect(panel_x + 10, button_y, button_size, button_size)
        pygame.draw.rect(self.screen, (101, 67, 33), left_button_rect, border_radius=5)
        pygame.draw.polygon(self.screen, Config.COLORS['WHITE'], [
            (panel_x + 25, button_y + 10),
            (panel_x + 25, button_y + 20),
            (panel_x + 15, button_y + 15)
        ])
        
        # 右按钮
        right_button_rect = pygame.Rect(panel_x + panel_width - 40, button_y, button_size, button_size)
        pygame.draw.rect(self.screen, (101, 67, 33), right_button_rect, border_radius=5)
        pygame.draw.polygon(self.screen, Config.COLORS['WHITE'], [
            (panel_x + panel_width - 25, button_y + 10),
            (panel_x + panel_width - 25, button_y + 20),
            (panel_x + panel_width - 15, button_y + 15)
        ])
    
    def _render_pause_menu_panel(self):
        """渲染暂停菜单面板"""
        # 面板尺寸和位置
        panel_width = 350
        panel_height = 400
        panel_x = Config.SCREEN_WIDTH - panel_width - 50
        panel_y = (Config.SCREEN_HEIGHT - panel_height) // 2
        
        # 绘制面板背景
        panel_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        pygame.draw.rect(self.screen, (139, 69, 19), panel_rect, border_radius=15)
        pygame.draw.rect(self.screen, (101, 67, 33), panel_rect, 4, border_radius=15)
        
        # 标题
        title = self.title_font.render("PAUSED", True, Config.COLORS['GOLD'])
        title_rect = title.get_rect(centerx=panel_x + panel_width // 2, top=panel_y + 30)
        self.screen.blit(title, title_rect)
        
        # 菜单选项
        menu_items = [
            ("Press ESC", "Resume Game"),
            ("Press F5 / F9", "Quick Save / Load"),
            ("Press I", "Open Inventory"),
            ("Press TAB", "View Stats"),
            ("Press Q/E", "Switch Portrait"),
            ("Press +/-", "Zoom Portrait"),
            ("Press P", "Toggle Info")
        ]
        
        for i, (key, action) in enumerate(menu_items):
            # 按键
            key_text = self.large_font.render(key, True, Config.COLORS['CYAN'])
            key_rect = key_text.get_rect(left=panel_x + 30, top=panel_y + 100 + i * 45)
            self.screen.blit(key_text, key_rect)
            
            # 动作描述
            action_text = self.font.render(action, True, Config.COLORS['WHITE'])
            action_rect = action_text.get_rect(left=panel_x + 30, top=panel_y + 125 + i * 45)
            self.screen.blit(action_text, action_rect)
    
    def handle_portrait_click(self, pos):
        """处理立绘区域的点击事件"""
        # 检查是否点击了左按钮
        panel_width = 320
        panel_x = 50
        button_size = 30
        
        left_button_rect = pygame.Rect(panel_x + 10, 
                                       (Config.SCREEN_HEIGHT - 500) // 2 + 235,
                                       button_size, button_size)
        if left_button_rect.collidepoint(pos):
            self.portrait_manager.prev_portrait()
            return True
        
        # 检查是否点击了右按钮
        right_button_rect = pygame.Rect(panel_x + panel_width - 40,
                                        (Config.SCREEN_HEIGHT - 500) // 2 + 235,
                                        button_size, button_size)
        if right_button_rect.collidepoint(pos):
            self.portrait_manager.next_portrait()
            return True
        
        return False
    
    def switch_portrait_prev(self):
        """切换到上一个立绘"""
        self.portrait_manager.prev_portrait()
    
    def switch_portrait_next(self):
        """切换到下一个立绘"""
        self.portrait_manager.next_portrait()
    
    def toggle_portrait_info(self):
        """切换立绘信息显示"""
        self.show_portrait_info = not self.show_portrait_info
    
    def render_inventory(self, inventory):
        """渲染背包界面 - 支持物品选择和使用"""
        overlay = pygame.Surface((Config.SCREEN_WIDTH, Config.SCREEN_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(128)
        self.screen.blit(overlay, (0, 0))
        
        inventory_width, inventory_height = 500, 450
        inventory_x = (Config.SCREEN_WIDTH - inventory_width) // 2
        inventory_y = (Config.SCREEN_HEIGHT - inventory_height) // 2
        
        # 绘制面板背景
        panel_rect = pygame.Rect(inventory_x, inventory_y, inventory_width, inventory_height)
        pygame.draw.rect(self.screen, (139, 69, 19), panel_rect, border_radius=15)
        pygame.draw.rect(self.screen, (101, 67, 33), panel_rect, 4, border_radius=15)
        
        # 标题
        title = self.large_font.render("INVENTORY", True, Config.COLORS['GOLD'])
        title_rect = title.get_rect(center=(Config.SCREEN_WIDTH // 2, inventory_y + 30))
        self.screen.blit(title, title_rect)
        
        # 物品列表
        if not inventory:
            empty_text = self.font.render("No items", True, Config.COLORS['LIGHT_GRAY'])
            empty_rect = empty_text.get_rect(center=(Config.SCREEN_WIDTH // 2, inventory_y + 200))
            self.screen.blit(empty_text, empty_rect)
        else:
            for i, item in enumerate(inventory):
                item_y = inventory_y + 70 + i * 40
                
                # 物品背景
                item_bg_rect = pygame.Rect(inventory_x + 15, item_y - 5, inventory_width - 30, 35)
                
                # 高亮选中物品
                if i == self.selected_item_index:
                    pygame.draw.rect(self.screen, (101, 67, 33), item_bg_rect, border_radius=5)
                else:
                    pygame.draw.rect(self.screen, (80, 50, 30), item_bg_rect, border_radius=5)
                
                # 稀有度颜色边框
                rarity_color = ItemGenerator.get_rarity_color(item.rarity)
                pygame.draw.rect(self.screen, rarity_color, item_bg_rect, 2, border_radius=5)
                
                # 物品图标（与 Item 数据一致，无独立 icon 字段时用 color）
                icon_rect = pygame.Rect(inventory_x + 25, item_y, 24, 24)
                icon_c = getattr(item, "icon_color", None) or item.color
                pygame.draw.rect(self.screen, icon_c, icon_rect, border_radius=3)
                
                # 物品名称
                name_text = self.font.render(f"{i + 1}. {item.name}", True, Config.COLORS['WHITE'])
                self.screen.blit(name_text, (inventory_x + 60, item_y + 3))
                
                # 稀有度标签
                rarity_text = self.small_font.render(item.rarity.upper(), True, rarity_color)
                self.screen.blit(rarity_text, (inventory_x + inventory_width - 100, item_y + 6))
        
        # 容量和操作提示
        capacity_text = self.font.render(f"Capacity: {len(inventory)}/{Config.INVENTORY_SIZE}", True, Config.COLORS['WHITE'])
        self.screen.blit(capacity_text, (inventory_x + 20, inventory_y + inventory_height - 70))
        
        hint_text = self.small_font.render("Press 1-9 to select, ENTER to use, DEL to drop", True, Config.COLORS['LIGHT_GRAY'])
        hint_rect = hint_text.get_rect(center=(Config.SCREEN_WIDTH // 2, inventory_y + inventory_height - 30))
        self.screen.blit(hint_text, hint_rect)
        
        # 显示选中物品的详情
        if self.selected_item_index >= 0 and self.selected_item_index < len(inventory):
            self._render_item_details(inventory[self.selected_item_index], inventory_x, inventory_y)
    
    def _render_item_details(self, item, panel_x, panel_y):
        """渲染物品详情（置于背包面板内右侧，避免画出屏幕）"""
        detail_width = 200
        detail_height = 100
        inventory_width = 500
        detail_x = panel_x + inventory_width - detail_width - 20
        detail_y = panel_y + 70
        
        detail_rect = pygame.Rect(detail_x, detail_y, detail_width, detail_height)
        pygame.draw.rect(self.screen, (60, 40, 25), detail_rect, border_radius=8)
        pygame.draw.rect(self.screen, ItemGenerator.get_rarity_color(item.rarity), detail_rect, 2, border_radius=8)
        
        # 物品名称
        name_text = self.font.render(item.name, True, ItemGenerator.get_rarity_color(item.rarity))
        self.screen.blit(name_text, (detail_x + 10, detail_y + 10))
        
        # 物品描述（分行显示）
        words = item.description_text().split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + " " + word if current_line else word
            test_surface = self.small_font.render(test_line, True, Config.COLORS['WHITE'])
            
            if test_surface.get_width() > detail_width - 20:
                if current_line:
                    lines.append(current_line)
                current_line = word
            else:
                current_line = test_line
        
        if current_line:
            lines.append(current_line)
        
        for i, line in enumerate(lines[:3]):
            line_text = self.small_font.render(line, True, Config.COLORS['LIGHT_GRAY'])
            self.screen.blit(line_text, (detail_x + 10, detail_y + 35 + i * 18))
    
    def select_inventory_item(self, index, inventory):
        """选择物品栏中的物品"""
        if 0 <= index < len(inventory):
            self.selected_item_index = index
            self.sound_manager.play_button_sound()
    
    def use_selected_item(self, inventory, player):
        """使用选中的物品"""
        if self.selected_item_index >= 0 and self.selected_item_index < len(inventory):
            item = inventory[self.selected_item_index]
            
            # 应用物品效果
            self._apply_item_effect(item, player)
            
            # 播放音效
            self.sound_manager.play_button_sound()
            
            # 移除物品
            inventory.pop(self.selected_item_index)
            
            # 调整选中索引
            if self.selected_item_index >= len(inventory):
                self.selected_item_index = len(inventory) - 1
            
            return True
        
        return False
    
    def _apply_item_effect(self, item, player):
        """应用物品效果"""
        effect = item.effect
        
        if 'health' in effect:
            player.health = min(player.health + effect['health'], player.max_health)
        
        if 'max_health' in effect:
            player.max_health += effect['max_health']
            player.health += effect['max_health']
        
        if 'damage' in effect:
            if 'duration' in effect:
                # 临时增益
                player._apply_buff({'damage': effect['damage'], 'duration': effect['duration']})
            else:
                # 永久增益
                player.damage += effect['damage']
        
        if 'speed' in effect:
            if 'duration' in effect:
                player._apply_buff({'speed': effect['speed'], 'duration': effect['duration']})
            else:
                player.speed *= effect['speed']
        
        if 'fire_rate' in effect:
            if 'duration' not in effect:
                player.fire_rate = int(player.fire_rate * effect['fire_rate'])
        
        if 'luck' in effect:
            if 'duration' not in effect:
                player.luck *= effect['luck']
        
        if 'all_stats' in effect:
            multiplier = effect['all_stats']
            player.max_health = int(player.max_health * multiplier)
            player.health = int(player.health * multiplier)
            player.damage = int(player.damage * multiplier)
            player.speed *= multiplier
            player.luck *= multiplier
    
    def render_pickup_prompt(self, item, player_pos):
        """渲染拾取提示"""
        # 提示框位置（在物品上方）
        prompt_x = item.x - 30
        prompt_y = item.y - 40
        
        # 确保提示框在屏幕内
        prompt_x = max(10, min(Config.SCREEN_WIDTH - 100, prompt_x))
        prompt_y = max(10, min(Config.SCREEN_HEIGHT - 50, prompt_y))
        
        # 半透明背景（需独立 Surface，主 surface 不支持带 alpha 的 draw.rect 填充）
        box_w, box_h = 120, 44
        prompt_rect = pygame.Rect(prompt_x, prompt_y, box_w, box_h)
        bg = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        bg.fill((28, 32, 40, 220))
        self.screen.blit(bg, prompt_rect.topleft)
        pygame.draw.rect(self.screen, ItemGenerator.get_rarity_color(item.rarity), prompt_rect, 2, border_radius=5)
        
        key_text = self.font.render("[E] 拾取", True, Config.COLORS['WHITE'])
        key_rect = key_text.get_rect(center=(prompt_x + box_w // 2, prompt_y + 14))
        self.screen.blit(key_text, key_rect)
        
        name_text = self.small_font.render(item.name, True, ItemGenerator.get_rarity_color(item.rarity))
        name_rect = name_text.get_rect(center=(prompt_x + box_w // 2, prompt_y + 32))
        self.screen.blit(name_text, name_rect)
    
    def render_stats(self, player):
        """渲染属性界面 - 参考主流肉鸽游戏设计，支持属性点分配"""
        overlay = pygame.Surface((Config.SCREEN_WIDTH, Config.SCREEN_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(180)
        self.screen.blit(overlay, (0, 0))
        
        # 面板尺寸和位置
        panel_width = 500
        panel_height = 550
        panel_x = (Config.SCREEN_WIDTH - panel_width) // 2
        panel_y = (Config.SCREEN_HEIGHT - panel_height) // 2
        
        # 绘制面板背景
        panel_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        pygame.draw.rect(self.screen, (40, 40, 50), panel_rect, border_radius=15)
        pygame.draw.rect(self.screen, (100, 100, 120), panel_rect, 3, border_radius=15)
        
        # 标题
        title = self.title_font.render("CHARACTER STATS", True, Config.COLORS['GOLD'])
        title_rect = title.get_rect(centerx=Config.SCREEN_WIDTH // 2, top=panel_y + 15)
        self.screen.blit(title, title_rect)
        
        # 角色名称和等级
        name_text = self.large_font.render(f"Koishi Komeiji - Lv.{player.level}", True, Config.COLORS['CYAN'])
        name_rect = name_text.get_rect(centerx=Config.SCREEN_WIDTH // 2, top=panel_y + 60)
        self.screen.blit(name_text, name_rect)
        
        # 经验条
        exp_bar_width = panel_width - 60
        exp_bar_height = 20
        exp_bar_x = panel_x + 30
        exp_bar_y = panel_y + 95
        exp_ratio = player.exp / max(1, player.exp_to_next_level)
        
        pygame.draw.rect(self.screen, (60, 60, 70), 
                        (exp_bar_x, exp_bar_y, exp_bar_width, exp_bar_height), border_radius=5)
        pygame.draw.rect(self.screen, (100, 200, 100), 
                        (exp_bar_x, exp_bar_y, int(exp_bar_width * exp_ratio), exp_bar_height), border_radius=5)
        exp_text = self.small_font.render(f"EXP: {player.exp}/{player.exp_to_next_level}", True, Config.COLORS['WHITE'])
        exp_text_rect = exp_text.get_rect(center=(exp_bar_x + exp_bar_width // 2, exp_bar_y + exp_bar_height // 2))
        self.screen.blit(exp_text, exp_text_rect)
        
        # 分隔线
        pygame.draw.line(self.screen, (100, 100, 120), 
                        (panel_x + 30, panel_y + 130), (panel_x + panel_width - 30, panel_y + 130), 2)
        
        # 能力点显示与预分配数（预分配总额不可超过未使用的技能点）
        total_pending = sum(self.pending_stat_changes.values())
        sp_text = self.large_font.render(f"Skill Points: {player.skill_points}", True, 
                                        Config.COLORS['GOLD'] if player.skill_points > 0 else Config.COLORS['GRAY'])
        sp_rect = sp_text.get_rect(centerx=Config.SCREEN_WIDTH // 2, top=panel_y + 140)
        self.screen.blit(sp_text, sp_rect)
        pend_text = self.small_font.render(
            f"待分配: {total_pending} / 本次可用 {int(player.skill_points)}",
            True,
            Config.COLORS['LIGHT_GRAY'],
        )
        pend_rect = pend_text.get_rect(centerx=Config.SCREEN_WIDTH // 2, top=panel_y + 168)
        self.screen.blit(pend_text, pend_rect)
        
        # 核心属性区域（带+/-按钮）
        stats_y = panel_y + 200
        self.stat_buttons = []
        
        # 定义可分配属性
        stats_config = [
            ('max_health', 'MAX HP', player.max_health, (220, 60, 60)),
            ('damage', 'ATK', player.damage, (255, 100, 100)),
            ('speed', 'SPD', f"{player.speed:.1f}", (100, 200, 255)),
            ('fire_rate', 'FIRE RATE', f"{1000 / player.fire_rate:.1f}/s", (255, 200, 100)),
            ('luck', 'LUCK', f"{player.luck:.1f}", (255, 215, 0)),
        ]
        
        for i, (stat_key, stat_name, stat_value, stat_color) in enumerate(stats_config):
            stat_y = stats_y + i * 45
            self._render_stat_with_buttons(panel_x, stat_y, panel_width, 
                                          stat_key, stat_name, stat_value, stat_color, player)
        
        # 分隔线
        pygame.draw.line(self.screen, (100, 100, 120), 
                        (panel_x + 30, stats_y + 250), (panel_x + panel_width - 30, stats_y + 250), 2)
        
        # 战斗统计
        combat_y = stats_y + 265
        combat_title = self.font.render("COMBAT STATS", True, Config.COLORS['LIGHT_GRAY'])
        self.screen.blit(combat_title, (panel_x + 30, combat_y))
        
        kills_text = self.small_font.render(f"Enemies Defeated: {player.kills if hasattr(player, 'kills') else 0}", 
                                           True, Config.COLORS['WHITE'])
        self.screen.blit(kills_text, (panel_x + 30, combat_y + 25))
        
        # 提示
        hints = ["Press TAB to close", "Click +/- to plan; ENTER to apply", "预分配不可超过当前技能点"]
        for i, hint in enumerate(hints):
            hint_text = self.small_font.render(hint, True, Config.COLORS['LIGHT_GRAY'])
            hint_rect = hint_text.get_rect(centerx=Config.SCREEN_WIDTH // 2, bottom=panel_y + panel_height - 15 - i * 18)
            self.screen.blit(hint_text, hint_rect)
    
    def _render_stat_with_buttons(self, panel_x, y, panel_width, stat_key, stat_name, stat_value, stat_color, player):
        """渲染带+/-按钮的属性项"""
        # 属性名称
        label_text = self.font.render(stat_name, True, Config.COLORS['LIGHT_GRAY'])
        self.screen.blit(label_text, (panel_x + 30, y))
        
        # 属性值
        value_text = self.large_font.render(str(stat_value), True, stat_color)
        self.screen.blit(value_text, (panel_x + 180, y - 3))
        
        # 待分配的变化值
        pending = self.pending_stat_changes.get(stat_key, 0)
        if pending != 0:
            change_text = self.font.render(f"({'+' if pending > 0 else ''}{pending})", True, Config.COLORS['GREEN'] if pending > 0 else Config.COLORS['RED'])
            self.screen.blit(change_text, (panel_x + 280, y))
        
        # + 按钮（全界面预分配总数须严格小于当前 skill_points，点一次占 1 点预算）
        plus_btn_x = panel_x + panel_width - 80
        plus_btn_rect = pygame.Rect(plus_btn_x, y - 5, 30, 30)
        total_pending = sum(self.pending_stat_changes.values())
        can_add = total_pending < int(player.skill_points)
        btn_color = (80, 150, 80) if can_add else (60, 60, 60)
        pygame.draw.rect(self.screen, btn_color, plus_btn_rect, border_radius=5)
        plus_text = self.large_font.render("+", True, Config.COLORS['WHITE'])
        plus_text_rect = plus_text.get_rect(center=plus_btn_rect.center)
        self.screen.blit(plus_text, plus_text_rect)
        
        # - 按钮
        minus_btn_x = panel_x + panel_width - 45
        minus_btn_rect = pygame.Rect(minus_btn_x, y - 5, 30, 30)
        can_decrease = self.pending_stat_changes.get(stat_key, 0) > 0
        btn_color = (150, 80, 80) if can_decrease else (60, 60, 60)
        pygame.draw.rect(self.screen, btn_color, minus_btn_rect, border_radius=5)
        minus_text = self.large_font.render("-", True, Config.COLORS['WHITE'])
        minus_text_rect = minus_text.get_rect(center=minus_btn_rect.center)
        self.screen.blit(minus_text, minus_text_rect)
        
        # 保存按钮位置
        self.stat_buttons.append({
            'stat_key': stat_key,
            'plus_rect': plus_btn_rect,
            'minus_rect': minus_btn_rect
        })
    
    def handle_stat_click(self, pos, player):
        """处理属性界面点击事件
        
        Args:
            pos: 鼠标位置
            player: 玩家对象
        
        Returns:
            bool: 是否处理了点击
        """
        for btn in self.stat_buttons:
            stat_key = btn['stat_key']
            
            # 检查+按钮：已规划点数之和必须小于当前技能点，否则不能继续加
            if btn['plus_rect'].collidepoint(pos):
                total = sum(self.pending_stat_changes.values())
                if total < int(player.skill_points):
                    self.pending_stat_changes[stat_key] = self.pending_stat_changes.get(stat_key, 0) + 1
                    self.sound_manager.play_button_sound()
                return True
            
            # 检查-按钮
            if btn['minus_rect'].collidepoint(pos):
                if self.pending_stat_changes.get(stat_key, 0) > 0:
                    self.pending_stat_changes[stat_key] -= 1
                    self.sound_manager.play_button_sound()
                return True
        
        return False
    
    def apply_pending_stats(self, player):
        """应用待分配的属性点（按项依次扣点；与预分配数量一致，通常应一次成功）。"""
        for stat_key, change in self.pending_stat_changes.items():
            for _ in range(int(change or 0)):
                if not player.allocate_stat_point(stat_key):
                    break
        for k in self.pending_stat_changes:
            self.pending_stat_changes[k] = 0
        self.sound_manager.play_button_sound()
    
    def has_pending_stats(self):
        """检查是否有待分配的属性点
        
        Returns:
            bool: 是否有待分配的属性点
        """
        return any(v > 0 for v in self.pending_stat_changes.values())
    
    def reset_pending_stats(self):
        """重置待分配的属性点"""
        self.pending_stat_changes = {key: 0 for key in self.pending_stat_changes}
    
    def render_game_over(self, score, narrative=None):
        """渲染游戏结束界面（可显示叙事/结局倾向提示）。"""
        self.screen.fill(Config.COLORS['DARK_GRAY'])
        
        game_over_text = self.title_font.render("GAME OVER", True, Config.COLORS['RED'])
        game_over_rect = game_over_text.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 3))
        self.screen.blit(game_over_text, game_over_rect)
        
        score_text = self.large_font.render(f"Final Score: {score}", True, Config.COLORS['WHITE'])
        score_rect = score_text.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2))
        self.screen.blit(score_text, score_rect)
        
        restart_text = self.font.render("按空格返回标题 / 再来一局", True, Config.COLORS['WHITE'])
        restart_rect = restart_text.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2 + 100))
        self.screen.blit(restart_text, restart_rect)
        if narrative is not None and getattr(narrative, "deaths", 0):
            d = int(getattr(narrative, "deaths", 0) or 0)
            st = self.small_font.render(
                f"本局第 {d} 次梦碎 · 多结局与 flags 会写入存档", True, Config.COLORS["LIGHT_GRAY"]
            )
            self.screen.blit(st, st.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2 + 130)))
    
    def render_ending(self, ending_id: str, narrative, score: int) -> None:
        """三结局展示：id 为 true / bad / neutral（与 world_state.resolve_ending_id 对齐）。"""
        self.screen.fill((18, 20, 32))
        title_map = {
            "true": ("理式归还", "你携带分支与见证，在迷宫尽头保留了可读性。"),
            "bad": ("噩梦侵蚀", "过多代价与梦碎，意识边界变得浑浊。"),
            "neutral": ("梦醒无痕", "你离开了深层梦境，但未必带走全部记忆。"),
        }
        t, sub = title_map.get(str(ending_id) or "neutral", title_map["neutral"])
        t1 = self.title_font.render(t, True, Config.COLORS["GOLD"])
        self.screen.blit(t1, t1.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2 - 60)))
        t2 = self.font.render(sub, True, Config.COLORS["LIGHT_GRAY"])
        self.screen.blit(t2, t2.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2 - 5)))
        sc = self.font.render(f"分数 {int(score)} · Boss 胜场 {int(getattr(narrative, 'boss_defeats', 0) or 0)}", True, Config.COLORS["WHITE"])
        self.screen.blit(sc, sc.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2 + 32)))
        hint = self.small_font.render("空格 / Esc 回到标题  ·  剧情选项可写入 set_flags 与全存档", True, Config.COLORS["CYAN"])
        self.screen.blit(hint, hint.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT - 20)))
    
    def update_story_text(self, delta_time):
        """更新剧情文本显示（delta 已乘倍速 story_read_speed_mult）。"""
        if not self.text_display_complete:
            self.text_display_timer += delta_time * max(0.25, self.story_read_speed_mult)
            display_length = int(self.text_display_timer / max(1e-6, self.text_display_speed))
            if display_length < len(self.full_text):
                self.current_display_text = self.full_text[:display_length]
            else:
                self.current_display_text = self.full_text
                self.text_display_complete = True
                self.auto_play_timer = 0
        else:
            if self.auto_play:
                self.auto_play_timer += delta_time
                if self.auto_play_timer >= self.auto_play_delay:
                    self.auto_play_timer = 0.0
                    return True
        return False
    
    def update_story_crossfade(self, delta_time):
        """块切换时的淡入淡出，使分镜过渡平滑。"""
        if self.story_crossfade > 0:
            self.story_crossfade = max(0.0, self.story_crossfade - delta_time / self.STORY_CROSSFADE_DURATION)
    
    def set_story_read_speed_mult(self, mult: float) -> None:
        """倍速：1=正常，2/4 常用；内部限制范围。"""
        self.story_read_speed_mult = max(1.0, min(8.0, float(mult)))
        self._reapply_story_text_speed()
    
    def bump_story_read_speed(self, delta_steps: int) -> None:
        """按键调节倍速：delta_steps=+1 升档，-1 降档。"""
        order = (1.0, 2.0, 4.0, 8.0)
        try:
            i = order.index(self.story_read_speed_mult)
        except ValueError:
            i = 0
        i = max(0, min(len(order) - 1, i + delta_steps))
        self.set_story_read_speed_mult(order[i])
    
    def _reapply_story_text_speed(self):
        cps = max(8.0, min(120.0, self._story_base_cps * self.story_read_speed_mult))
        self.text_display_speed = 1.0 / cps
    
    def on_story_skipped_to_end(self):
        """整段跳过后重置逐字状态，避免 auto 误触发。"""
        self.text_display_complete = True
        self.auto_play = False
        self.auto_play_timer = 0.0
        self.full_text = ""
        self.current_display_text = ""
    
    def reset_story_gal_state(self):
        """新一次剧情加载时调用，避免沿用上次的块 id 与倍速。"""
        self._last_story_block_id = None
        self.story_crossfade = 0.0
        self.story_read_speed_mult = 1.0
        self.text_display_complete = True
        self.auto_play = False
        self.auto_play_timer = 0.0
        self.full_text = ""
        self.current_display_text = ""
    
    def reset_text_display(self, text, chars_per_second=None):
        """重置文本显示状态
        
        Args:
            text: 要显示的完整文本
            chars_per_second: 可选，覆盖基础字/秒（再乘 story_read_speed_mult）
        """
        self.full_text = text or ""
        self.current_display_text = ""
        self.text_display_timer = 0
        self.text_display_complete = False
        if chars_per_second is not None:
            self._story_base_cps = max(8.0, min(120.0, float(chars_per_second)))
        self._reapply_story_text_speed()

    def apply_story_block_profile(self, block):
        """根据剧情块设置逐字速度、自动推进与主题色。"""
        if not block:
            return
        disp = block.get("display") or {}
        cps = disp.get("chars_per_second")
        if cps is not None:
            self._story_base_cps = max(8.0, min(120.0, float(cps)))
        else:
            self._story_base_cps = 38.0
        self._reapply_story_text_speed()
        aa = disp.get("auto_advance_sec")
        if aa is not None and float(aa) > 0:
            self.auto_play = True
            self.auto_play_delay = float(aa)
        else:
            self.auto_play = False
        st = block.get("style") or {}
        rgb = st.get("color")
        if isinstance(rgb, tuple) and len(rgb) >= 3:
            self._story_body_color = rgb
        else:
            self._story_body_color = Config.COLORS["WHITE"]
    
    def skip_text_display(self):
        """跳过文本显示，直接显示完整文本"""
        self.current_display_text = self.full_text
        self.text_display_complete = True
    
    def update_background_fade(self, delta_time):
        """更新背景淡入淡出效果
        
        Args:
            delta_time: 时间增量
        """
        if self.fade_direction != 0:
            self.fade_timer += delta_time
            progress = min(self.fade_timer / self.fade_duration, 1.0)
            
            if self.fade_direction == 1:  # 淡入
                self.fade_alpha = int(255 * progress)
            else:  # 淡出
                self.fade_alpha = int(255 * (1 - progress))
            
            if progress >= 1.0:
                # 淡入淡出完成
                if self.fade_direction == 1:
                    # 淡入完成，切换背景
                    self.current_background = self.target_background
                self.fade_direction = 0
                self.fade_timer = 0
    
    def start_background_fade(self, target_background, fade_in=True):
        """开始背景淡入淡出
        
        Args:
            target_background: 目标背景
            fade_in: 是否淡入
        """
        self.target_background = target_background
        self.fade_direction = 1 if fade_in else -1
        self.fade_timer = 0
        if fade_in:
            self.fade_alpha = 0
        else:
            self.fade_alpha = 255
    
    def set_background(self, background):
        """设置背景
        
        Args:
            background: 背景图片或颜色
        """
        self.current_background = background
    
    def _story_gal_active_slot(self, block):
        """对话块高亮左/右立绘位；可在 JSON meta.gal.speaker_side 指定 left/right。"""
        if not block or block.get("type") != "dialogue":
            return None
        meta = block.get("meta") or {}
        gal = meta.get("gal") or {}
        side = gal.get("speaker_side")
        if side in ("left", "right"):
            return side
        sp = str(block.get("speaker") or "")
        if "古明地恋" in sp or "恋恋" in sp:
            return "right"
        if "觉" in sp or "燐" in sp or "瞳" in sp or "空" in sp:
            return "left"
        if "紫" in sp:
            return "right"
        return "right"
    
    def _render_gal_sprite_placeholders(self, current_content):
        """双立绘位：暂无图片时用半透明框代替，高亮当前说话侧。"""
        sw, sh = Config.SCREEN_WIDTH, Config.SCREEN_HEIGHT
        w, h = 260, 360
        top = sh - h - 175
        left_rect = pygame.Rect(36, top, w, h)
        right_rect = pygame.Rect(sw - w - 36, top, w, h)
        active = self._story_gal_active_slot(current_content)
        ctype = current_content.get("type") if current_content else None
        
        for slot, rect, label_default in (
            ("left", left_rect, "左侧角色"),
            ("right", right_rect, "右侧角色"),
        ):
            dim = 70 if (ctype == "title") or (active is None) else (38 if active != slot else 0)
            surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            base = (42, 48, 68, 200 - dim)
            surf.fill(base)
            br = (200, 210, 240) if active == slot and ctype == "dialogue" else (90, 95, 120)
            pygame.draw.rect(surf, br, surf.get_rect(), 3, border_radius=14)
            self.screen.blit(surf, rect.topleft)
            if ctype == "dialogue" and active == slot:
                name = str(current_content.get("speaker") or label_default)
            elif ctype == "dialogue":
                name = label_default
            else:
                name = "立绘预留"
            hint = self.small_font.render(name, True, Config.COLORS["LIGHT_GRAY"])
            hr = hint.get_rect(centerx=rect.centerx, bottom=rect.bottom - 10)
            self.screen.blit(hint, hr)
        
        if self.story_use_image_portrait and current_content and ctype != "title":
            self._render_story_portrait_overlay(current_content, left_rect, right_rect, active)
    
    def _render_story_portrait_overlay(self, current_content, left_rect, right_rect, active):
        """若将来开启真实立绘，可叠在占位框上（当前默认关闭）。"""
        portrait_name = "Koishi Komeiji"
        portrait = self.portrait_manager.get_portrait(portrait_name)
        if not portrait:
            return
        target = right_rect if active != "left" else left_rect
        img = portrait.get_scaled_image(target.width - 16, target.height - 40)
        self.screen.blit(img, (target.x + 8, target.y + 12))
    
    def _render_gal_adv_textbox(
        self, nameplate, body_text, color, bottom_y, show_continue_marker
    ):
        """底部 ADV 文本框 + 姓名条。"""
        margin = 24
        bw = Config.SCREEN_WIDTH - margin * 2
        bh = 148
        bx = margin
        by = bottom_y - bh
        panel = pygame.Surface((bw, bh), pygame.SRCALPHA)
        panel.fill((12, 14, 22, 235))
        pygame.draw.rect(panel, (130, 150, 190), panel.get_rect(), 2, border_radius=14)
        self.screen.blit(panel, (bx, by))
        np_h = 30
        pygame.draw.rect(
            self.screen, (30, 36, 52), (bx + 12, by + 10, min(bw - 24, 280), np_h), border_radius=8
        )
        nm = self.font.render(nameplate, True, self._story_speaker_color)
        self.screen.blit(nm, (bx + 22, by + 14))
        inner_w = bw - 48
        lines = self._wrap_text_cjk(body_text or "", self.font, inner_w)
        ly = by + 10 + np_h + 8
        for i, ln in enumerate(lines[:5]):
            surf = self.font.render(ln, True, color)
            self.screen.blit(surf, (bx + 24, ly + i * 26))
        if show_continue_marker:
            tip = self.small_font.render("▼", True, Config.COLORS["CYAN"])
            self.screen.blit(tip, (bx + bw - 36, by + bh - 28))
    
    def render_story(self, story_manager):
        """Gal 式分镜：底栏 ADV、双占位立绘、块间淡入淡出、顶栏信息与进度。"""
        self._render_story_background()
        
        if self.fade_direction != 0:
            fade_surface = pygame.Surface((Config.SCREEN_WIDTH, Config.SCREEN_HEIGHT))
            if self.fade_direction == 1:
                fade_surface.fill(Config.COLORS["BLACK"])
                fade_surface.set_alpha(255 - self.fade_alpha)
            else:
                fade_surface.fill(Config.COLORS["BLACK"])
                fade_surface.set_alpha(self.fade_alpha)
            self.screen.blit(fade_surface, (0, 0))
        
        current_content = story_manager.get_current_content()
        current_chapter = story_manager.get_current_chapter()
        current_scene = story_manager.get_current_scene()
        
        if current_content:
            bid = current_content.get("id")
            if bid != self._last_story_block_id:
                if self._last_story_block_id is not None:
                    self.story_crossfade = 1.0
                self._last_story_block_id = bid
                self.apply_story_block_profile(current_content)
        
        if not current_content:
            end_text = self.title_font.render("剧情结束", True, Config.COLORS["GOLD"])
            self.screen.blit(end_text, end_text.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2)))
            rt = self.font.render("按空格返回游戏", True, Config.COLORS["WHITE"])
            self.screen.blit(rt, rt.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2 + 56)))
            return
        
        if current_chapter:
            ct = self.font.render(current_chapter["title"], True, Config.COLORS["GOLD"])
            self.screen.blit(ct, ct.get_rect(center=(Config.SCREEN_WIDTH // 2, 28)))
        if current_scene and current_scene.get("description"):
            sd = self.small_font.render(current_scene["description"], True, Config.COLORS["LIGHT_GRAY"])
            self.screen.blit(sd, sd.get_rect(center=(Config.SCREEN_WIDTH // 2, 52)))
        
        if current_content.get("type") != "title":
            self._render_gal_sprite_placeholders(current_content)
        
        ctype = current_content.get("type")
        text_body = current_content.get("text") or ""
        bottom_anchor = Config.SCREEN_HEIGHT - 18
        
        if ctype == "title":
            if self.full_text != text_body:
                self.sound_manager.trigger_story_event("event")
                self.full_text = text_body
                self.current_display_text = text_body
                self.text_display_complete = True
            title_font = self.title_font
            st = current_content.get("style") or {}
            if st.get("font_role") == "body":
                title_font = self.large_font
            tc = st.get("color") or Config.COLORS["GOLD"]
            raw_t = (self.current_display_text or text_body).lstrip("#").strip()
            title_surf = title_font.render(raw_t, True, tc)
            self.screen.blit(title_surf, title_surf.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT // 2 - 30)))
        elif ctype == "dialogue":
            if self.full_text != text_body:
                self.sound_manager.trigger_story_event("dialog")
                disp = current_content.get("display") or {}
                self.reset_text_display(text_body, disp.get("chars_per_second"))
            sp = str(current_content.get("speaker") or "")
            self._render_gal_adv_textbox(
                sp,
                self.current_display_text,
                self._story_body_color,
                bottom_anchor,
                bool(self.text_display_complete and self.current_display_text),
            )
        elif ctype == "narration":
            if self.full_text != text_body:
                self.sound_manager.trigger_story_event("ambient")
                disp = current_content.get("display") or {}
                self.reset_text_display(text_body, disp.get("chars_per_second"))
            self._render_gal_adv_textbox(
                "旁白",
                self.current_display_text,
                self._story_body_color,
                bottom_anchor,
                bool(self.text_display_complete and self.current_display_text),
            )
        elif ctype == "options":
            choice_labels = []
            for ch in current_content.get("choices") or []:
                if isinstance(ch, dict):
                    choice_labels.append(ch.get("label", ""))
                else:
                    choice_labels.append(str(ch))
            if not choice_labels:
                choice_labels = list(current_content.get("options") or [])
            if self.full_text != "\n".join(choice_labels):
                self.sound_manager.trigger_story_event("event")
                self.full_text = "\n".join(choice_labels)
            opt_body = "请选择：\n" + "\n".join(f"{i+1}. {t}" for i, t in enumerate(choice_labels))
            self._render_gal_adv_textbox("分支", opt_body, Config.COLORS["WHITE"], bottom_anchor, True)
            self.text_display_complete = True
        else:
            if self.full_text != text_body:
                self.sound_manager.trigger_story_event("ambient")
                disp = current_content.get("display") or {}
                self.reset_text_display(text_body, disp.get("chars_per_second"))
            self._render_gal_adv_textbox(
                "剧情",
                self.current_display_text,
                self._story_body_color,
                bottom_anchor,
                bool(self.text_display_complete and self.current_display_text),
            )
        
        if ctype not in ("options", "title"):
            if not self.text_display_complete:
                hint = self.small_font.render(
                    "空格/回车/左键 刷满　] 加速　[ 减速　End 跳过全段　Ctrl 同空格　ESC 退出",
                    True,
                    Config.COLORS["LIGHT_GRAY"],
                )
            else:
                hint = self.small_font.render("空格/回车/左键 下一句", True, Config.COLORS["LIGHT_GRAY"])
            self.screen.blit(hint, hint.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT - 8)))
        elif ctype == "title":
            ht = self.small_font.render("空格/回车/左键 继续", True, Config.COLORS["LIGHT_GRAY"])
            self.screen.blit(ht, ht.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT - 8)))
        elif ctype == "options":
            oh = self.small_font.render(
                "数字键 1-9 选择　End 跳过全部　ESC 退出",
                True,
                Config.COLORS["LIGHT_GRAY"],
            )
            self.screen.blit(oh, oh.get_rect(center=(Config.SCREEN_WIDTH // 2, Config.SCREEN_HEIGHT - 8)))
        
        stitle = self.small_font.render(story_manager.get_story_title(), True, Config.COLORS["GOLD"])
        self.screen.blit(stitle, stitle.get_rect(right=Config.SCREEN_WIDTH - 16, top=8))
        spd = self.small_font.render(f"倍速 x{self.story_read_speed_mult:g}", True, Config.COLORS["CYAN"])
        self.screen.blit(spd, (16, 8))
        
        progress = story_manager.get_progress_percentage()
        pbar_w = Config.SCREEN_WIDTH - 48
        pbar_x = 24
        pbar_y = Config.SCREEN_HEIGHT - 164
        pygame.draw.rect(self.screen, (34, 38, 48), (pbar_x, pbar_y, pbar_w, 6), border_radius=3)
        pygame.draw.rect(
            self.screen,
            (80, 160, 120),
            (pbar_x, pbar_y, max(0, int(pbar_w * min(100.0, progress) / 100.0)), 6),
            border_radius=3,
        )
        pt = self.small_font.render(f"{progress:.0f}%", True, Config.COLORS["LIGHT_GRAY"])
        self.screen.blit(pt, (pbar_x + pbar_w + 8, pbar_y - 4))
        
        if self.story_crossfade > 0:
            ov = pygame.Surface((Config.SCREEN_WIDTH, Config.SCREEN_HEIGHT), pygame.SRCALPHA)
            a = int(min(200, self.story_crossfade * 220))
            ov.fill((0, 0, 0, a))
            self.screen.blit(ov, (0, 0))
    
    def _render_story_background(self):
        """渲染剧情背景"""
        if self.current_background:
            if isinstance(self.current_background, tuple):
                # 颜色背景
                self.screen.fill(self.current_background)
            else:
                # 图片背景
                self.screen.blit(self.current_background, (0, 0))
        else:
            # 默认黑色背景
            self.screen.fill(Config.COLORS['BLACK'])
    
    def _wrap_text_cjk(self, text, font, max_pixel_width):
        """中英文混排按宽度换行（中文不以空格分词）。"""
        if not text:
            return []
        lines = []
        line = ""
        for ch in text:
            trial = line + ch
            w = font.render(trial, True, (255, 255, 255)).get_width()
            if w <= max_pixel_width and ch != "\n":
                line = trial
                continue
            if ch == "\n":
                if line:
                    lines.append(line)
                line = ""
                continue
            if line:
                lines.append(line)
            line = ch
        if line:
            lines.append(line)
        return lines

    def _render_text_in_textbox(self, text, x, y, max_width, color=None):
        """在文本框内渲染文本，支持中日文自动换行。"""
        if color is None:
            color = Config.COLORS["WHITE"]
        textbox_height = 200
        textbox_surface = pygame.Surface((max_width, textbox_height), pygame.SRCALPHA)
        textbox_surface.fill((0, 0, 0, 150))
        pygame.draw.rect(
            textbox_surface,
            (100, 100, 100, 100),
            (0, 0, max_width, textbox_height),
            2,
            border_radius=10,
        )
        self.screen.blit(textbox_surface, (x, y))

        inner_w = max_width - 40
        lines = self._wrap_text_cjk(text or "", self.font, inner_w)
        line_height = 28
        max_lines = 6
        for i, ln in enumerate(lines[:max_lines]):
            line_text = self.font.render(ln, True, color)
            self.screen.blit(line_text, (x + 20, y + 18 + i * line_height))
    
    def _render_story_portrait(self, current_content):
        """渲染剧情中的角色立绘
        
        Args:
            current_content: 当前剧情内容
        """
        # 根据说话者选择立绘
        if current_content['type'] == 'dialogue':
            speaker = current_content['speaker']
            # 简单的立绘映射
            if '古明地恋' in speaker or '恋恋' in speaker:
                portrait_name = 'Koishi Komeiji'
            elif '八云紫' in speaker:
                portrait_name = 'Koishi Komeiji'  # 暂时使用同一张立绘
            else:
                portrait_name = 'Koishi Komeiji'
        else:
            # 叙述时默认显示主角立绘
            portrait_name = 'Koishi Komeiji'
        
        # 获取立绘
        portrait = self.portrait_manager.get_portrait(portrait_name)
        if portrait:
            # 立绘尺寸和位置
            portrait_width = 300
            portrait_height = 400
            portrait_x = Config.SCREEN_WIDTH - portrait_width - 50
            portrait_y = Config.SCREEN_HEIGHT - portrait_height - 50
            
            # 获取缩放后的立绘
            portrait_image = portrait.get_scaled_image(portrait_width, portrait_height)
            
            # 绘制立绘
            self.screen.blit(portrait_image, (portrait_x, portrait_y))
            
            # 绘制立绘名称
            name_text = self.font.render(portrait.name, True, Config.COLORS['GOLD'])
            name_rect = name_text.get_rect(centerx=portrait_x + portrait_width // 2, 
                                          top=portrait_y - 30)
            self.screen.blit(name_text, name_rect)
    
    def render_dialogue(self, text):
        """渲染NPC对话
        
        Args:
            text: 对话文本
        """
        # 对话框位置和尺寸
        dialog_width = Config.SCREEN_WIDTH - 100
        dialog_height = 120
        dialog_x = 50
        dialog_y = Config.SCREEN_HEIGHT - dialog_height - 50
        
        # 绘制半透明背景
        dialog_surface = pygame.Surface((dialog_width, dialog_height), pygame.SRCALPHA)
        dialog_surface.fill((0, 0, 0, 200))
        pygame.draw.rect(dialog_surface, (100, 100, 100, 150), 
                        (0, 0, dialog_width, dialog_height), 2, border_radius=10)
        self.screen.blit(dialog_surface, (dialog_x, dialog_y))
        
        # 绘制对话文本（分行显示）
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + " " + word if current_line else word
            test_surface = self.font.render(test_line, True, Config.COLORS['WHITE'])
            
            if test_surface.get_width() > dialog_width - 40:
                if current_line:
                    lines.append(current_line)
                current_line = word
            else:
                current_line = test_line
        
        if current_line:
            lines.append(current_line)
        
        # 绘制文本
        for i, line in enumerate(lines[:3]):
            line_text = self.font.render(line, True, Config.COLORS['WHITE'])
            self.screen.blit(line_text, (dialog_x + 20, dialog_y + 20 + i * 30))
        
        # 绘制操作提示（与 game：空格/Ctrl 一致）
        hint_text = self.small_font.render("空格 / Ctrl 继续", True, Config.COLORS['LIGHT_GRAY'])
        hint_rect = hint_text.get_rect(right=dialog_x + dialog_width - 20, 
                                      bottom=dialog_y + dialog_height - 20)
        self.screen.blit(hint_text, hint_rect)
    
    def render_exit_button(self, direction):
        """渲染通道交互按钮
        
        Args:
            direction: 方向 ('up', 'down', 'left', 'right')
        """
        # 按钮位置根据方向确定
        if direction == 'up':
            button_x = Config.SCREEN_WIDTH // 2 - 50
            button_y = 10
        elif direction == 'down':
            button_x = Config.SCREEN_WIDTH // 2 - 50
            button_y = Config.SCREEN_HEIGHT - 60
        elif direction == 'left':
            button_x = 10
            button_y = Config.SCREEN_HEIGHT // 2 - 25
        elif direction == 'right':
            button_x = Config.SCREEN_WIDTH - 110
            button_y = Config.SCREEN_HEIGHT // 2 - 25
        else:
            return
        
        # 按钮尺寸
        button_width = 100
        button_height = 50
        
        # 绘制按钮背景
        button_surface = pygame.Surface((button_width, button_height), pygame.SRCALPHA)
        button_surface.fill((0, 0, 0, 180))
        pygame.draw.rect(button_surface, (100, 100, 100, 150), 
                        (0, 0, button_width, button_height), 2, border_radius=5)
        self.screen.blit(button_surface, (button_x, button_y))
        
        # 绘制按钮文本
        button_text = self.font.render("按E键通过", True, Config.COLORS['WHITE'])
        text_rect = button_text.get_rect(center=(button_x + button_width // 2, button_y + button_height // 2))
        self.screen.blit(button_text, text_rect)
