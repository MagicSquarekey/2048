# 2048 网页版（6×6 深空霓虹） / 2048 Web Edition

## 中文

原生 HTML/CSS/JavaScript 单文件实现的 6×6「爽快版」2048，无构建步骤、平时零外部依赖、无广告与道具内购门槛。

本地打开：直接双击 `web/index.html` 即可开始游戏（`file://` 下同样可玩；`localStorage` 不可用时自动回退到内存存档）。存档键保持为 `2048_web_v1`，旧存档中的历史广告统计字段会被忽略并在下次保存时自动清除。

本地服务器（可选）：

```bash
python -m http.server 8765 --directory web
```

然后访问 <http://localhost:8765/>。

### 核心规则

- 棋盘固定 **6×6**（36 个背景格），开局两个初始方块均为 `2`。
- 新刷方块按移动后当前棋盘真实最大方块升档（撤销降下大砖后立即降档）：
  - `<64` → `2`
  - `>=64` → `4`
  - `>=128` → `8`
  - `>=256` → `16`
  - `>=512` → `32`
  - `>=1024` → `64`（64 封顶）
- 三种模式：
  - **经典模式**：合成 `2048` 获胜（`win`）；若获胜后棋盘仍有合法移动（`canMove()`）可提供「继续游戏 / Keep Going」保持 `keepPlaying` 继续冲分（不删块、保留棋盘/分数/步数，不再重复触发胜利）；若胜利恰好满盘无合法移动则不提供继续。
  - **限时模式**：`60` 秒、目标 `500` 分；中途达到 500 分不提前结束，60 秒耗尽或棋盘死局时按 `score >= 500` 判胜/负；胜利即完成本局目标，结算页仅提供「再来一局 / 返回主菜单」，不提供胜利后继续。
  - **挑战模式**：`100` 步内合成目标 `128`。判定顺序为目标达成（且未继续游戏）优先 → `moves >= 100` 步数耗尽失败 → 棋盘死局（第 100 步合成 128 判胜）；胜利即完成本局目标，结算页仅提供「再来一局 / 返回主菜单」，不提供胜利后继续。

### 无限道具（免广告）

游戏页底部固定显示「撤销 ×∞ / 提示 ×∞ / 复活 ×∞」，不使用模拟广告，也没有「清理」道具：

- **撤销（无限、连续多步）**：`undoLeft = Infinity`。快照记录棋盘、分数、最大方块与步数，撤销同时恢复 `moves`（挑战模式撤销返还步数），但**不恢复剩余时间或已用时长**。仅在 `playing` 状态可撤销，栈空返回 `false`。
- **提示（无限）**：纯数值模拟四方向启发式评分，不修改 RNG、棋盘或分数。提示箭头尺寸跟随 `--cell` 缩放；在成功移动、撤销、重新开局、重置、复活/继续、离开游戏页时自动清除。
- **复活 / 继续游戏（无限次、免广告）**：
  - 经典胜利且当前仍有合法移动（`state.status === 'win' && state.mode === 'classic' && canMove()`）：按钮显示「继续游戏」（英文 `Keep Going`，不显示 `×∞`），不删块、保留棋盘/分数/步数并设 `keepPlaying = true`。挑战/限时胜利、以及经典胜利但棋盘已无合法移动时不显示该按钮，`revive()` 返回 `false` 且不改变 `win` 状态。
  - 失败结算（`game_over`）：按钮显示「复活 ×∞ / Revive ×∞」，移除当前最小的两个方块（若极端稀疏棋盘因此被清空则补刷两个 `2`），并按删块/补子后的当前盘面重算 `maxTile`（避免结算页最大方块虚报）。限时 `timeLeft <= 0` 补至 `10` 秒（死局提前失败且仍有剩余时间则保留原剩余时间）与挑战模式步数调整为 `min(moves, 90)`（提前死局且步数低于 90 时保持原步数）**只作用于失败复活**，不影响胜利分支。
  - 成功复活/继续会清空撤销历史作为撤销边界、取消未完成的结算页延迟跳转并回到游戏页；被守卫拒绝的失败调用（如挑战胜利点复活）不会清除仍在等待的合法 `endTimer`，正常 750ms 后仍会跳转结算页。`reviveUsed` 仅作标记，本局 `counted` 保持 `true` 不重复累加总局数，最高分与模式最佳成绩在后续正常结算时刷新。

