# 2048 休闲游戏

> 一款采用「深空霓虹」暗色主题的 6×6 爽快版 2048 数字合成游戏，提供 Windows 桌面版（Python + Pygame）与免构建网页版（原生 HTML/CSS/JS），两端规则一致、无广告。

**当前版本: [v0.0.1](https://github.com/MagicSquarekey/2048/releases/tag/v0.0.1)** · [English](README.en.md) · [日本語](README.ja.md) · [繁體中文](README.zh-TW.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [Italiano](README.it.md) · [Nederlands](README.nl.md) · [Türkçe](README.tr.md) · [Tiếng Việt](README.vi.md) · [ภาษาไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [हिन्दी](README.hi.md) · [العربية](README.ar.md)

---

## 📖 语言

| 语言 | 文档 |
|---|---|
| 简体中文 (当前) | [README.md](README.md) |
| English | [README.en.md](README.en.md) |
| 日本語 | [README.ja.md](README.ja.md) |
| 繁體中文 | [README.zh-TW.md](README.zh-TW.md) |
| 한국어 | [README.ko.md](README.ko.md) |
| Français | [README.fr.md](README.fr.md) |
| Deutsch | [README.de.md](README.de.md) |
| Español | [README.es.md](README.es.md) |
| Português | [README.pt.md](README.pt.md) |
| Русский | [README.ru.md](README.ru.md) |
| Italiano | [README.it.md](README.it.md) |
| Nederlands | [README.nl.md](README.nl.md) |
| Türkçe | [README.tr.md](README.tr.md) |
| Tiếng Việt | [README.vi.md](README.vi.md) |
| ภาษาไทย | [README.th.md](README.th.md) |
| Bahasa Indonesia | [README.id.md](README.id.md) |
| हिन्दी | [README.hi.md](README.hi.md) |
| العربية | [README.ar.md](README.ar.md) |

---

## ✨ 亮点特性

- 🎨 **深空霓虹主题**：深靛蓝渐变背景 + 动态漂移光斑 + 玻璃拟态卡片；方块自带渐变、轮辋光与顶部光泽，128 以上方块带霓虹辉光
- 🚀 **6×6 爽快版规则**：桌面与网页统一 6×6 棋盘，新刷方块随盘面最大方块自动升档（最高刷 64）；三模式节奏更快、上限更高
- 🧰 **无限道具免广告**：撤销 / 提示 / 复活全部 `×∞` 无限次，无每日次数限制、无冷却、无任何模拟广告，也无「年度礼物」等活动内容
- ⚡ **丝滑操作**：输入队列 + 按住连滑（约每秒 7 步）+ 帧率无关动画，快速连击不丢步（桌面版）
- 💥 **动效特效**：合并粒子爆发、大方块合成震屏、胜利彩带、结束过渡动画、页面淡入淡出
- 🌍 **双语界面**：游戏内一键切换中 / 英文

## 🎮 游戏玩法

桌面版与网页版统一采用 **6×6 棋盘**（36 格），开局随机位置生成两个 `2` 方块，每次有效移动后补刷一个新方块。

| 模式 | 规则与胜负判定 |
|------|------|
| **经典模式** | 不限时间，合成 **2048** 获胜；若胜利时棋盘仍有合法移动，可点「继续游戏」（`keepPlaying`）继续挑战最高分（不重复弹 2048 胜利）；若已满盘无路可走或不愿继续则结束本局 |
| **限时模式** | **60 秒**冲击 **500 分**；中途达到 500 分**不提前结束**，倒计时耗尽或棋盘死局时按分数是否达到 500 判定胜负（`score >= 500` 判胜，否则判负） |
| **挑战模式** | **100 步**内合成目标方块 **128**（顶栏胶囊显示「挑战模式 · 目标 128 · 剩余 N 步」）；目标达成优先于步数耗尽判定——第 100 步恰好合成 128 判胜，步数耗尽未达成或棋盘死局判负 |

**操作方式（桌面版）**：

- **移动**：方向键 / WASD / 鼠标滑动
- **`H`**：提示（棋盘中心弹出发光方向箭头徽章 + 方向提示胶囊）
- **`Z` 或 `U`**：撤销上一步
- **`R`**：复活 / 经典胜利继续（失败结束过渡 1.1 秒遮罩期间与结算页可用，经典胜利可继续时也可用；游戏进行中按 `R` 会提示「结束或获胜后可复活继续」）
- **`ESC`**：暂停 / 恢复（其他非菜单页面返回主菜单，主菜单退出游戏；主界面提示栏文案为「方向键/WASD/滑动操作 · H 提示 · Z 撤销 · ESC 暂停」）

**操作方式（网页版）**：方向键 / WASD / 触屏或鼠标滑动移动，`ESC` 暂停 / 恢复；道具点击底部按钮使用（网页版未绑定 `H/Z/R` 快捷键）。

**新刷方块升档规则**（两端一致）：按当前盘面真实最大方块决定新刷方块档位（数值固定按档位生成、位置随机；撤销或复活移除大砖使盘面最大方块回落后会立即降档）：

| 当前盘面最大方块 | `<64` | `64 ~ 127` | `128 ~ 255` | `256 ~ 511` | `512 ~ 1023` | `≥1024` |
|---|---|---|---|---|---|---|
| **新刷方块数值** | `2` | `4` | `8` | `16` | `32` | `64`（封顶） |

> 开局两块均为 `2`；升档上限为 `64`（即使合成 1024 及以上，新砖最高也只刷 `64`）。

## 🧰 道具系统

桌面版与网页版道具栏均为 **撤销 ×∞ / 提示 ×∞ / 复活 ×∞**，全部无限次、免广告，无每日次数限制、无冷却、无模拟广告弹窗；旧「清理」道具已替换为「提示」。

- **撤销 `×∞`**：多步历史快照栈连续回退，恢复棋盘、分数、当局最大方块与已走步数（挑战模式步数随之返还）；**限时模式剩余时间不回拨**。仅在游戏进行中可撤销（历史栈为空时按钮置灰）；无效方向不占用撤销记录；复活会清空撤销历史作为撤销边界。
- **提示 `×∞`**（替代旧「清理」）：纯启发式算法模拟四个方向的合并结果（综合空格数、最大方块角落位置、相邻对子、合并收益与平滑度评分），推荐最佳滑动方向，**不改动棋盘、分数或随机数**。桌面版在棋盘中心弹出发光方向箭头徽章并配方向提示胶囊（快捷键 `H`）；网页版在棋盘中心显示金色方向箭头徽章并弹出 Toast。成功移动、撤销、重开、复活、结束或离开游戏页面后旧提示自动收起（桌面约 2.2 秒、网页约 1.8 秒超时亦自动消失）；仅在游戏进行中可用。
- **复活 `×∞`**：免模拟广告、无每日次数限制、无冷却。
  - **可用时机**：失败结束后可无限复活；「继续游戏」只在**经典模式胜利且棋盘仍有合法移动**时提供——游戏进行中两端的「复活 ×∞」按钮均置灰不可点击。桌面在失败结束过渡的 **1.1 秒**遮罩期间按钮即点亮、绘制于遮罩之上，可直接点击或按 `R` 立即复活；结算页也可点击按钮或按 `R`（网页对应结算页跳转前的短暂延迟窗口同理）。
  - **胜利后继续（仅经典且仍可移动）**：满足条件时结算页按钮显示「继续游戏」（不带 `×∞`），点击直接进入继续挑战，**不删除任何方块**（`keepPlaying = true`）；若经典胜利恰好满盘无路可走则不提供继续。**限时/挑战胜利属于完成本局目标**，结算页只提供「再来一局 / 返回主菜单」，不提供胜利后继续，避免加时循环或突破 100 步规则。
  - **失败后复活**：移除当前两个最小方块继续本局（在极端稀疏棋盘删块后被清空时两端都会补刷两个 `2` 保底，并按当前盘面重算最大方块值，杜绝结算统计虚高）。
    - **限时模式**：若时间已耗尽则补至 **10 秒**；若提前死局且仍有剩余时间则保留原剩余时间。
    - **挑战模式**：已走步数回收到 `min(已走步数, 步数上限 - 10)`——100 步上限下耗尽步数复活后剩余 **10 步**（已走 90 步）；若提前死局时已走步数少于 90 步则保持原步数。
  - **边界与统计**：复活清空撤销历史（不能跨复活撤销）；本局已计入总局数后，复活后再次结束不会重复累计总局数。

## 🏆 其他功能

- **成就系统（9 项成就）**：5 项合成里程碑（首次合成 128 / 256 / 512 / 1024 / 2048）+ 3 项累计局数里程碑（累计 10 / 50 / 100 局）+ 1 项得分成就（单局得分达 10000）；成就页 **9 项完整显示**
- 最高分 / 总局数统计（网页版另存分模式局数与最佳分）
- 结算页新纪录徽章 + 得分滚动动画
- **音效与音乐**：已去除低频背景嗡鸣——桌面原本就无背景音文件（音乐开关仅保留设置状态），网页 `startMusic()` 停用持续背景音但保留 `music_enabled` 设置持久化；移动 / 合并 / 获胜 / 结束 / 道具 / 成就音效正常，桌面新增成就解锁提示（Toast + 音效）与胜利音效

---

## 🌐 网页版（Web Version）

网页版是独立于桌面 Pygame 版的单文件网页实现（本节特性均指网页版，非桌面特性）：

- **单文件双击即玩**：`web/index.html` 使用原生 HTML/CSS/JavaScript 实现，无需构建、零 Python 依赖，直接双击通过 `file://` 即可离线游玩；也可运行 `python -m http.server 8765 --directory web` 后访问 `http://localhost:8765/`。页面标题为 **「2048 · 深空霓虹」**，主菜单带「6×6 · 爽快版」徽章，无任何「年度礼物」/ 活动标签，无模拟广告。
- **规则与桌面一致**：6×6 棋盘、三模式（经典 2048 / 限时 60 秒 500 分 / 挑战 100 步 128）、新砖升档表、`×∞` 撤销 / 提示 / 复活以及 9 项成就均与桌面版一致；支持中英文界面一键切换；自适应桌面与手机屏幕尺寸。
- **普通环境零外部请求**：在 `file://`、`localhost` / `127.0.0.1`、GitHub Pages 等非容器环境下**零外部网络请求**，不加载任何外部字体、图片或脚本（图标为内联 SVG），完全离线可玩。
- **本地存档**：通过浏览器 `localStorage`（键名 `2048_web_v1`）保存最高分、总局数、历史最大方块、分模式统计、成就与设置（音效开关、音乐开关、语言）；**不保存中途棋盘现场**，刷新页面会回到主菜单。`localStorage` 不可用（如部分隐私模式）时自动回退到内存存档。
- **B站 Toy 容器安全区适配（仅容器内按需生效）**：
  - 若页面已预注入 `window.toy`：直接幂等绑定 `onContainerChange` 与 `getContainerState` 读取容器状态，**不会请求任何外部脚本**。
  - 若页面运行于 `http(s)` 且域名为 `bilibili.com` 或 `*.bilibili.com` 且尚无 `window.toy`：才动态加载官方 `https://s1.hdslb.com/bfs/seed/toy/app/sdk/toy-sdk.js`（加载失败静默容错，仅在容器内生效）。
  - 安全区样式取 `max(env(safe-area-inset-*), var(--toy-sa-*))`（两者取最大值而非相加），同时兼容普通手机刘海屏与容器安全区且不会双倍留白。
- **GitHub Pages 自动部署**：仓库内 `.github/workflows/pages.yml` 负责自动发布 `web/` 目录——推送 `main` 分支且改动涉及 `web/**` 或 `.github/workflows/pages.yml` 时触发，也支持 `workflow_dispatch` 手动触发；首次需在 GitHub 仓库 **Settings → Pages** 将 Source（Build and deployment → Source）设为 **GitHub Actions**。GitHub Pages 域名非 `bilibili.com`，不会加载 Toy SDK，保持零外部请求。

更多网页版细节与测试说明见 [web/README.md](web/README.md)。

---

## 🖥️ 运行环境

**桌面版（Pygame）**：
- Windows 10 / 11
- Python 3.10+
- Pygame 2.6.1、NumPy（用于程序化音效合成，完整依赖见 `requirements.txt`）

**网页版（Web）**：
- 任意现代浏览器（Chrome / Edge / Firefox / Safari 等），无需安装 Python 或任何第三方库

## 🚀 快速开始

### 网页版：直接打开（零 Python 依赖）

无需安装任何依赖，直接用浏览器双击打开 `web/index.html` 即可游玩（支持 `file://` 离线运行）。也可选用本地静态服务器：

```bash
python -m http.server 8765 --directory web
# 然后在浏览器访问 http://localhost:8765/
```

### 桌面版

#### 1. 安装依赖

```bash
pip install -r requirements.txt
```

#### 2. 运行游戏

```bash
python src/main.py
```

#### 3. 打包为 EXE

```bash
# 一键打包（推荐）
python scripts/build_auto.py

# 交互式打包
python scripts/build.py
```

打包完成后，可执行文件位于 `dist/2048/2048.exe`，双击即玩，无需安装 Python 或任何依赖。详见 [scripts/README.md](scripts/README.md)。

---

## 📁 项目结构

```
2048/
├── src/                    # 桌面版源代码
│   ├── main.py             # 入口文件
│   ├── config.py           # 全局配置（6×6 棋盘 / 模式 / 主题 / 动画 / 输入）
│   ├── i18n.py             # 多语言（中英）
│   ├── data_paths.py       # 数据目录重定向（测试存档隔离）
│   ├── utils.py            # 绘图助手、缓存、动画曲线
│   ├── models/             # 数据模型（棋盘 / 状态 / 存档 / 成就）
│   └── views/              # 视图层
│       ├── ui_components.py  # UI 组件（按钮 / 分数卡 / 开关 / 弹窗）
│       ├── board_view.py     # 棋盘渲染与动画
│       ├── effects.py        # 粒子系统与震屏
│       ├── sound_manager.py  # 音效管理（numpy 合成音效）
│       └── pages/            # 各页面（菜单 / 游戏 / 结算 / 设置 / 成就 / 暂停 / 登录）
├── web/                    # 网页版（原生 HTML/CSS/JS 单文件实现，无需构建）
│   ├── index.html          # 网页版入口（6×6 深空霓虹，双击即玩）
│   └── README.md           # 网页版玩法、适配与测试说明
├── tests/                  # 测试（单元测试 + 桌面 E2E 仿真 + 网页 Playwright 测试）
│   ├── test_smooth_6x6_mode.py  # 6×6 爽快版与无限道具规则测试
│   ├── e2e_user_simulation.py   # 13 场景桌面全流程仿真脚本
│   ├── test_full_flow.py       # 独立全流程测试脚本
│   └── web/                # 网页版 Playwright 测试（默认 skip，需 RUN_WEB_TESTS=1 开启）
├── .github/workflows/      # CI / 工作流（含 pages.yml 网页版 Pages 自动部署）
├── scripts/                # 构建与打包脚本
├── docs/                   # 文档
├── private/                # 私有文件
├── dist/                   # 打包输出（.gitignore）
├── build/                  # 构建临时文件（.gitignore）
└── requirements.txt        # 桌面版运行与打包依赖列表
```

## 🔧 开发指南

### 运行测试

```bash
# 1. 运行桌面测试（网页 Playwright 测试默认 skip，不会在本命令中执行）
python -m pytest tests/

# 2. 可选：运行网页版 Playwright 测试（需先安装可选测试依赖）
pip install pytest playwright
python -m playwright install chromium
RUN_WEB_TESTS=1 python -m pytest tests/web/

# 3. 真实用户全流程模拟（13 场景桌面全流程仿真）
python tests/e2e_user_simulation.py

# 4. 独立全流程测试脚本
python tests/test_full_flow.py

# 页面截图（UI 验收）
python tests/capture_ui_review.py
```

- **桌面测试与网页测试默认隔离**：`python -m pytest tests/` 运行桌面测试；`tests/web/` 中的 Playwright 用例在未设置 `RUN_WEB_TESTS=1` 时通过 `skipif` 自动跳过（未安装 `playwright` 包时也会由 `pytest.importorskip` 自动跳过）。只有显式设置 `RUN_WEB_TESTS=1` 并安装 Playwright + Chromium 后才会真正启动无头浏览器执行。Windows PowerShell 下开启方式为 `$env:RUN_WEB_TESTS=1; python -m pytest tests/web/`。
- **测试存档隔离**：`tests/conftest.py`、`tests/e2e_user_simulation.py`、`tests/test_full_flow.py` 均通过 `src.data_paths.redirect_data_dir()` 将数据目录重定向到系统临时目录（如 `tempfile.mkdtemp(...)`），测试过程**不会污染玩家的真实存档**。

测试覆盖：6×6 棋盘算法与升档刷砖、游戏状态、三种模式全生命周期与胜负优先级（经典 `keepPlaying`、限时 60s/500 分、挑战第 100 步判胜）、无限撤销 / 提示 / 复活及边界、快捷键（`H/Z/U/R/ESC`）、暂停 / 重开、输入队列连击、9 项成就与设置、存档持久化与隔离、60FPS 性能预算，以及网页版零外部请求、容器安全区适配与多视口布局等。

### 代码规范

- **文件 / 函数命名**：`lower_snake_case` · **类名**：`PascalCase` · **缩进**：4 空格 · **行宽**：最大 120 字符
- **Git 提交**：`<type>(<scope>): <subject>`，type 取 `feat / fix / docs / style / refactor / test / chore`

---

## 📜 许可证

[MIT License](LICENSE) © 2026 MagicSquarekey

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📞 联系方式

如有问题，请通过 [GitHub Issues](https://github.com/MagicSquarekey/2048/issues) 联系。
