# API 与模块说明

## 入口

- `main.py`：初始化 Pygame、窗口、主循环 `Game.run()`

## 核心类（`src/`）

| 模块 | 主要类型 | 职责 |
|------|----------|------|
| `config.py` | `Config` | 全路径常量、屏幕、键位、**`SAVE_DIR_ROOT`**、游戏名等 |
| `game.py` | `Game`, `GameState` | 状态机、输入、与房间/剧情/存盘的衔接 |
| `room.py` | `Room`, `RoomManager` | **DFS 地图**、`map_gen_seed`、`current_floor`、房间切换、终点下楼传送门 |
| `player.py` | `Player` | 移动、射击、判定点、背包等 |
| `enemy.py` | `Enemy` | 敌人与 Boss 行为、弹幕桥接、**FSM 状态 `fsm_state`**、受击闪白/击退 |
| `combat.py` | 函数 | `pre_roll_crit`、`final_damage_on_hit`（暴击+元素倍率）、`knockback_from_bullet` |
| `item.py` | `Item`, `ItemGenerator`, `ItemEffects` | 四类物品及特殊品目录、按权重/楼层/等级/DDA 生成掉落、统一拾取效果 |
| `dda.py` | `RuntimeBalance` | 经验/掉落/遇敌数/体碰承伤：多指标 EMA、`on_room_cleared` 房间结算、`record_damage_taken` |
| `world_state.py` | `NarrativeWorld`, `resolve_ending_id` | 剧情 flags、死亡/Boss 计数；三结局 id：`true` / `bad` / `neutral` |
| `save_manager.py` | `SaveManager` | 根目录 `saves/` 全存档；`version`≥3 含 `narrative`；v2 含地图/楼层（及 `Player` 成长字段） |
| `story_manager.py` | `StoryManager` | 剧情块；`options` 项可带 `set_flags` / `dream_points` 写入 `NarrativeWorld` |
| `danmaku/` | `BossDanmakuBridge`、`DanmakuPatternController`、`kinematics` | Boss 阶段弹幕、JSON `assets/danmaku/boss_danmaku_config.json`、对象池 |
| `sound_manager.py` | `SoundManager` | 在 `assets/sounds` 与 `assets/audio` 中按文件名加载 |

## 路径常量（`config.Config`）

- `PROJECT_ROOT`：仓库根
- `SAVE_DIR_ROOT`：`PROJECT_ROOT / "saves"`
- `GAME_TITLE`：与论文标题一致
- `MAP_SIZE`：地图边长（5）
- `MAX_FLOOR`：最大可下楼层次
- `ITEM_WEIGHT_HEALING` / `BUFF` / `WEAPON` / `SPECIAL`：掉落四类权重（与 `ItemGenerator` 联用）
- `DDA_EXP_MULT_MIN` / `DDA_EXP_MULT_MAX`：DDA 经验倍率上下限（`dda.RuntimeBalance`）
- `DDA_SPAWN_*` / `DDA_CONTACT_DMG_TAKEN_*`：遇敌数与体碰承伤夹制

## 存档文件

- 路径：`saves/game_slot_{n}.json`（`n` 为槽位，默认 F5/F9 使用 1）
- **v2**：`map_gen_seed`、`current_floor`
- **v3**：`narrative`（`NarrativeWorld.to_dict()`：flags、deaths、boss_defeats、rooms_cleared_total、dream_points）

## 弹幕与性能

- Boss 发弹间隔与 `PatternParams`：`assets/danmaku/boss_danmaku_config.json`（目标 60 FPS 与 `Config.FPS` 一致；按 F3 显示实时帧率）。
- 普通敌弹轨迹类型见 `assets/danmaku/enemy_patterns.json` 与 `pattern_json.spawn_bullets_from_group`。