### 视觉、响应式与零外部依赖

- 固定深空霓虹主题，标题 `2048 · 深空霓虹`；支持中英文切换与 `localStorage` 持久化（音效、音乐开关、语言、最高分、成就、模式统计）。
- 背景音乐默认不播放持续低频嗡鸣（`startMusic()` 保持关闭），`music_enabled` 设置开关与持久化保留；合成、移动等音效正常。
- `--cell` 通过 `ResizeObserver`、`window.resize` 与进入游戏页时读取 `.cells` 实际内宽计算，保证小屏/缩放时方块与背景格像素级对齐。
- 安全区采用 `max(env(safe-area-inset-*), --toy-sa-*)`（不相加，避免双倍留白），`body` padding、`.stage` flex、`.overlay` padding 与 `.toast-stack` 位置均适配刘海屏/容器安全区。
  - 容器 `safeArea` 各边数值限制在 `0~120px` 合理区间（非有限数或 `<= 0` 归零，超过 `120` 截断为 `120px`）。
  - 非法载荷（`null`、非对象、缺失 `safeArea` 或 `safeArea` 非对象）直接忽略并保留当前已生效安全区，不会把已有安全区清零；合法 `safeArea` 对象只给部分键时未给边按 `0` 处理。
  - 慢 `getContainerState` 初始快照带版本号（`toyPushVersion`）守卫：只要注册监听后收到过更新的 `onContainerChange` 推送，晚到的旧初始快照就会被丢弃，绝不覆盖新状态。
  - 安全区每次生效后自动重排 Toast；Toast 按所在区域的真实可用高度做预算裁剪（不超额强留首条），棋盘上方/侧栏/内嵌兜底分支均避开顶部 HUD、分数框、`#mode-chip`、底部道具栏并保持在视口内；有任何弹窗遮罩（暂停框、重置确认框等）打开时 Toast 整体隐藏，关闭后立即恢复显示并重新布局。
- 跨页状态收口：仅在 `page === 'game'` 且 `status === 'playing'` 时累计用时/扣限时时间；切到非 game 页会取消未完成的 `endTimer` 延迟跳转，延迟回调也仅在当前仍处 game 页时才自动跳结算页；非 game 页不残留暂停弹窗。
- 容器适配按需加载：
  - 页面加载时若已有 `window.toy`，直接幂等绑定 `onContainerChange` 与 `getContainerState`（各恰好一次），**不会请求任何外部脚本**。
  - 仅在 `http(s)` 且 hostname 严格等于 `bilibili.com` 或以 `.bilibili.com` 结尾且 `window.toy` 不存在时，才动态插入 `https://s1.hdslb.com/bfs/seed/toy/app/sdk/toy-sdk.js`（加载失败静默容错）；形近域名如 `evilbilibili.com`、`notbilibili.com`、`bilibili.com.evil.com` 均不匹配。
  - `file://`、`127.0.0.1`、`localhost`（含端口）、GitHub Pages 等非容器环境完全不注入 SDK。

部署到 GitHub Pages：仓库包含 `.github/workflows/pages.yml`，推送到 `main` 后可自动发布 `web/`（首次需在 Settings → Pages 将 Source 设为 GitHub Actions），也可手动选择 `main` 分支 `/web` 目录作为发布源。

### 测试

需要本机 Python + Playwright + Chromium：

```bash
RUN_WEB_TESTS=1 python -m pytest tests/web -q -p no:cacheprovider
```

