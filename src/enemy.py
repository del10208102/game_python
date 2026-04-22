"""
敌人类
管理敌人的属性、AI行为和渲染
"""

import pygame
import math
import random
import os
from pathlib import Path
from src.config import Config
from src.danmaku import BossDanmakuBridge
from src.danmaku.enemy_bullet import EnemyBullet
from src.danmaku.pattern_json import emit_pattern_for_enemy, get_emit_interval_ms, load_pattern_data
from src.danmaku.enemy_bullet_pool import EnemyBulletObjectPool

class Enemy:
    """敌人类"""
    
    def __init__(self, x, y, enemy_type='tracker'):
        """初始化敌人
        
        Args:
            x: 初始x坐标
            y: 初始y坐标
            enemy_type: 敌人类型
        """
        # 位置和大小
        self.x = x
        self.y = y
        self.width = 25
        self.height = 25
        
        # 敌人类型
        self.enemy_type = enemy_type
        
        # 加载图像
        assets_dir = Path(__file__).parent.parent / "assets" / "images"
        bullet_image_path = assets_dir / "bullet1.png"
        boss_image_path = assets_dir / "boss.png"
        
        self.bullet_image = None
        self.image = None
        
        try:
            if bullet_image_path.exists():
                self.bullet_image = pygame.image.load(str(bullet_image_path)).convert_alpha()
                print(f"[敌人] 成功加载子弹图像: {bullet_image_path}")
            else:
                print(f"[敌人] 子弹图像文件不存在: {bullet_image_path}")
        except Exception as e:
            print(f"[敌人] 加载子弹图像失败: {e}")
        
        # 加载Boss图像
        if enemy_type == 'boss':
            try:
                if boss_image_path.exists():
                    self.image = pygame.image.load(str(boss_image_path)).convert_alpha()
                    # 优化BOSS图像尺寸
                    target_width = 120
                    target_height = 120
                    self.image = pygame.transform.scale(self.image, (target_width, target_height))
                    self.width = target_width
                    self.height = target_height
                    print(f"[Boss] 成功加载并缩放图像: {boss_image_path}")
                else:
                    print(f"[Boss] 图像文件不存在: {boss_image_path}")
            except Exception as e:
                print(f"[Boss] 加载图像失败: {e}")
        
        # 属性
        if enemy_type == 'boss':
            # Boss特殊处理，6管血条，每管100点
            self.phase_health = 100  # 每管血条的生命值
            self.max_boss_phases = 6  # 最大形态数
            self.total_health = self.phase_health * self.max_boss_phases
            self.health = self.total_health
            self.max_health = self.total_health
        else:
            self.health = Config.ENEMY_HEALTH.get(enemy_type, 1)
            self.max_health = self.health
        
        self.speed = Config.ENEMY_SPEED_CONFIG.get(enemy_type, 1.5)
        self.damage = Config.ENEMY_DAMAGE.get(enemy_type, 1)
        
        # Boss形态相关属性
        self.boss_phase = 1  # 当前形态
        self.is_invincible = False  # 是否无敌
        self.invincible_timer = 0  # 无敌状态计时器
        self.invincible_duration = 4000  # 无敌状态持续时间（毫秒）
        self.is_flashing = False  # 是否闪烁
        self.flash_timer = 0  # 闪烁计时器
        self.flash_interval = 200  # 闪烁间隔（毫秒）
        
        # 射击相关
        self.bullets = []
        self.last_shot_time = 0
        self.shot_cooldown = self._get_shot_cooldown()
        
        # 移动相关
        self.move_direction = random.uniform(0, 2 * math.pi)
        self.move_timer = 0
        self.move_interval = random.randint(1500, 3000)
        
        # 激光攻击相关
        self.laser_active = False
        self.laser_timer = 0
        self.laser_duration = 1500
        self.laser_direction = 0
        
        # 颜色
        self.color = self._get_color()
        
        # 经验值
        self.exp_value = Config.ENEMY_EXP.get(enemy_type, 10)
        
        # 掉落率
        self.drop_chance = Config.ITEM_DROP_CHANCE
        
        # 碰撞相关
        self.last_collision_time = 0  # 上次碰撞时间
        self.collision_cooldown = 500  # 碰撞冷却时间（毫秒），避免连续碰撞造成过多伤害

        self._danmaku = BossDanmakuBridge(self) if enemy_type == 'boss' else None

        self._pattern_data = None
        self._bullet_pool = None
        if enemy_type in ("shooter_single", "shooter_fan", "shooter_laser", "elite_shooter"):
            self._pattern_data = load_pattern_data()
            self._bullet_pool = EnemyBulletObjectPool()
            self.shot_cooldown = get_emit_interval_ms(enemy_type, self._pattern_data, self.shot_cooldown)
        # 受击与位移（自机弹击退、开题“命中反馈”）
        self.kb_vx: float = 0.0
        self.kb_vy: float = 0.0
        self.hit_flash_ms: float = 0.0
        # 简化 FSM 状态机：开题 2.1.1(2) 以状态描述 AI 行为
        self.fsm_state: str = "idle"
    
    def _get_shot_cooldown(self):
        """获取射击冷却时间"""
        cooldowns = {
            'tracker': 500,
            'shooter_single': 1200,
            'shooter_laser': 2000,
            'shooter_fan': 1800,
            'rusher': 400,
            'elite_tracker': 700,
            'elite_shooter': 850,
            'boss': 1000
        }
        return cooldowns.get(self.enemy_type, 1500)
    
    def _get_color(self):
        """获取敌人颜色"""
        colors = {
            'tracker': Config.COLORS['RED'],
            'shooter_single': Config.COLORS['ORANGE'],
            'shooter_laser': Config.COLORS['BLUE'],
            'shooter_fan': Config.COLORS['PURPLE'],
            'rusher': (255, 100, 80),
            'elite_tracker': (200, 70, 90),
            'elite_shooter': (200, 130, 255),
            'boss': Config.COLORS['GOLD']
        }
        return colors.get(self.enemy_type, Config.COLORS['RED'])
    
    def _integrate_knockback_and_flash(self, dt) -> None:
        """击退衰减与受击闪白计时（先于 AI）。"""
        t = max(1e-3, float(dt))
        f = t / 16.0
        ddec = float(Config.HIT_KNOCKBACK_DECAY) ** f
        self.kb_vx *= ddec
        self.kb_vy *= ddec
        if abs(self.kb_vx) < 0.04:
            self.kb_vx = 0.0
        if abs(self.kb_vy) < 0.04:
            self.kb_vy = 0.0
        self.x += self.kb_vx * f
        self.y += self.kb_vy * f
        if self.hit_flash_ms > 0:
            self.hit_flash_ms = max(0.0, self.hit_flash_ms - float(t))
    
    def update(self, player, dt):
        """更新敌人状态（含简化 FSM 分支与击退/闪白）。
        
        Args:
            player: 玩家对象
            dt: 时间增量
        """
        self._integrate_knockback_and_flash(dt)
        # 更新Boss无敌状态和闪烁效果
        if self.enemy_type == 'boss':
            if self.is_invincible:
                self.invincible_timer += dt
                self.flash_timer += dt
                
                # 检查无敌状态是否结束
                if self.invincible_timer >= self.invincible_duration:
                    self.is_invincible = False
                    self.is_flashing = False
                    print(f"[Boss] 第 {self.boss_phase} 形态激活完成，无敌状态解除")

        if self._danmaku:
            self._danmaku.difficulty.update(dt, player)
        
        # 根据敌人类型执行不同行为（FSM 在各自 _update_* 内通过 self.fsm_state 区分）
        if self.enemy_type == 'tracker':
            self._update_tracker(player)
        elif self.enemy_type == 'rusher':
            self._update_rusher(player)
        elif self.enemy_type == 'elite_tracker':
            self._update_elite_tracker(player)
        elif self.enemy_type == 'shooter_single':
            self._update_shooter_single(player, dt)
        elif self.enemy_type == 'shooter_laser':
            self._update_shooter_laser(player, dt)
        elif self.enemy_type == 'shooter_fan':
            self._update_shooter_fan(player, dt)
        elif self.enemy_type == 'elite_shooter':
            self._update_elite_shooter(player, dt)
        elif self.enemy_type == 'boss':
            if not self.is_invincible:
                self._update_boss(player, dt)
        
        # 更新子弹
        self._update_bullets(player, dt)
        
        # 边界检查
        self._check_boundaries()
    
    def _update_tracker(self, player):
        """FSM: chase ->（近距）attack"""
        self.fsm_state = "chase"
        dx = player.x - self.x
        dy = player.y - self.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance > 1e-3:
            self.x += (dx / distance) * self.speed
            self.y += (dy / distance) * self.speed
        else:
            distance = 0.0
        
        current_time = pygame.time.get_ticks()
        if current_time - self.last_shot_time > self.shot_cooldown and distance < 50:
            self.fsm_state = "attack"
            player.take_damage(self.damage)
            self.last_shot_time = current_time
    
    def _update_rusher(self, player) -> None:
        """高速追击 + 近身撕咬，FSM: chase/attack。"""
        self.fsm_state = "chase"
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.hypot(dx, dy) or 1.0
        sp = self.speed * 1.1
        self.x += (dx / dist) * sp
        self.y += (dy / dist) * sp
        now = pygame.time.get_ticks()
        if dist < 38 and now - self.last_shot_time > 320:
            self.fsm_state = "attack"
            player.take_damage(max(1, int(self.damage * 0.65)))
            self.last_shot_time = now

    def _update_elite_tracker(self, player) -> None:
        """精英追踪：更耐打、近身判定略远，FSM: chase/attack。"""
        self.fsm_state = "chase"
        dx = player.x - self.x
        dy = player.y - self.y
        distance = math.hypot(dx, dy) or 0.0
        if distance > 1e-3:
            self.x += (dx / distance) * self.speed * 0.92
            self.y += (dy / distance) * self.speed * 0.92
        t = pygame.time.get_ticks()
        if t - self.last_shot_time > self.shot_cooldown and distance < 58:
            self.fsm_state = "attack"
            player.take_damage(self.damage)
            self.last_shot_time = t

    def _update_elite_shooter(self, player, dt) -> None:
        """FSM: patrol/attack，JSON 与 shooter_single 回退，射速与走位略 aggressive。"""
        self.fsm_state = "patrol"
        self.move_timer += float(dt)
        if self.move_timer > self.move_interval:
            self.move_direction = random.uniform(0, 2 * math.pi)
            self.move_timer = 0.0
            self.move_interval = random.randint(1100, 2400)
        self.x += math.cos(self.move_direction) * self.speed * 0.78
        self.y += math.sin(self.move_direction) * self.speed * 0.78
        t = pygame.time.get_ticks()
        if t - self.last_shot_time > self.shot_cooldown:
            self.fsm_state = "attack"
            emit_pattern_for_enemy(
                self, player, self._pattern_data, self._bullet_pool, self.bullets
            )
            self.last_shot_time = t
    
    def _update_shooter_single(self, player, dt):
        """更新单发射手"""
        # 随机移动
        self.move_timer += dt
        if self.move_timer > self.move_interval:
            self.move_direction = random.uniform(0, 2 * math.pi)
            self.move_timer = 0
            self.move_interval = random.randint(1500, 3000)
        
        # 移动
        self.x += math.cos(self.move_direction) * self.speed * 0.7
        self.y += math.sin(self.move_direction) * self.speed * 0.7
        
        # 射击（JSON 参数化）
        current_time = pygame.time.get_ticks()
        if current_time - self.last_shot_time > self.shot_cooldown:
            emit_pattern_for_enemy(self, player, self._pattern_data, self._bullet_pool, self.bullets)
            self.last_shot_time = current_time
    
    def _update_shooter_laser(self, player, dt):
        """更新激光射手"""
        # 缓慢移动
        self.move_timer += dt
        if self.move_timer > self.move_interval:
            self.move_direction = random.uniform(0, 2 * math.pi)
            self.move_timer = 0
            self.move_interval = random.randint(2500, 4000)
        
        # 移动
        self.x += math.cos(self.move_direction) * self.speed * 0.5
        self.y += math.sin(self.move_direction) * self.speed * 0.5
        
        # 激光攻击
        current_time = pygame.time.get_ticks()
        if current_time - self.last_shot_time > self.shot_cooldown:
            self._start_laser_attack(player)
            self.last_shot_time = current_time
        
        # 更新激光状态
        if self.laser_active:
            self.laser_timer += dt
            if self.laser_timer > self.laser_duration:
                self.laser_active = False
                self.laser_timer = 0
    
    def _update_shooter_fan(self, player, dt):
        """更新扇形射手"""
        # 随机移动
        self.move_timer += dt
        if self.move_timer > self.move_interval:
            self.move_direction = random.uniform(0, 2 * math.pi)
            self.move_timer = 0
            self.move_interval = random.randint(2000, 3500)
        
        # 移动
        self.x += math.cos(self.move_direction) * self.speed * 0.6
        self.y += math.sin(self.move_direction) * self.speed * 0.6
        
        # 扇形射击（JSON 参数化）
        current_time = pygame.time.get_ticks()
        if current_time - self.last_shot_time > self.shot_cooldown:
            emit_pattern_for_enemy(self, player, self._pattern_data, self._bullet_pool, self.bullets)
            self.last_shot_time = current_time
    
    def _update_boss(self, player, dt):
        """更新BOSS：模块化东方风弹幕 + 激光"""
        if self._danmaku and not self.is_invincible:
            self._danmaku.update_fire(self, player, dt)

        # 更新激光状态
        if self.laser_active:
            self.laser_timer += dt
            if self.laser_timer > self.laser_duration:
                self.laser_active = False
                self.laser_timer = 0
        
        # 缓慢追踪玩家，形态越高速度越快
        dx = player.x - self.x
        dy = player.y - self.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        speed_multiplier = 0.5 + (self.boss_phase - 1) * 0.1  # 形态越高速度越快
        if distance > 200:  # 保持一定距离
            self.x += (dx / distance) * self.speed * speed_multiplier
            self.y += (dy / distance) * self.speed * speed_multiplier
    
    def _start_laser_attack(self, player):
        """开始激光攻击"""
        self.laser_active = True
        self.laser_timer = 0
        self.laser_direction = math.atan2(
            player.y - self.y,
            player.x - self.x
        )
    
    def _update_bullets(self, player, dt):
        """更新子弹：Boss 字典弹；普通敌人 EnemyBullet 实例。"""
        if self._danmaku:
            self._danmaku.update_bullets(self, player, dt)
            self._danmaku.update_sparks(dt)
            return

        for bullet in self.bullets[:]:
            if isinstance(bullet, EnemyBullet):
                bullet.update(dt, player)
                if bullet.is_offscreen():
                    self.bullets.remove(bullet)
                    if self._bullet_pool:
                        self._bullet_pool.release(bullet)

    def release_enemy_bullet(self, bullet):
        """归还对象池：Boss 字典弹或普通敌弹实例。"""
        if self._danmaku:
            self._danmaku.release_bullet(bullet)
        elif self._bullet_pool and isinstance(bullet, EnemyBullet):
            self._bullet_pool.release(bullet)

    def spawn_danmaku_hit_fx(self, x, y):
        """玩家被敌弹命中时的火花特效。"""
        if self._danmaku:
            self._danmaku.spawn_hit_spark(x, y)
    
    def _check_boundaries(self):
        """检查边界"""
        self.x = max(0, min(Config.SCREEN_WIDTH - self.width, self.x))
        self.y = max(0, min(Config.SCREEN_HEIGHT - self.height, self.y))
    
    def _start_phase_transition(self):
        """开始形态切换过渡"""
        if self.boss_phase <= self.max_boss_phases:
            # 进入无敌状态
            self.is_invincible = True
            self.is_flashing = True
            self.invincible_timer = 0
            self.flash_timer = 0
            print(f"[Boss] 进入第 {self.boss_phase} 形态，无敌状态激活")
    
    def take_damage(self, damage, *, knock_vx: float = 0.0, knock_vy: float = 0.0) -> None:
        """受到伤害，配合自机弹击退与受击闪白（开题命中反馈）。"""
        if self.enemy_type == "boss" and self.is_invincible:
            return
        self.health -= damage
        self.hit_flash_ms = float(getattr(Config, "HIT_FLASH_MS", 90))
        bmul = 0.2 if self.enemy_type == "boss" else 1.0
        self.kb_vx += float(knock_vx) * bmul
        self.kb_vy += float(knock_vy) * bmul
        
        # 处理Boss形态切换
        if self.enemy_type == 'boss':
            # 计算当前应该的形态
            current_phase = (self.total_health - self.health) // self.phase_health + 1
            
            # 如果形态发生变化
            if current_phase > self.boss_phase:
                self.boss_phase = current_phase
                self._start_phase_transition()
            
            # 检查是否被击败
            if self.health <= 0:
                self.health = 0
    
    def should_drop_item(self):
        """是否应该掉落物品
        
        Returns:
            bool: 是否掉落
        """
        return random.random() < self.drop_chance
    
    def drop_item(self):
        """掉落物品
        
        Returns:
            Item: 物品对象
        """
        from src.item import ItemGenerator
        return ItemGenerator.generate_random_item(self.x, self.y)
    
    def collides_with(self, other):
        """检查碰撞
        
        Args:
            other: 另一个对象
        
        Returns:
            bool: 是否碰撞
        """
        return (self.x < other.x + other.width and
                self.x + self.width > other.x and
                self.y < other.y + other.height and
                self.y + self.height > other.y)
    
    def render(self, screen):
        """渲染敌人
        
        Args:
            screen: Pygame屏幕对象
        """
        # 绘制敌人
        if self.image:
            # 处理Boss闪烁效果
            if self.enemy_type == 'boss' and self.is_flashing:
                # 每200毫秒闪烁一次
                if (self.flash_timer // self.flash_interval) % 2 == 0:
                    screen.blit(self.image, (self.x, self.y))
            else:
                screen.blit(self.image, (self.x, self.y))
        else:
            # 备用绘制
            pygame.draw.rect(screen, self.color,
                            (self.x, self.y, self.width, self.height))
        if self.hit_flash_ms > 0.0 and not (self.enemy_type == "boss" and self.is_flashing):
            mx = int(max(4, self.width))
            my = int(max(4, self.height))
            a = 110.0 * min(1.0, float(self.hit_flash_ms) / float(getattr(Config, "HIT_FLASH_MS", 90) or 90.0))
            flash = pygame.Surface((mx, my), pygame.SRCALPHA)
            flash.fill((255, 255, 255, int(a)))
            screen.blit(flash, (int(self.x), int(self.y)))
        
        # 绘制生命值条（BOSS显示）
        if self.enemy_type == 'boss':
            # 绘制6管血条
            health_bar_width = self.width * 2
            health_bar_height = 5
            phase_bar_width = health_bar_width / self.max_boss_phases
            
            # 绘制背景
            pygame.draw.rect(screen, Config.COLORS['DARK_GRAY'],
                           (self.x - self.width // 2, self.y - 15,
                            health_bar_width, health_bar_height))
            
            # 绘制当前形态的血条
            for phase in range(1, self.max_boss_phases + 1):
                if phase < self.boss_phase:
                    # 已完成的形态，血条为空
                    pass
                elif phase == self.boss_phase:
                    # 当前形态，显示剩余血量
                    phase_health = self.phase_health - ((self.total_health - self.health) % self.phase_health)
                    phase_ratio = phase_health / self.phase_health
                    pygame.draw.rect(screen, Config.COLORS['RED'],
                                   (self.x - self.width // 2 + (phase - 1) * phase_bar_width, self.y - 15,
                                    int(phase_bar_width * phase_ratio), health_bar_height))
                else:
                    # 未激活的形态，血条满
                    pygame.draw.rect(screen, Config.COLORS['GREEN'],
                                   (self.x - self.width // 2 + (phase - 1) * phase_bar_width, self.y - 15,
                                    phase_bar_width, health_bar_height))
        
        # 绘制激光
        if self.laser_active:
            laser_length = 500
            end_x = self.x + self.width / 2 + math.cos(self.laser_direction) * laser_length
            end_y = self.y + self.height / 2 + math.sin(self.laser_direction) * laser_length
            
            pygame.draw.line(screen, Config.COLORS['CYAN'],
                           (self.x + self.width / 2, self.y + self.height / 2),
                           (end_x, end_y), 4)
        
        # 绘制子弹（Boss：字典弹 + 分批贴图；普通敌人：EnemyBullet 多态绘制）
        if self.enemy_type == 'boss' and self._danmaku:
            self._danmaku.render(screen)
        else:
            for bullet in self.bullets:
                if isinstance(bullet, EnemyBullet):
                    col = getattr(bullet, "color", self.color)
                    if not isinstance(col, tuple):
                        col = self.color
                    bullet.draw(screen, self.bullet_image, col)
                elif self.bullet_image:
                    bullet_rect = self.bullet_image.get_rect(center=(int(bullet["x"]), int(bullet["y"])))
                    screen.blit(self.bullet_image, bullet_rect)
                else:
                    pygame.draw.circle(
                        screen, self.color, (int(bullet["x"]), int(bullet["y"])), bullet.get("radius", 3)
                    )
