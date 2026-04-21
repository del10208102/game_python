"""
房间类
管理房间的生成、连接和内容
"""

import random
import pygame
from src.config import Config
from src.enemy import Enemy

class Room:
    """房间类"""
    
    def __init__(self, x, y, room_type='normal'):
        """初始化房间
        
        Args:
            x: 房间在地图中的x坐标
            y: 房间在地图中的y坐标
            room_type: 房间类型
        """
        self.x = x
        self.y = y
        self.room_type = room_type
        
        # 房间连接
        self.connections = {
            'up': False,
            'down': False,
            'left': False,
            'right': False
        }
        
        # 房间状态
        self.explored = False
        self.cleared = False
        
        # 房间内容
        self.enemies = []
        self.items = []
        
        # NPC列表
        self.npcs = []
        
        # 层级转换入口（最终房间专用）
        self.level_portal_active = False
        self.level_portal_rect = None
    
    def generate_content(self, player):
        """生成房间内容
        
        Args:
            player: 玩家对象
        """
        # 起点和终点房间不生成敌人
        if self.room_type in [Config.ROOM_TYPES['START'], Config.ROOM_TYPES['END']]:
            return
        
        # 根据房间类型生成敌人
        if self.room_type == Config.ROOM_TYPES['BOSS']:
            self._generate_boss()
        else:
            self._generate_normal_enemies()
    
    def _generate_normal_enemies(self):
        """生成普通敌人"""
        enemy_count = random.randint(4, 9)
        
        for _ in range(enemy_count):
            enemy_type = random.choice(
                [
                    'tracker',
                    'shooter_single',
                    'shooter_laser',
                    'shooter_fan',
                    'elite_tracker',
                    'elite_shooter',
                    'rusher',
                ]
            )
            
            # 随机位置
            x = random.randint(100, Config.SCREEN_WIDTH - 100)
            y = random.randint(100, Config.SCREEN_HEIGHT - 100)
            
            # 创建敌人
            enemy = Enemy(x, y, enemy_type)
            self.enemies.append(enemy)
    
    def _generate_boss(self):
        """生成BOSS"""
        # BOSS在房间中央
        x = Config.SCREEN_WIDTH // 2
        y = Config.SCREEN_HEIGHT // 2
        
        boss = Enemy(x, y, 'boss')
        self.enemies.append(boss)
    
    def update(self, player):
        """更新房间内容
        
        Args:
            player: 玩家对象
        """
        # 更新敌人
        for enemy in self.enemies:
            enemy.update(player, 16)  # 假设16ms的帧时间
        
        # 更新NPC
        for npc in self.npcs:
            npc.update(player)
        
        # 检查房间是否清理（修复逻辑错误）
        if not self.cleared and len(self.enemies) == 0:
            self.cleared = True
    
    def render(self, screen):
        """渲染房间
        
        Args:
            screen: Pygame屏幕对象
        """
        # 绘制房间背景
        self._render_background(screen)
        
        # 绘制门
        self._render_doors(screen)
        
        # 绘制物品
        self._render_items(screen)
        
        # 绘制敌人
        self._render_enemies(screen)
        
        # 绘制NPC
        self._render_npcs(screen)
    
    def _render_background(self, screen):
        """渲染房间背景"""
        # 绘制渐变背景
        for y in range(Config.SCREEN_HEIGHT):
            ratio = y / Config.SCREEN_HEIGHT
            color = (
                int(26 + ratio * 18),
                int(37 + ratio * 17),
                int(47 + ratio * 32)
            )
            pygame.draw.line(screen, color, (0, y), (Config.SCREEN_WIDTH, y))
    
    def _render_doors(self, screen):
        """渲染门"""
        door_size = 80
        door_margin = 10
        
        # 检查是否可以离开房间
        can_leave = self.cleared or self.room_type == Config.ROOM_TYPES['START']
        
        if can_leave:
            door_color = (52, 152, 219, 128)
        else:
            door_color = (100, 100, 100, 128)
        
        # 上门
        if self.connections['up']:
            pygame.draw.rect(screen, door_color,
                           (Config.SCREEN_WIDTH // 2 - door_size // 2, 0,
                            door_size, door_margin))
        
        # 下门
        if self.connections['down']:
            pygame.draw.rect(screen, door_color,
                           (Config.SCREEN_WIDTH // 2 - door_size // 2,
                            Config.SCREEN_HEIGHT - door_margin,
                            door_size, door_margin))
        
        # 左门
        if self.connections['left']:
            pygame.draw.rect(screen, door_color,
                           (0, Config.SCREEN_HEIGHT // 2 - door_size // 2,
                            door_margin, door_size))
        
        # 右门
        if self.connections['right']:
            pygame.draw.rect(screen, door_color,
                           (Config.SCREEN_WIDTH - door_margin,
                            Config.SCREEN_HEIGHT // 2 - door_size // 2,
                            door_margin, door_size))
    
    def _render_items(self, screen):
        """渲染物品"""
        for item in self.items:
            # 绘制物品背景
            pygame.draw.circle(screen, (243, 156, 18, 128),
                             (int(item.x), int(item.y)), 15)
            
            # 绘制物品颜色
            pygame.draw.circle(screen, item.color,
                             (int(item.x), int(item.y)), 10)
    
    def _render_enemies(self, screen):
        """渲染敌人"""
        for enemy in self.enemies:
            enemy.render(screen)
    
    def _render_npcs(self, screen):
        """渲染NPC"""
        for npc in self.npcs:
            npc.render(screen)

