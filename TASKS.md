# 毕设《梦境界》任务清单

依据**五份工作周报**与**开题报告**整理；与当前实现冲突时，以本清单与 PDF 最终版为准。

---

## 一、工程目录与元数据

- [x] 与开题一致的项目/产品命名；程序标题、资源与论文表述统一（`Config.GAME_TITLE` + README）。
- [x] 目录补全或等价补全：`assets/images`、`assets/audio`、`assets/sounds`、`assets/fonts`、`assets/data`、`docs/`（`design.md`、`api.md`）、根 `README`、**根 `saves/`**（主存档；`SaveManager` 使用 `Config.SAVE_DIR_ROOT`）。
- [x] 依赖与运行环境说明：Python 3.11+、Pygame 2.5+（`requirements.txt` 与 README）。

## 二、地图与房间

- [x] 5×5 网格、四类房间（起点/普通/BOSS/终点）与连通性（**DFS 迷宫生成**）。
- [x] **地图随机种子**可复现布局。
- [x] 开题中普通房敌人数区间（3–8，待 DDA 后联动调节）。
- [x] **多层/楼层**：`current_floor`、终点 `level_portal` 下楼；最大层数可配置。
- [ ] 若开题/论文另含柏林噪声、随机种子写进“楼层 meta”等，在《设计说明》中界定后补全。

## 三、战斗、敌人、碰撞

- [x] 俯视角射击、鼠标瞄准、自动射击、武器与弹道升级。
- [x] 敌人 FSM 与差异化；伤害含暴击/元素等（以开题为准）。
- [x] 命中反馈（闪光、击退等）。
- [x] 普通敌人与玩家碰撞（判定与冷却已部分实现，与贴图对齐）。
- [x] 所有可生成敌人类型具备完整 `update` 行为（含精英、rush 等）。

**实现说明（第三节）**  

- 射击：每帧 `aim_pos=鼠标` + 左键按住 `try_shoot_at` 连发；`damage_base`+发弹时 `pre_roll_crit`；命中时 `final_damage_on_hit` 叠元素；`level` 提升略增大弹体半径。  
- 元素：`combat.py` 以敌类类型归纳 `order`/`emotion` 克制；`Player.bullet_affinity` 默认 `neutral`，可后续由 Buff/物品写入。  
- 命中反馈：`Enemy.hit_flash_ms` 闪白 + `kb_vx/ky` 击退；`Config.HIT_FLASH_MS`、`HIT_KNOCKBACK_*`。  
- 体碰：`HITBOX_RADIUS` 与 Config 统一；接触伤害 = `enemy.damage * CONTACT_DAMAGE_FRAC`。  
- FSM：各型 `_update_*` 内维护 `self.fsm_state`（chase/attack/patrol 等）；`rusher`/`elite_*` 独立 AI；`pattern_json` 为 `elite_shooter` 回退 `shooter_single`。

## 四、物品与成长

- [x] 四类物品（治疗/增益/武器/特殊）与策略扩展、掉落权重。
- [x] 经验、升级、能力点分配（开题 2.1.1（4））。
- [x] 与 DDA 的资源/经验调节联动。

**实现说明（第四节）**

- 物品四类：`ItemGenerator.generate_random_item` 按 `Config.ITEM_WEIGHT_*` 与楼层/等级加权；`SPECIAL_CATALOG` 为特殊品策略位；`ItemEffects.apply_to_player` 统一拾取/使用效果。
- 成长：击杀经 `Player.gain_exp` 与升级阈值；`allocate_stat_point` 分配能力点；Buff 中 `exp_incoming` 与 DDA 倍率叠乘；护盾/额外命/相性反转等特殊状态已接入 `SaveManager` 与 `Game` 结算。
- DDA：`dda.RuntimeBalance` 随对局与濒死状态提供经验倍率、治疗类掉落倾向与稀有/特殊品偏向；`Game` 在击杀、掉落、每帧 `tick` 中联动（配置 `DDA_EXP_MULT_MIN/MAX` 等）。


## 五、弹幕

