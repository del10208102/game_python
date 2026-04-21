"""
玩家类
管理玩家的属性、行为和渲染
"""

import pygame
import math
import os
from pathlib import Path
from src.config import Config

class Player:
    """玩家类"""
    
    def __init__(self, x, y):
        """初始化玩家
        
        Args:
            x: 初始x坐标
            y: 初始y坐标
        """
        # 位置和大小
        self.x = x
        self.y = y
        
        # 加载玩家图像
        assets_dir = Path(__file__).parent.parent / "assets" / "images"
        player_image_path = assets_dir / "古明地恋像素绘.png"
        bullet_image_path = assets_dir / "bullet1.png"
        hitbox_image_path = assets_dir / "判定点.png"
        
        self.image = None
        self.bullet_image = None
        self.hitbox_image = None
        self.width = 30
        self.height = 30
        
        try:
            if player_image_path.exists():
                self.image = pygame.image.load(str(player_image_path)).convert_alpha()
                # 优化资源尺寸
                target_width = 60
                target_height = 60
                self.image = pygame.transform.scale(self.image, (target_width, target_height))
                self.width = target_width
                self.height = target_height
                print(f"[玩家] 成功加载并缩放图像: {player_image_path}")
            else:
                print(f"[玩家] 图像文件不存在: {player_image_path}")
        except Exception as e:
            print(f"[玩家] 加载图像失败: {e}")
        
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
        
        # 判定点大小（调整为当前尺寸的50%）
        self.hitbox_radius = 4
        
        # 颜色（备用）
        self.color = Config.COLORS['BLUE']
    
    def update(self):
        """更新玩家状态"""
        # 处理移动
        self._handle_movement()
        
        # 更新子弹
        self._update_bullets()
        
        # 更新增益效果
        self._update_buffs()
        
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
    
    def shoot(self, target_pos):
        """射击
        
        Args:
            target_pos: 目标位置 (x, y)
        """
        current_time = pygame.time.get_ticks()
        
        # 检查射击冷却
        if current_time - self.last_shot_time < self.fire_rate:
            return
        
        # 计算射击方向
        dx = target_pos[0] - (self.x + self.width / 2)
        dy = target_pos[1] - (self.y + self.height / 2)
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance == 0:
            return
        
        # 标准化方向向量
        dx /= distance
        dy /= distance
        
        # 创建子弹
        bullet = {
            'x': self.x + self.width / 2,
            'y': self.y + self.height / 2,
            'dx': dx * Config.BULLET_SPEED,
            'dy': dy * Config.BULLET_SPEED,
            'damage': self.damage,
            'radius': 4
        }
        
        self.bullets.append(bullet)
        self.last_shot_time = current_time
    
    def take_damage(self, damage):
        """受到伤害
        
        Args:
            damage: 伤害值
        """
        # 计算防御减免
        defense_reduction = 1.0
        for buff in self.buffs:
            if 'defense' in buff:
                defense_reduction *= buff['defense']
        
        # 应用伤害
        actual_damage = int(damage * defense_reduction)
        self.health -= actual_damage
        
        # 检查死亡
        if self.health <= 0:
            self.health = 0
    
    def gain_exp(self, amount):
        """获得经验值
        
        Args:
            amount: 经验值数量
        """
        self.exp += amount
        
        # 检查升级
        while self.exp >= self.exp_to_next_level:
            self.exp -= self.exp_to_next_level
            self.level_up()
    
    def level_up(self):
        """升级"""
        self.level += 1
        self.skill_points += 1
        self.exp_to_next_level = int(self.exp_to_next_level * Config.EXP_MULTIPLIER)
        
        # 恢复一些生命值
        self.health = min(self.health + 20, self.max_health)
    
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
        """使用物品
        
        Args:
            index: 物品索引
        """
        if index < 0 or index >= len(self.inventory):
            return
        
        item = self.inventory[index]
        
        # 应用物品效果
        if item.item_type == Config.ITEM_TYPES['HEALING']:
            self.health = min(self.health + item.effect['health'], self.max_health)
        
        elif item.item_type == Config.ITEM_TYPES['BUFF']:
            self._apply_buff(item.effect)
        
        elif item.item_type == Config.ITEM_TYPES['WEAPON']:
            if 'damage' in item.effect:
                self.damage += item.effect['damage']
            if 'fire_rate' in item.effect:
                self.fire_rate = int(self.fire_rate * item.effect['fire_rate'])
        
        # 移除物品
        self.inventory.pop(index)
    
    def _apply_buff(self, effect):
        """应用增益效果
        
        Args:
            effect: 效果字典
        """
        buff = {
            'effect': effect,
            'end_time': pygame.time.get_ticks() + effect.get('duration', 30000)
        }
        
        self.buffs.append(buff)
        
        # 应用即时效果
        if 'speed' in effect:
            self.speed *= effect['speed']
        
        if 'damage' in effect:
            self.damage = int(self.damage * effect['damage'])
    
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
                pygame.draw.circle(screen, Config.COLORS['YELLOW'],
                                 (int(bullet['x']), int(bullet['y'])), bullet['radius'])
        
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