class RoomManager:
    """房间管理器"""
    
    def __init__(self):
        """初始化房间管理器"""
        self.rooms = []
        self.current_room = None
        self.current_position = {'x': 0, 'y': 0}
        self.map_size = Config.MAP_SIZE
    
    def generate_map(self):
        """生成地图"""
        self.rooms = []
        
        # 随机生成起点和终点位置
        start_x = random.randint(0, self.map_size - 1)
        start_y = random.randint(0, self.map_size - 1)
        
        end_x, end_y = start_x, start_y
        while end_x == start_x and end_y == start_y:
            end_x = random.randint(0, self.map_size - 1)
            end_y = random.randint(0, self.map_size - 1)
        
        # 创建房间网格
        for y in range(self.map_size):
            for x in range(self.map_size):
                # 确定房间类型
                if x == start_x and y == start_y:
                    room_type = Config.ROOM_TYPES['START']
                elif x == end_x and y == end_y:
                    room_type = Config.ROOM_TYPES['END']
                else:
                    room_type = Config.ROOM_TYPES['NORMAL']
                
                # 创建房间
                room = Room(x, y, room_type)
                
                # 设置初始连接
                room.connections = {
                    'up': y > 0,
                    'down': y < self.map_size - 1,
                    'left': x > 0,
                    'right': x < self.map_size - 1
                }
                
                self.rooms.append(room)
        
        # 确保存在从起点到终点的路径
        self._ensure_path_exists(start_x, start_y, end_x, end_y)
        
        # 将第二个房间设置为BOSS房间
        # 找到起点房间的第一个连接房间
        start_room = self.get_room(start_x, start_y)
        boss_room_found = False
        
        # 检查起点房间的所有连接方向
        for direction, connected in start_room.connections.items():
            if connected:
                # 计算相邻房间的坐标
                if direction == 'up':
                    boss_x, boss_y = start_x, start_y - 1
                elif direction == 'down':
                    boss_x, boss_y = start_x, start_y + 1
                elif direction == 'left':
                    boss_x, boss_y = start_x - 1, start_y
                elif direction == 'right':
                    boss_x, boss_y = start_x + 1, start_y
                else:
                    continue
                
                # 获取相邻房间并设置为BOSS房间
                boss_room = self.get_room(boss_x, boss_y)
                if boss_room and boss_room.room_type != Config.ROOM_TYPES['START'] and boss_room.room_type != Config.ROOM_TYPES['END']:
                    boss_room.room_type = Config.ROOM_TYPES['BOSS']
                    boss_room_found = True
                    break
        
        # 如果没有找到合适的房间，默认将起点旁边的第一个房间设为BOSS
        if not boss_room_found and len(self.rooms) > 1:
            # 找到第一个非起点和终点的房间
            for room in self.rooms:
                if room.room_type != Config.ROOM_TYPES['START'] and room.room_type != Config.ROOM_TYPES['END']:
                    room.room_type = Config.ROOM_TYPES['BOSS']
                    break
        
        # 设置当前房间为起点
        self.current_position = {'x': start_x, 'y': start_y}
        self.current_room = self.get_room(start_x, start_y)
        self.current_room.explored = True
    
    def _ensure_path_exists(self, start_x, start_y, end_x, end_y):
        """确保存在从起点到终点的路径
        
        Args:
            start_x: 起点x坐标
            start_y: 起点y坐标
            end_x: 终点x坐标
            end_y: 终点y坐标
        """
        # 简化版：直接连接起点和终点
        current_x, current_y = start_x, start_y
        
        while current_x != end_x or current_y != end_y:
            room = self.get_room(current_x, current_y)
            
            if current_x < end_x:
                room.connections['right'] = True
                next_room = self.get_room(current_x + 1, current_y)
                if next_room:
                    next_room.connections['left'] = True
                current_x += 1
            elif current_x > end_x:
                room.connections['left'] = True
                next_room = self.get_room(current_x - 1, current_y)
                if next_room:
                    next_room.connections['right'] = True
                current_x -= 1
            elif current_y < end_y:
                room.connections['down'] = True
                next_room = self.get_room(current_x, current_y + 1)
                if next_room:
                    next_room.connections['up'] = True
                current_y += 1
            elif current_y > end_y:
                room.connections['up'] = True
                next_room = self.get_room(current_x, current_y - 1)
                if next_room:
                    next_room.connections['down'] = True
                current_y -= 1
    
    def get_room(self, x, y):
        """获取指定坐标的房间
        
        Args:
            x: x坐标
            y: y坐标
        
        Returns:
            Room: 房间对象，如果不存在则返回None
        """
        if x < 0 or x >= self.map_size or y < 0 or y >= self.map_size:
            return None
        
        return self.rooms[y * self.map_size + x]
    
    def transition_room(self, direction):
        """切换房间
        
        Args:
            direction: 方向 ('up', 'down', 'left', 'right')
        """
        # 计算新位置
        dx, dy = 0, 0
        if direction == 'up':
            dy = -1
        elif direction == 'down':
            dy = 1
        elif direction == 'left':
            dx = -1
        elif direction == 'right':
            dx = 1
        
        new_x = self.current_position['x'] + dx
        new_y = self.current_position['y'] + dy
        
        # 检查新位置是否有效
        new_room = self.get_room(new_x, new_y)
        if new_room:
            self.current_position = {'x': new_x, 'y': new_y}
            self.current_room = new_room
            
            # 标记为已探索
            new_room.explored = True
            
            # 如果房间未清理且未生成内容，生成敌人
            if not new_room.cleared and len(new_room.enemies) == 0:
                if new_room.room_type not in [Config.ROOM_TYPES['START'], Config.ROOM_TYPES['END']]:
                    new_room.generate_content(None)
    
    def update(self, player):
        """更新房间管理器
        
        Args:
            player: 玩家对象
        """
        if self.current_room:
            self.current_room.update(player)
    
    def render(self, screen):
        """渲染房间管理器
        
        Args:
            screen: Pygame屏幕对象
        """
        if self.current_room:
            self.current_room.render(screen)