- [x] 模块化与轨迹类型（螺旋/正弦/加速/追踪等）、Boss 多阶段、JSON 与对象池、60 FPS。
- [x] 弹幕美感与 Boss 联调（周报要求）。

**实现说明（第五节）**

- 轨迹：`src/danmaku/kinematics.py`（Boss 字典弹）、`EnemyBullet` 子类（线性/正弦/螺旋/加速等）；`pattern_json` 驱动普通敌弹 JSON。
- Boss：`DanmakuPatternController` 按 `boss_phase` 切换环形/螺旋/波/散射/锁定等；`assets/danmaku/boss_danmaku_config.json` 可调发弹间隔与 `PatternParams`；`EnemyBulletObjectPool` + Boss 侧 `BossDanmakuBridge`；弹体双圈渲染提升层次。
- 性能：主循环 `Config.FPS`；**F3** 显示 `clock.get_fps()`。

## 六、动态难度 DDA

- [x] 多维度表现指标、房间结算更新、开题表中的正/负反馈与参数调节。

**实现说明（第六节）**

- `RuntimeBalance`：`tick`（血线 EMA）、`record_damage_taken`（压力 EMA）、`on_room_cleared`（起终点房不计：正反馈低承伤/快清房抬 `mastery`，高承伤略压）；`enemy_count_factor`、`contact_damage_taken_mult`、`exp_gain_multiplier`、掉落倾斜与第四节衔接。
- `Game`：每帧 `add_room_time`；清房时 `on_room_cleared`；体碰经 `contact_damage_taken_mult`；进房 `on_room_enter`；遇敌生成量接 `Room.generate_content(..., dda)`。

## 七、剧情与多结局

- [x] 触发点、对话、ESC 跳过、分支与全局状态。
- [x] 三种结局与条件；剧情 JSON/工具与存档、flags 与全存档一致。

**实现说明（第七节）**

- 全局状态：`NarrativeWorld`（flags、deaths、boss_defeats、rooms_cleared_total、dream_points）；`StoryManager.apply_option_choice(..., narrative)` 支持选项 `set_flags`、`dream_points`（见 `story_boss_defeat.json` 示例）。
- 结局：`resolve_ending_id` → `true` / `bad` / `neutral`；最深层（`MAX_FLOOR`）终点传送区 **E** 进入 `GameState.ENDING`；死亡累计入 `narrative.deaths`。
- 存档：**v3** 含 `narrative`；与 F5/F9 全存档一致。全屏剧情 ESC/空格/回车/左键仍按原 Gal 逻辑。

## 八、表现（UI/立绘/特效/音画）

- [ ] 像素风、木质 UI、叙事 UI 特效、立绘、命中/升级特效、字体配色统一。
- [ ] 背景音乐与音效集成。

## 九、技术实现与性能

- [ ] 事件系统/分层/脏矩形/网格等（以开题为准，未实现项在《api》中标注）。
- [ ] 帧率显示、平衡与性能测试。

## 十、毕设与答辩交付

- [ ] 技术说明、演示录像脚本、回归与性能报告、答辩材料、AIGC 附录、可玩性测评、参考文献规范、导师对价值观/传统文化等要求。

---

**更新记录**

- 首次：建立清单；完成「一」目录/命名/根存档路径；完成「二」DFS、种子、3–8 普通敌数、楼层与终点传送门下楼。
- 续：完成「三」自机连发、暴击+元素、受击闪/击退、判定点与体碰、FSM+精英与 rush 全 AI；`combat.py` 与 `Config` 战斗常数；`pattern_json` 精英射手键回退。
- 再续：完成「四」四类物品+加权掉落、经验/升级/能力点与 Buff、DDA 与经验与掉落/库存倾向联动（`item.py` / `dda.py` / `Player` / `Game` / 存档与 HUD 简要字段）。
- 又续：完成「五」弹幕 JSON/池/阶段与轨迹；「六」DDA 房间结算与多指标；「七」`NarrativeWorld`、三结局、剧情选项写 flags、存档 v3；Boss 击败 JSON 增选项示例；F3 FPS。
