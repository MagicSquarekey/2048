# 2048 Casual Game

> A 6×6 "Smooth Edition" 2048 number-merging game with a deep-space neon dark theme, available as both a Windows desktop app (Python + Pygame) and a build-free web version (vanilla HTML/CSS/JS) with matching rules and no ads.

**Current Version: [v0.0.1](https://github.com/MagicSquarekey/2048/releases/tag/v0.0.1)** · [简体中文](README.md) · [日本語](README.ja.md) · [繁體中文](README.zh-TW.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [Italiano](README.it.md) · [Nederlands](README.nl.md) · [Türkçe](README.tr.md) · [Tiếng Việt](README.vi.md) · [ภาษาไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · [हिन्दी](README.hi.md) · [العربية](README.ar.md)

---

## 📖 Languages

| Language | Document |
|---|---|
| 简体中文 | [README.md](README.md) |
| English (current) | [README.en.md](README.en.md) |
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

## ✨ Highlights

- 🎨 **Deep-space neon theme**: indigo gradient background with drifting glows, glassmorphic cards, and tiles with gradients, rim light and neon glow
- 🚀 **6×6 Smooth Edition**: unified 6×6 board on desktop and web, with new tiles automatically tiering up alongside the board maximum (up to 64) — faster runs, higher ceilings
- 🧰 **Unlimited ad-free power-ups**: Undo / Hint / Revive all come with `×∞` uses — no daily caps, no cooldowns, no simulated ads, and no "Annual Gift" event content
- ⚡ **Buttery-smooth controls**: input queue + hold-to-repeat sliding (~7 moves/sec) + frame-rate-independent animations on desktop — rapid combos never drop input
- 💥 **Motion & effects**: merge particle bursts, screen shake on big merges, victory confetti, animated game-over transition, page fades
- 🌍 **Bilingual UI**: switch between Chinese and English in-game

## 🎮 Game Modes

Both desktop and web editions use a **6×6 board** (36 cells), start with two `2` tiles in random cells, and spawn one new tile after every valid move.

| Mode | Rules & Win/Loss Conditions |
|------|-----------------------------|
| **Classic** | No time limit; merge **2048** to win. If moves remain on the board, click "Keep Going" (`keepPlaying`) to keep chasing a higher score (no repeated 2048 popup); if the board has no moves left, the run ends. |
| **Timed** | **60 seconds** to reach **500 points**. Reaching 500 mid-run does **not** end the game early; when the timer expires or the board deadlocks, you win if and only if `score >= 500` (otherwise game over). |
| **Challenge** | Reach the **128** tile within **100 moves** (top chip shows "Challenge · Target 128 · N left" / 「目标 128 · 剩余 N 步」). Target check takes priority over move exhaustion — merging 128 on move 100 wins; running out of moves without reaching 128 or hitting a board deadlock loses. |

**Controls (Desktop)**:

- **Move**: Arrow keys / WASD / mouse swipe
- **`H`**: Hint (glowing direction arrow badge at board center + direction hint capsule)
- **`Z` or `U`**: Undo last move
- **`R`**: Revive / continue after a Classic win (available during the 1.1s end-transition overlay and on the result page when applicable; pressing `R` mid-game shows a "Revive is available after game over" toast)
- **`ESC`**: Pause / resume (on other non-menu pages returns to main menu; on main menu quits the game. In-game `menu_hint` reads "Arrows/WASD/Swipe · H Hint · Z Undo · ESC Pause")

**Controls (Web)**: Arrow keys / WASD / touch or mouse swipe to move, `ESC` to pause/resume. Power-ups are used by clicking the bottom buttons (the web page does not bind `H/Z/R` shortcuts).

**Tiered Tile Spawns** (identical on both versions): the value of a newly spawned tile is determined by the live maximum tile currently on the board (position is random among empty cells; value follows the tier deterministically). If undo or revive removes big tiles so the board maximum drops, the spawn tier drops back immediately:

| Current board maximum | `<64` | `64 ~ 127` | `128 ~ 255` | `256 ~ 511` | `512 ~ 1023` | `≥1024` |
|---|---|---|---|---|---|---|
| **New tile value** | `2` | `4` | `8` | `16` | `32` | `64` (capped) |

> Both starting tiles are `2`. Spawn values are capped at `64` (even with 1024+ on the board, new tiles never exceed `64`).

## 🧰 Power-ups

On both desktop and web, the prop bar shows **Undo ×∞ / Hint ×∞ / Revive ×∞** — all unlimited and ad-free, with no daily limits, no cooldowns, and no simulated ad popups. The old **Clear** power-up has been replaced by **Hint**.

- **Undo `×∞`**: unlimited consecutive steps backed by a multi-step snapshot stack. Restores the grid, score, live max tile, and move count (refunding moves in Challenge mode); **never rewinds remaining time in Timed mode**. Only usable while playing (button disabled when history is empty); invalid/no-op moves do not consume or record undo snapshots; reviving clears undo history as a boundary.
- **Hint `×∞`** (replaces legacy Clear): a pure heuristic evaluation that simulates all four directions without mutating the board, score, or RNG (scoring empty cells, corner placement of the max tile, adjacent pairs, merge gain, and smoothness/monotonicity). Desktop shows a glowing arrow badge at board center plus a direction hint capsule (shortcut `H`); Web shows a golden arrow badge at board center plus a Toast. Old hints clear automatically after a successful move, undo, restart, revive, game end, or leaving the game page (and auto-expire after ~2.2s on desktop / ~1.8s on web). Only available while playing.
- **Revive `×∞`**: ad-free, unlimited, no daily cap, no cooldown, no simulated ad popup.
  - **When available**: unlimited after a loss; "Keep Going" is only offered after a **Classic win with moves still available on the board**. During active play the "Revive ×∞" button is greyed out and disabled on both versions. On desktop, during the **1.1s** loss end-transition overlay the button lights up above the overlay and can be clicked immediately or triggered with `R`; the result page also supports clicking or `R` (web has the equivalent window before auto-navigating to the result page).
  - **Keep Going after a win (Classic with moves only)**: when eligible, the result-page button reads "Keep Going" (`继续游戏`, without `×∞`); clicking it resumes the same board immediately without removing any tiles (`keepPlaying = true`). It is not offered if a Classic win leaves a deadlocked board. **Timed/Challenge wins complete the run's goal**: their result page offers only "Play Again / Main Menu" (no post-win continue), avoiding overtime loops or bypassing the 100-move limit.
  - **After a loss**: removes the two smallest tiles and continues the same run (if removing them would empty an extremely sparse board, both versions spawn two `2` tiles as a fallback and recompute the board's max tile so result stats never overstate it).
    - **Timed**: if time is already exhausted (`timeLeft <= 0`), tops remaining time up to **10 seconds**; if lost early by board deadlock with time left, keeps the remaining time.
    - **Challenge**: caps used moves at `min(moves, move_limit - 10)` — under the 100-move limit, reviving after exhausting moves leaves **10 moves remaining** (`moves = 90`); if lost early with fewer than 90 moves used, current moves are kept unchanged.
  - **Boundaries & stats**: reviving clears undo history (you cannot undo across a revive). Once a run has been counted in total games, ending it again after a revive does not double-count total games.

## 🏆 Other Features

- **Achievement system (9 achievements)**: 5 tile milestones (first 128 / 256 / 512 / 1024 / 2048) + 3 total-games milestones (10 / 50 / 100 games) + 1 score milestone (single-game score of 10,000). All **9 achievements are fully displayed** on the achievements page.
- Best score / total games tracking (web also persists per-mode plays and best scores)
- New-record badge + score roll-up animation on the result page
- **Music & sound effects**: low-frequency background hum has been removed — desktop never had a background music file (the music toggle only persists its setting state), and on web `startMusic()` is disabled while `music_enabled` setting persistence is kept. Move / merge / win / game-over / prop / achievement SFX all work normally; desktop adds achievement-unlock notifications (Toast + SFX) and a victory SFX.

---

## 🌐 Web Version

The web edition is a standalone single-file implementation separate from the desktop Pygame app (everything in this section applies to the web version, not desktop):

- **Single-file, double-click to play**: `web/index.html` is written in vanilla HTML/CSS/JavaScript — no build step, zero Python dependencies, works offline straight from `file://` by double-clicking the file. You can also serve it with `python -m http.server 8765 --directory web` and open `http://localhost:8765/`. The page title is **`2048 · 深空霓虹`**, the menu badge reads 「6×6 · 爽快版」, and there are no "Annual Gift" / event tags and no simulated ads.
- **Same rules as desktop**: 6×6 board, all three modes (Classic 2048 / Timed 60s-500 / Challenge 100-move-128), tiered spawns, `×∞` Undo / Hint / Revive, and all 9 achievements match desktop. Supports one-click Chinese/English UI switching and adapts to desktop and mobile viewports.
- **Zero external requests in normal environments**: on `file://`, `localhost` / `127.0.0.1`, and GitHub Pages, the page makes **zero external network requests** — no external fonts, images, or scripts (icons are inline SVG) — and plays fully offline.
- **Local persistence**: saves high score, total games, all-time max tile, per-mode stats, achievements, and settings (sound toggle, music toggle, language) in browser `localStorage` under key `2048_web_v1`. It does **not** save an in-progress board — refreshing returns to the main menu. If `localStorage` is unavailable (e.g., strict privacy modes), it falls back to in-memory data automatically.
- **Bilibili Toy container safe-area adaptation (conditional, container-only)**:
  - If `window.toy` is already pre-injected by the host page: it binds `onContainerChange` and `getContainerState` idempotently (guarded by a flag) to read container state, with **zero external script requests**.
  - Only when served over `http(s)` on hostname `bilibili.com` or `*.bilibili.com` **and** `window.toy` is absent does it dynamically load the official `https://s1.hdslb.com/bfs/seed/toy/app/sdk/toy-sdk.js` (script load errors fail silently; safe-area overrides only take effect inside the container).
  - Safe-area CSS uses `max(env(safe-area-inset-*), var(--toy-sa-*))` (maximum of the two, never summed), accommodating both regular phone notches and container safe areas without double padding.
- **GitHub Pages auto-deployment**: `.github/workflows/pages.yml` publishes the `web/` directory automatically — triggered by pushes to `main` that modify `web/**` or `.github/workflows/pages.yml`, plus manual `workflow_dispatch`. On first setup, go to **Settings → Pages** in the GitHub repository and set Source (Build and deployment → Source) to **GitHub Actions**. GitHub Pages domains are not on `bilibili.com`, so Toy SDK is never loaded there and zero external requests are preserved.

See [web/README.md](web/README.md) for full web-edition details and testing notes.

---

## 🖥️ System Requirements

**Desktop (Pygame)**:
- Windows 10 / 11
- Python 3.10+
- Pygame 2.6.1, NumPy (for synthesized sound effects; see `requirements.txt` for the full list)

**Web**:
- Any modern browser (Chrome / Edge / Firefox / Safari, etc.) — no Python or third-party packages required

## 🚀 Quick Start

### Web: Open Directly (Zero Python Dependencies)

No installation needed — double-click `web/index.html` in any modern browser to play immediately (works offline over `file://`). Or optionally start a local static server:

```bash
python -m http.server 8765 --directory web
# Then visit http://localhost:8765/ in your browser
```

### Desktop

#### 1. Install dependencies

```bash
pip install -r requirements.txt
```

#### 2. Run the game

```bash
python src/main.py
```

#### 3. Package as EXE

```bash
# One-click build (recommended)
python scripts/build_auto.py

# Interactive build
python scripts/build.py
```

The executable lands at `dist/2048/2048.exe` — double-click to play, no Python or dependencies required. See [scripts/README.md](scripts/README.md) for details.

---

## 📁 Project Structure

```
2048/
├── src/                    # Desktop source code
│   ├── main.py             # Entry point
│   ├── config.py           # Global config (6×6 board / modes / theme / animation / input)
│   ├── i18n.py             # Localization (Chinese & English)
│   ├── data_paths.py       # Data directory redirection (test save isolation)
│   ├── utils.py            # Drawing helpers, caches, animation curves
│   ├── models/             # Data models (board / state / save / achievements)
│   └── views/              # View layer
│       ├── ui_components.py  # UI components (buttons / score cards / switches / alerts)
│       ├── board_view.py     # Board rendering & animation
│       ├── effects.py        # Particle system & screen shake
│       ├── sound_manager.py  # Sound management (numpy-synthesized SFX)
│       └── pages/            # Pages (menu / game / result / settings / awards / pause / login)
├── web/                    # Web edition (single-file vanilla HTML/CSS/JS, no build step)
│   ├── index.html          # Web entry point (6×6 deep-space neon, double-click to play)
│   └── README.md           # Web gameplay, adaptation & testing docs
├── tests/                  # Tests (unit tests + desktop E2E simulation + web Playwright tests)
│   ├── test_smooth_6x6_mode.py  # 6×6 Smooth Edition & unlimited power-up tests
│   ├── e2e_user_simulation.py   # 13-scenario desktop full-flow simulation script
│   ├── test_full_flow.py       # Standalone full-flow test script
│   └── web/                # Web Playwright tests (skipped by default, require RUN_WEB_TESTS=1)
├── .github/workflows/      # CI / workflows (including pages.yml for GitHub Pages deployment)
├── scripts/                # Build & packaging scripts
├── docs/                   # Documentation
├── private/                # Private files
├── dist/                   # Build output (.gitignore)
├── build/                  # Build temp files (.gitignore)
└── requirements.txt        # Desktop runtime & packaging dependencies
```

## 🔧 Development Guide

### Run tests

```bash
# 1. Run desktop tests (web Playwright tests are skipped by default and won't run here)
python -m pytest tests/

# 2. Optional: run web Playwright tests (install optional test dependencies first)
pip install pytest playwright
python -m playwright install chromium
RUN_WEB_TESTS=1 python -m pytest tests/web/

# 3. Real-user full-flow simulation (13 desktop scenarios)
python tests/e2e_user_simulation.py

# 4. Standalone full-flow test script
python tests/test_full_flow.py

# Capture UI screenshots
python tests/capture_ui_review.py
```

- **Desktop vs. web test isolation by default**: `python -m pytest tests/` runs desktop tests; Playwright cases in `tests/web/` are automatically skipped via `skipif` when `RUN_WEB_TESTS=1` is not set (and also skipped by `pytest.importorskip` if `playwright` is not installed). A headless browser only launches when `RUN_WEB_TESTS=1` is explicitly set with Playwright + Chromium installed. On Windows PowerShell, enable them with `$env:RUN_WEB_TESTS=1; python -m pytest tests/web/`. Playwright/pytest are optional test-only dependencies and are intentionally not listed in `requirements.txt`.
- **Test save isolation**: `tests/conftest.py`, `tests/e2e_user_simulation.py`, and `tests/test_full_flow.py` all call `src.data_paths.redirect_data_dir()` to redirect the save directory to a temporary directory (e.g., `tempfile.mkdtemp(...)`), so tests **never pollute a player's real save data**.

Coverage: 6×6 board merging and tiered spawns, game state, full lifecycles and win priorities of all three modes (Classic `keepPlaying`, Timed 60s/500, Challenge move-100 win priority), unlimited Undo / Hint / Revive and their boundaries, hotkeys (`H/Z/U/R/ESC`), pause/restart, input-queue combos, 9 achievements and settings, save persistence & isolation, 60FPS performance budget, plus web zero-external-request guarantees, container safe-area adaptation, and multi-viewport layout.

### Code Standards

- **File / function naming**: `lower_snake_case` · **Class naming**: `PascalCase` · **Indentation**: 4 spaces · **Line width**: max 120 chars
- **Git commits**: `<type>(<scope>): <subject>` with `feat / fix / docs / style / refactor / test / chore`

---

## 📜 License

[MIT License](LICENSE) © 2026 MagicSquarekey

## 🤝 Contributing

Issues and Pull Requests are welcome!

## 📞 Contact

Questions? Reach out via [GitHub Issues](https://github.com/MagicSquarekey/2048/issues).
