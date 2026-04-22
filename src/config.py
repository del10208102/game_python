"""
游戏配置文件
定义游戏的所有常量和配置参数
"""

from pathlib import Path

# 项目根目录（game_python），供剧情/资源路径使用，避免硬编码本机绝对路径
PROJECT_ROOT = Path(__file__).resolve().parent.parent
# 开题 2.2.3：根目录 saves/；全游戏存盘 JSON 与 UI 的 F5/F9 一致
SAVE_DIR_ROOT = PROJECT_ROOT / "saves"


class Config:
    """游戏配置类"""
    
    PROJECT_ROOT = PROJECT_ROOT
    SAVE_DIR_ROOT = SAVE_DIR_ROOT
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
    # 与开题/论文主标题一致
    GAME_TITLE = "梦境界：意识与无意识的交界"
    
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
    # 开题 DDA 调节表中普通房敌人数（未接入 DDA 前作为静态范围）
    NORMAL_ENEMY_COUNT_MIN = 3
    NORMAL_ENEMY_COUNT_MAX = 8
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
    
    # 战斗：暴击/元素（开题 2.1.1 伤害进阶，简化为可扩展结构）
    CRIT_CHANCE_BASE = 0.06
    CRIT_LUCK_PER_POINT = 0.04
    CRIT_CHANCE_CAP = 0.32
    CRIT_DAMAGE_MULT = 1.65
    # 元素对特定敌类克制（以类型名归类，可随策划调整）
    ELEMENT_TYPE_ORDER = "order"
    ELEMENT_TYPE_EMO = "emotion"
    ELEMENT_BONUS_V_ORDER_WEAK = 1.12
    ELEMENT_BONUS_V_EMO_WEAK = 1.1
    # 接触伤害：对玩家，占敌人攻击面板的比例（与开题受击/碰撞一致调参）
    CONTACT_DAMAGE_FRAC = 0.5
    # 自机弹命中击退
    HIT_KNOCKBACK_STRENGTH = 5.5
    HIT_KNOCKBACK_DECAY = 0.82
    HIT_FLASH_MS = 90
    
    # 自机多帧立绘：三行 = IDLE / WALK / JUMP；每行左侧常有行名文字，列数 3/4/3 不等，勿用全图等分四列
    # 部分导出把「灰白格」画进 RGB 而 alpha 全为 255，需运行时按色度+亮度去底（见 player._dematte_baked_transparency）
    PLAYER_SPRITE_SHEET = "Generated Image April 22, 2026 - 9_11PM.png"
    # 行分割 [y0, y1)（与图高一致，不够则按比例）
    PLAYER_SPRITE_ROW_BANDS = ((0, 341), (341, 682), (682, 1024))
    # 行顶额外裁掉「行内标题」等（若文字只在左侧，保持 0）
    PLAYER_SPRITE_LABEL_SKIP = 0
    # 每行帧数；切图从自动检测的「有墨起始 x」起横向等分
    PLAYER_SPRITE_FRAMES_PER_ROW = (3, 4, 3)
    # 去「假透明」格：高亮度且低色差的像素视为底并设 alpha=0
    PLAYER_SPRITE_BG_DEMAATTE = True
    PLAYER_SPRITE_BG_LUMA_MIN = 158
    PLAYER_SPRITE_BG_CHROMA_MAX = 32
    PLAYER_SPRITE_BG_LUMA_ALSO = 240
    PLAYER_SPRITE_BG_CHROMA_ALSO = 18
    # 自动找每行从左侧起第一列有「足够非底像素」的 x（跳过 IDLE/WALK/JUMP 等侧标）
    PLAYER_SPRITE_LEFT_AUTODETECT = True
    PLAYER_SPRITE_LEFT_INK_PER_COL = 28
    # 每帧先按高度等比缩放，再放进统一宽高的画布，避免多帧脚/中心错位抖动
    PLAYER_SPRITE_DISPLAY_HEIGHT = 72
    # 统一画布上对齐：水平 center / left / right，垂直 bottom（脚底）/ center / top
    PLAYER_SPRITE_ANCHOR_H = "center"
    PLAYER_SPRITE_ANCHOR_V = "bottom"
    PLAYER_ANIM_FRAME_MS = 115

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
    # 掉落四类基础权重（与 luck、楼层、DDA 组合；不必和为 1）
    ITEM_WEIGHT_HEALING = 0.46
    ITEM_WEIGHT_BUFF = 0.22
    ITEM_WEIGHT_WEAPON = 0.20
    ITEM_WEIGHT_SPECIAL = 0.12
    # DDA 对经验倍率的硬夹（开题 2.1.1(6) 经验 0.8–1.2）
    DDA_EXP_MULT_MIN = 0.8
    DDA_EXP_MULT_MAX = 1.2
    # 房间遇敌/承伤 DDA 夹制（开题 2.1.1(6) 正/负反馈）
    DDA_SPAWN_LO = 0.90
    DDA_SPAWN_HI = 1.08
    DDA_CONTACT_DMG_TAKEN_LO = 0.88
    DDA_CONTACT_DMG_TAKEN_HI = 1.04
    
    # UI配置
    UI_FONT_SIZE = 16
    UI_PADDING = 10
    
    # 小地图配置（右上角，与左上 HUD 错开）
    MINIMAP_SIZE = 168
    MINIMAP_POSITION = (620, 12)
