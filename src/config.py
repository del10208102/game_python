"""
游戏配置文件
定义游戏的所有常量和配置参数
"""

from pathlib import Path

# 项目根目录（game_python），供剧情/资源路径使用，避免硬编码本机绝对路径
PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Config:
    """游戏配置类"""
    
    PROJECT_ROOT = PROJECT_ROOT
    # 主线剧情：多文件清单 main_story_manifest.json → chapters/*.json（单文件 main_story.json 仍保留作参考）
    STORY_JSON_MAIN = PROJECT_ROOT / "assets" / "story" / "main_story_manifest.json"
    STORY_JSON_KOMEIJI = STORY_JSON_MAIN
    STORY_TXT_KOMEIJI = PROJECT_ROOT / "contents" / "komeiji_koishi_complete_story.txt"
    # 分段演出：进入 Boss 房 / 击败 Boss（避免与开篇主线共用同一 JSON 导致重复播放）
    STORY_JSON_BOSS_ROOM = PROJECT_ROOT / "assets" / "story" / "story_boss_room.json"
    STORY_JSON_BOSS_DEFEAT = PROJECT_ROOT / "assets" / "story" / "story_boss_defeat.json"
    
    # 屏幕设置
    SCREEN_WIDTH = 800
    SCREEN_HEIGHT = 600
    FPS = 60
    GAME_TITLE = "AI梦境迷宫"
    
    # 颜色定义
    COLORS = {
        'WHITE': (255, 255, 255),
        'BLACK': (0, 0, 0),
        'RED': (231, 76, 60),
        'GREEN': (46, 204, 113),
        'BLUE': (52, 152, 219),
        'YELLOW': (241, 196, 15),
        'ORANGE': (230, 126, 34),
        'PURPLE': (155, 89, 182),
        'CYAN': (26, 188, 156),
        'GRAY': (149, 165, 166),
        'DARK_GRAY': (52, 73, 94),
        'LIGHT_GRAY': (189, 195, 199),
        'BROWN': (139, 69, 19),
        'LIGHT_BROWN': (205, 133, 63),
        'DARK_BROWN': (101, 67, 33),
        'GOLD': (255, 215, 0),
        'SILVER': (192, 192, 192),
        'BRONZE': (205, 127, 50),
    }
    
    # 游戏配置
    ROOM_SIZE = (800, 600)
    MAP_SIZE = 5
    PLAYER_SPEED = 3
    ENEMY_SPEED = 1.5
    BULLET_SPEED = 6
    
    # 玩家初始属性
    PLAYER_HEALTH = 100
    PLAYER_DAMAGE = 10
    PLAYER_FIRE_RATE = 100  # 毫秒
    
    # 敌人配置
    ENEMY_HEALTH = {
        'tracker': 1,
        'shooter_single': 2,
        'shooter_laser': 2,
        'shooter_fan': 2,
        'elite_tracker': 5,
        'elite_shooter': 6,
        'rusher': 1,
        'boss': 20
    }
    
    ENEMY_SPEED_CONFIG = {
        'tracker': 1.5,
        'shooter_single': 1.0,
        'shooter_laser': 0.8,
        'shooter_fan': 0.9,
        'elite_tracker': 2.0,
        'elite_shooter': 1.2,
        'rusher': 2.6,
        'boss': 1.0
    }
    
    ENEMY_DAMAGE = {
        'tracker': 1,
        'shooter_single': 1,
        'shooter_laser': 1,
        'shooter_fan': 1,
        'elite_tracker': 2,
        'elite_shooter': 2,
        'rusher': 1,
        'boss': 3
    }
    
    # 敌人经验值配置
    ENEMY_EXP = {
        'tracker': 10,
        'shooter_single': 15,
        'shooter_laser': 20,
        'shooter_fan': 18,
        'elite_tracker': 50,
        'elite_shooter': 60,
        'rusher': 12,
        'boss': 100
    }
    
    # 物品掉落率
    ITEM_DROP_CHANCE = 0.5
    
    # 背包大小
    INVENTORY_SIZE = 20
    
    # 经验值配置
    EXP_PER_LEVEL = 100
    EXP_MULTIPLIER = 1.5
    
    # 房间类型
    ROOM_TYPES = {
        'START': 'start',
        'NORMAL': 'normal',
        'BOSS': 'boss',
        'END': 'end'
    }
    
    # 敌人类型
    ENEMY_TYPES = {
        'TRACKER': 'tracker',
        'SHOOTER_SINGLE': 'shooter_single',
        'SHOOTER_LASER': 'shooter_laser',
        'SHOOTER_FAN': 'shooter_fan',
        'BOSS': 'boss',
        'ELITE_TRACKER': 'elite_tracker',
        'ELITE_SHOOTER': 'elite_shooter'
    }
    
    # 精英怪配置
    ELITE_ENEMY_HEALTH = {
        'elite_tracker': 5,
        'elite_shooter': 6
    }
    
    ELITE_ENEMY_SPEED = {
        'elite_tracker': 2.0,
        'elite_shooter': 1.2
    }
    
    ELITE_ENEMY_DAMAGE = {
        'elite_tracker': 2,
        'elite_shooter': 2
    }
    
    ELITE_ENEMY_EXP = {
        'elite_tracker': 50,
        'elite_shooter': 60
    }
    
    # NPC配置
    NPC_INTERACTION_DISTANCE = 80
    
    # 判定点配置（东方Project风格，中心为角色sprite几何中心）
    HITBOX_RADIUS = 3
    SLOW_SPEED_MULTIPLIER = 0.4  # 低速模式速度倍率
    SLOW_MODE_KEY = 'shift'  # 低速模式按键
    
    # 层级配置
    MAX_FLOOR = 3  # 最大层数
    FLOOR_BONUS_PER_LEVEL = 0.2  # 每层敌人属性加成
    
    # 物品类型
    ITEM_TYPES = {
        'HEALING': 'healing',
        'BUFF': 'buff',
        'WEAPON': 'weapon',
        'SPECIAL': 'special'
    }
    
    # UI配置
    UI_FONT_SIZE = 16
    UI_PADDING = 10
    
    # 小地图配置（右上角，与左上 HUD 错开）
    MINIMAP_SIZE = 168
    MINIMAP_POSITION = (620, 12)
