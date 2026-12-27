# 2048 休閒遊戲

> 一款採用「深空霓虹」暗色主題的 6×6 爽快版 2048 數字合成遊戲，同時提供 Windows 桌面版（Python + Pygame）與免建置網頁版（原生 HTML/CSS/JS），兩端規則一致、無廣告。

**目前版本: [v0.0.1](https://github.com/MagicSquarekey/2048/releases/tag/v0.0.1)** · [简体中文](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [Italiano](README.it.md) · [Nederlands](README.nl.md) · [Türkçe](README.tr.md) · [Tiếng Việt](README.vi.md) · [ภาษาไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [हिन्दी](README.hi.md) · [العربية](README.ar.md)

---

## 📖 語言

| 語言 | 文件 |
|---|---|
| 简体中文 | [README.md](README.md) |
| English | [README.en.md](README.en.md) |
| 日本語 | [README.ja.md](README.ja.md) |
| 繁體中文 (目前) | [README.zh-TW.md](README.zh-TW.md) |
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

## ✨ 亮點特性

- 🎨 **深空霓虹主題**：深靛藍漸層背景 + 動態漂移光斑 + 玻璃擬態卡片；方塊自帶漸層、輪輞光與頂部光澤，128 以上方塊帶霓虹輝光
- 🚀 **6×6 爽快版規則**：桌面與網頁統一 6×6 棋盤，新刷方塊隨場上最大方塊自動升檔（最高刷 64）；三種模式節奏更快、上限更高
- 🧰 **無限道具免廣告**：撤銷 / 提示 / 復活全部 `×∞` 無限次，無每日次數限制、無冷卻、無任何模擬廣告，也無「年度禮物」等活動內容
- ⚡ **絲滑操作**：輸入佇列 + 按住連滑（約每秒 7 步）+ 幀率無關動畫，快速連擊不丟步（桌面版）
- 💥 **動態特效**：合併粒子爆發、大方塊合成震屏、勝利彩帶、結束過場動畫、頁面淡入淡出
- 🌍 **雙語介面**：遊戲內一鍵切換中 / 英文

## 🎮 遊戲玩法

桌面版與網頁版統一採用 **6×6 棋盤**（36 格），開局在隨機位置生成兩個 `2` 方塊，每次有效滑動後補刷一個新方塊。

| 模式 | 規則與勝負判定 |
|------|------|
| **經典模式** | 不限時間，合成 **2048** 獲勝；若獲勝時棋盤仍有合法移動，可點「繼續遊戲」（`keepPlaying`）繼續挑戰最高分（不重複彈出 2048 勝利）；若已滿盤無路可走或不繼續則結束本局 |
| **限時模式** | **60 秒**衝擊 **500 分**；中途達到 500 分**不提前結束**，倒數耗盡或棋盤死局時按分數是否達到 500 判定勝負（`score >= 500` 判勝，否則判負） |
| **挑戰模式** | **100 步**內合成目標方塊 **128**（頂欄膠囊顯示「挑戰模式 · 目標 128 · 剩餘 N 步」）；目標達成優先於步數耗盡判定——第 100 步恰好合成 128 判勝，步數耗盡未達成或棋盤死局判負 |

**操作方式（桌面版）**：

- **移動**：方向鍵 / WASD / 滑鼠滑動
- **`H`**：提示（棋盤中心彈出發光方向箭頭徽章 + 方向提示膠囊）
- **`Z` 或 `U`**：撤銷上一步
- **`R`**：復活 / 經典勝利繼續（失敗結束過場 1.1 秒遮罩期間與結算頁可用，經典勝利可繼續時亦可用；遊戲進行中按 `R` 會提示「結束或獲勝後可復活繼續」）
- **`ESC`**：暫停 / 繼續（其他非選單頁面返回主選單，主選單離開遊戲；主介面提示列文案為「方向鍵/WASD/滑動操作 · H 提示 · Z 撤銷 · ESC 暫停」）

**操作方式（網頁版）**：方向鍵 / WASD / 觸控或滑鼠滑動移動，`ESC` 暫停 / 繼續；道具點擊底部按鈕使用（網頁版未綁定 `H/Z/R` 快捷鍵）。

**新刷方塊升檔規則**（兩端一致）：按目前棋盤上真實的最大方塊決定新刷方塊檔位（數值依檔位固定生成、位置隨機；撤銷或復活移除大方塊使最大方塊回落後會立即降檔）：

| 目前棋盤最大方塊 | `<64` | `64 ~ 127` | `128 ~ 255` | `256 ~ 511` | `512 ~ 1023` | `≥1024` |
|---|---|---|---|---|---|---|
| **新刷方塊數值** | `2` | `4` | `8` | `16` | `32` | `64`（上限） |

> 開局兩塊均為 `2`；升檔上限為 `64`（即使合成 1024 及以上，新磚最高也只刷 `64`）。

## 🧰 道具系統

桌面版與網頁版道具列均為 **撤銷 ×∞ / 提示 ×∞ / 復活 ×∞**，全部無限次、免廣告，無每日次數限制、無冷卻、無模擬廣告彈窗；舊「清理」道具已替換為「提示」。

- **撤銷 `×∞`**：多步歷史快照堆疊連續回退，恢復棋盤、分數、當局最大方塊與已走步數（挑戰模式步數隨之返還）；**限時模式剩餘時間不回撥**。僅在遊戲進行中可撤銷（歷史為空時按鈕變灰不可點）；無效方向不佔用撤銷記錄；復活會清空撤銷歷史作為撤銷邊界。
- **提示 `×∞`**（取代舊「清理」）：純啟發式演算法模擬四個方向的合併結果（綜合空格數、最大方塊角落位置、相鄰對子、合併收益與平滑度評分），推薦最佳滑動方向，**不更動棋盤、分數或隨機數**。桌面版在棋盤中心彈出發光方向箭頭徽章並配方向提示膠囊（快捷鍵 `H`）；網頁版在棋盤中心顯示金色方向箭頭徽章並彈出 Toast。成功移動、撤銷、重新開始、復活、結束或離開遊戲頁面後舊提示自動收起（桌面約 2.2 秒、網頁約 1.8 秒逾時亦自動消失）；僅在遊戲進行中可用。
- **復活 `×∞`**：免模擬廣告、無每日次數限制、無冷卻。
  - **可用時機**：失敗結束後可無限復活；「繼續遊戲」只在**經典模式獲勝且棋盤仍有合法移動**時提供——遊戲進行中兩端的「復活 ×∞」按鈕均變灰不可點擊。桌面在失敗結束過場的 **1.1 秒**遮罩期間按鈕即亮起、顯示於遮罩之上，可直接點擊或按 `R` 立即復活；結算頁也可點擊按鈕或按 `R`（網頁對應跳轉結算頁前的短暫延遲窗口同理）。
  - **勝利後繼續（僅經典且仍可移動）**：符合條件時結算頁按鈕顯示「繼續遊戲」（不帶 `×∞`），點擊直接進入繼續挑戰，**不刪除任何方塊**（`keepPlaying = true`）；若經典獲勝恰好滿盤無路可走則不提供繼續。**限時/挑戰勝利屬於完成本局目標**，結算頁只提供「再來一局 / 返回主選單」，不提供勝利後繼續，避免加時循環或突破 100 步規則。
  - **失敗後復活**：移除目前兩個最小方塊繼續本局（在極端稀疏棋盤刪塊後被清空時兩端都會補刷兩個 `2` 保底，並按目前棋盤重算最大方塊值，避免結算統計虛高）。
    - **限時模式**：若時間已耗盡則補至 **10 秒**；若提前死局且仍有剩餘時間則保留原剩餘時間。
    - **挑戰模式**：已走步數回收至 `min(已走步數, 步數上限 - 10)`——100 步上限下耗盡步數復活後剩餘 **10 步**（已走 90 步）；若提前死局時已走步數少於 90 步則保持原步數。
  - **邊界與統計**：復活清空撤銷歷史（不能跨復活撤銷）；本局已計入總局數後，復活後再次結束不會重複累計總局數。

## 🏆 其他功能

- **成就系統（9 項成就）**：5 項合成里程碑（首次合成 128 / 256 / 512 / 1024 / 2048）+ 3 項累計局數里程碑（累計 10 / 50 / 100 局）+ 1 項得分成就（單局得分達 10000）；成就頁 **9 項完整顯示**
- 最高分 / 總局數統計（網頁版另存各模式局數與最佳分）
- 結算頁新紀錄徽章 + 得分滾動動畫
- **音效與音樂**：已去除低頻背景嗡鳴——桌面原本就無背景音檔（音樂開關僅保留設定狀態），網頁 `startMusic()` 停用持續背景音但保留 `music_enabled` 設定持久化；移動 / 合併 / 獲勝 / 結束 / 道具 / 成就音效正常，桌面新增成就解鎖提示（Toast + 音效）與勝利音效

---

## 🌐 網頁版（Web 版）

網頁版是獨立於桌面 Pygame 版的單檔網頁實作（本節特性均指網頁版，非桌面特性）：

- **單檔點兩下即玩**：`web/index.html` 使用原生 HTML/CSS/JavaScript 實作，無需建置、零 Python 相依套件，直接點兩下透過 `file://` 即可離線遊玩；也可執行 `python -m http.server 8765 --directory web` 後開啟 `http://localhost:8765/`。頁面標題為 **「2048 · 深空霓虹」**，主選單帶「6×6 · 爽快版」徽章，無任何「年度禮物」/ 活動標籤，無模擬廣告。
- **規則與桌面一致**：6×6 棋盤、三種模式（經典 2048 / 限時 60 秒 500 分 / 挑戰 100 步 128）、新磚升檔表、`×∞` 撤銷 / 提示 / 復活以及 9 項成就均與桌面版一致；支援中 / 英文介面一鍵切換，並自適應桌面與手機螢幕尺寸。
- **一般環境零外部請求**：在 `file://`、`localhost` / `127.0.0.1`、GitHub Pages 等非容器環境下**零外部網路請求**，不載入任何外部字型、圖片或腳本（圖示為內嵌 SVG），完全離線可玩。
- **本地存檔**：透過瀏覽器 `localStorage`（鍵名 `2048_web_v1`）保存最高分、總局數、歷史最大方塊、各模式統計、成就與設定（音效開關、音樂開關、語言）；**不保存中途棋盤現場**，重新整理頁面會回到主選單。`localStorage` 不可用（如部分隱私模式）時自動退回記憶體存檔。
- **B站 Toy 容器安全區適配（僅容器內按需生效）**：
  - 若頁面已預先注入 `window.toy`：直接冪等綁定 `onContainerChange` 與 `getContainerState` 讀取容器狀態，**不會請求任何外部腳本**。
  - 若頁面運行於 `http(s)` 且網域為 `bilibili.com` 或 `*.bilibili.com` 且尚未有 `window.toy`：才動態載入官方 `https://s1.hdslb.com/bfs/seed/toy/app/sdk/toy-sdk.js`（載入失敗靜默容錯，僅在容器內生效）。
  - 安全區樣式取 `max(env(safe-area-inset-*), var(--toy-sa-*))`（兩者取最大值而非相加），同時相容一般手機瀏海螢幕與容器安全區且不會產生雙倍留白。
- **GitHub Pages 自動部署**：倉庫內 `.github/workflows/pages.yml` 負責自動發布 `web/` 目錄——推送 `main` 分支且變更涉及 `web/**` 或 `.github/workflows/pages.yml` 時觸發，也支援 `workflow_dispatch` 手動觸發；首次需在 GitHub 倉庫 **Settings → Pages** 將 Source（Build and deployment → Source）設為 **GitHub Actions**。GitHub Pages 網域非 `bilibili.com`，不會載入 Toy SDK，保持零外部請求。

更多網頁版細節與測試說明見 [web/README.md](web/README.md)。

---

## 🖥️ 執行環境

**桌面版（Pygame）**：
- Windows 10 / 11
- Python 3.10+
- Pygame 2.6.1、NumPy（用於程式化音效合成，完整相依套件見 `requirements.txt`）

**網頁版（Web）**：
- 任何現代瀏覽器（Chrome / Edge / Firefox / Safari 等），無需安裝 Python 或任何第三方套件

## 🚀 快速開始

### 網頁版：直接開啟（零 Python 相依套件）

無需安裝任何相依套件，直接用瀏覽器點兩下開啟 `web/index.html` 即可遊玩（支援 `file://` 離線運行）。也可選用本地靜態伺服器：

```bash
python -m http.server 8765 --directory web
# 然後在瀏覽器開啟 http://localhost:8765/
```

### 桌面版

#### 1. 安裝相依套件

```bash
pip install -r requirements.txt
```

#### 2. 執行遊戲

```bash
python src/main.py
```

#### 3. 打包為 EXE

```bash
# 一鍵打包（推薦）
python scripts/build_auto.py

# 互動式打包
python scripts/build.py
```

打包完成後，可執行檔位於 `dist/2048/2048.exe`，點兩下即玩，無需安裝 Python 或任何相依套件。詳見 [scripts/README.md](scripts/README.md)。

---

## 📁 專案結構

```
2048/
├── src/                    # 桌面版原始碼
│   ├── main.py             # 進入點
│   ├── config.py           # 全域設定（6×6 棋盤 / 模式 / 主題 / 動畫 / 輸入）
│   ├── i18n.py             # 多語言（中英）
│   ├── data_paths.py       # 資料目錄重新導向（測試存檔隔離）
│   ├── utils.py            # 繪圖助手、快取、動畫曲線
│   ├── models/             # 資料模型（棋盤 / 狀態 / 存檔 / 成就）
│   └── views/              # 檢視層
│       ├── ui_components.py  # UI 元件（按鈕 / 分數卡 / 開關 / 對話框）
│       ├── board_view.py     # 棋盤渲染與動畫
│       ├── effects.py        # 粒子系統與震屏
│       ├── sound_manager.py  # 音效管理（numpy 合成音效）
│       └── pages/            # 各頁面（選單 / 遊戲 / 結算 / 設定 / 成就 / 暫停 / 登入）
├── web/                    # 網頁版（原生 HTML/CSS/JS 單檔實作，無需建置）
│   ├── index.html          # 網頁版入口（6×6 深空霓虹，點兩下即玩）
│   └── README.md           # 網頁版玩法、適配與測試說明
├── tests/                  # 測試（單元測試 + 桌面 E2E 模擬 + 網頁 Playwright 測試）
│   ├── test_smooth_6x6_mode.py  # 6×6 爽快版與無限道具規則測試
│   ├── e2e_user_simulation.py   # 13 場景桌面全流程模擬腳本
│   ├── test_full_flow.py       # 獨立全流程測試腳本
│   └── web/                # 網頁版 Playwright 測試（預設 skip，需 RUN_WEB_TESTS=1 開啟）
├── .github/workflows/      # CI / 工作流程（含 pages.yml 網頁版 Pages 自動部署）
├── scripts/                # 建置與打包腳本
├── docs/                   # 文件
├── private/                # 私有檔案
├── dist/                   # 打包輸出（.gitignore）
├── build/                  # 建置暫存檔（.gitignore）
└── requirements.txt        # 桌面版執行與打包相依套件清單
```

## 🔧 開發指南

### 執行測試

```bash
# 1. 執行桌面測試（網頁 Playwright 測試預設 skip，不會在本命令中執行）
python -m pytest tests/

# 2. 選用：執行網頁版 Playwright 測試（需先安裝選用的測試相依套件）
pip install pytest playwright
python -m playwright install chromium
RUN_WEB_TESTS=1 python -m pytest tests/web/

# 3. 真實使用者全流程模擬（13 場景桌面全流程模擬）
python tests/e2e_user_simulation.py

# 4. 獨立全流程測試腳本
python tests/test_full_flow.py

# 頁面截圖（UI 驗收）
python tests/capture_ui_review.py
```

- **桌面測試與網頁測試預設隔離**：`python -m pytest tests/` 執行桌面測試；`tests/web/` 中的 Playwright 測試在未設定 `RUN_WEB_TESTS=1` 時透過 `skipif` 自動跳過（未安裝 `playwright` 套件時也會由 `pytest.importorskip` 自動跳過）。只有明確設定 `RUN_WEB_TESTS=1` 並安裝 Playwright + Chromium 後才會真正啟動無頭瀏覽器執行。Windows PowerShell 下的開啟方式為 `$env:RUN_WEB_TESTS=1; python -m pytest tests/web/`。pytest 與 Playwright 屬於選用的測試相依套件，刻意不寫入執行用的 `requirements.txt`。
- **測試存檔隔離**：`tests/conftest.py`、`tests/e2e_user_simulation.py`、`tests/test_full_flow.py` 均透過 `src.data_paths.redirect_data_dir()` 將存檔目錄重新導向至系統暫存目錄（如 `tempfile.mkdtemp(...)`），測試過程**不會污染玩家的真實存檔**。

測試涵蓋：6×6 棋盤演算法與升檔刷磚、遊戲狀態、三種模式完整生命週期與勝負優先級（經典 `keepPlaying`、限時 60s/500 分、挑戰第 100 步判勝）、無限撤銷 / 提示 / 復活及邊界、快捷鍵（`H/Z/U/R/ESC`）、暫停 / 重開、輸入佇列連擊、9 項成就與設定、存檔持久化與隔離、60FPS 效能預算，以及網頁版零外部請求、容器安全區適配與多螢幕尺寸版面配置等。

### 程式碼規範

- **檔案 / 函式命名**：`lower_snake_case` · **類別命名**：`PascalCase` · **縮排**：4 空格 · **行寬**：最大 120 字元
- **Git 提交**：`<type>(<scope>): <subject>`，type 取 `feat / fix / docs / style / refactor / test / chore`

---

## 📜 授權條款

[MIT License](LICENSE) © 2026 MagicSquarekey

## 🤝 貢獻

歡迎提交 Issue 和 Pull Request！

## 📞 聯絡方式

如有問題，請透過 [GitHub Issues](https://github.com/MagicSquarekey/2048/issues) 聯絡。