测试覆盖 6×6 合成与边界、无限撤销/提示/复活、三模式胜负与第 100 步优先级、升档与撤销降档、存档持久化与容错、零外部请求（`server_url` 与 `file://`）、容器安全区与条件 SDK 加载（全程 route 拦截零外网）、多视口中英文无溢出布局以及截图输出（`tests/screenshots/web_*.png`，含 `web_hint_desktop.png`）。

## English

A single-file 6×6 "Smooth Edition" 2048 built with native HTML/CSS/JavaScript. No build step, zero external dependencies in everyday use, no ads, and no consumable prop limits.

Open locally: double-click `web/index.html` (works over `file://` with in-memory fallback when `localStorage` is unavailable). Local server (optional):

```bash
python -m http.server 8765 --directory web
```

Then open <http://localhost:8765/>.

### Gameplay & Unlimited Props

- Fixed **6×6** board, two starting `2` tiles, and spawn tiers driven by the current board maximum: `<64→2`, `>=64→4`, `>=128→8`, `>=256→16`, `>=512→32`, `>=1024→64` (capped at 64).
- **Classic**: merge `2048` to win. Keep Going (`keepPlaying`) is offered only when `canMove()` is still true after the win; it removes no tiles, preserves board/score/moves, and never re-triggers the 2048 win. A classic win on an already dead board offers no Keep Going.
- **Timed**: 60 seconds, target score 500; reaching 500 mid-run does not end the game early. Win/loss is decided when time runs out or the board is dead. Winning completes the run: the result card shows only Play Again / Main Menu (no Keep Going).
- **Challenge**: reach `128` within `100` moves. Target check comes before the move limit, so merging 128 on move 100 wins. Winning completes the run and likewise offers only Play Again / Main Menu.
- **Undo (×∞)**: unlimited consecutive steps restoring board, score, max tile, and `moves` (never rewinding the timer). Only allowed while `playing`.
- **Hint (×∞)**: non-mutating heuristic arrow that scales with `--cell` and clears on move, undo, restart, reset, revive, or leaving the game page.
- **Revive / Keep Going (×∞, no ads)**: on a classic non-dead win, Keep Going preserves the board/moves and sets `keepPlaying = true`; on a loss (`game_over`) only, Revive removes the two smallest tiles (refilling two `2`s if that would empty a nearly empty board and recomputing `maxTile` from the actual board afterwards), restores timed `timeLeft` to 10s only when it is already `<= 0` (otherwise keeps remaining time), and caps challenge `moves` at `min(moves, 90)`. The timed/challenge compensation never applies to win branches. Revive clears undo history as a boundary, cancels pending result navigation only after guards pass (a rejected `revive()` never cancels a legitimate pending result timer), and never double-counts total games.

### Offline & Container Safety

The page is self-contained on `file://`, localhost, and GitHub Pages. Bilibili container integration binds an already-present `window.toy` directly (exactly once, zero script requests). It only injects `https://s1.hdslb.com/bfs/seed/toy/app/sdk/toy-sdk.js` dynamically when `location.hostname` is exactly `bilibili.com` or ends with `.bilibili.com` over HTTP(S) and `window.toy` is absent; lookalike domains (`evilbilibili.com`, `bilibili.com.evil.com`, etc.) never inject. Safe-area insets combine system `env(safe-area-inset-*)` and container values with `max()` (never summed) so there is no double padding. Container `safeArea` values are clamped to `0~120px`, malformed payloads (`null` / non-object / missing `safeArea` object) are ignored without resetting active insets, and a slow `getContainerState` snapshot cannot overwrite newer `onContainerChange` pushes (`toyPushVersion` guard). Safe-area changes immediately re-layout toasts, which respect per-branch height budgets and hide whenever any modal overlay is open.

Timers and pending end-of-game navigation only run while on the game page: switching to settings/menu cancels pending `endTimer` jumps, `tick` only drains timed `timeLeft` when `state.page === 'game'`, and the pause dialog never leaks onto non-game pages.

Run the Playwright suite with:

```bash
RUN_WEB_TESTS=1 python -m pytest tests/web -q -p no:cacheprovider
```
