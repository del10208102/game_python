# 梦境界：意识与无意识的交界

基于 Python 与 Pygame 的 2D Roguelike 弹幕射击类毕业设计项目。

## 环境要求

- **Python** 3.11 或更高（与开题说明一致）
- **Pygame** 2.5.0 或更高（见 `requirements.txt`）

## 运行方式

在项目根目录 `game_python` 下执行：

```bash
pip install -r requirements.txt
python main.py
```

## 目录说明（对齐开题 2.2.3）

| 路径 | 说明 |
|------|------|
| `main.py` | 程序入口 |
| `src/` | 游戏逻辑与系统 |
| `assets/images/` | 角色、子弹、Boss 等图像（误删后请补全） |
| `assets/sounds/`、`assets/audio/` | 音效；若未使用 `sounds`，会尝试 `audio` |
| `assets/fonts/` | 可选字体文件 |
| `assets/data/` | 与资源相关的 JSON/配置（可选分层） |
| `assets/story/` | 剧情 JSON |
| `saves/` | **根目录存档**（`game_slot_*.json` 等，与 `Config.SAVE_DIR_ROOT` 一致） |
| `docs/` | `design.md`（设计）、`api.md`（模块说明） |
| `TASKS.md` | 与周报/开题对齐的任务进度 |

## 产品名称

- 开题/论文主标题：《梦境界：意识与无意识的交界》
- 窗口标题由 `Config.GAME_TITLE` 提供，应与论文表述一致
