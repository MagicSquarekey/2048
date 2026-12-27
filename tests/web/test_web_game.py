# -*- coding: utf-8 -*-
# @Function: 网页版 2048 端到端测试 / Web 2048 end-to-end tests

import math
import os
import re
from collections import Counter
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_WEB_TESTS") != "1",
    reason="set RUN_WEB_TESTS=1 to run browser tests",
)

SCREENSHOT_DIR = Path(__file__).resolve().parents[1] / "screenshots"
INDEX_PATH = Path(__file__).resolve().parents[2] / "web" / "index.html"

DIRECTIONS = {"left", "down", "right", "up"}
GLYPHS = {"←", "→", "↑", "↓"}
SAMPLE_BOARD_6 = [
    [2, 4, 8, 16, 0, 0],
    [4, 16, 32, 64, 2, 0],
    [8, 32, 128, 512, 4, 8],
    [2, 8, 64, 256, 16, 4],
    [4, 16, 8, 32, 64, 2],
    [0, 2, 32, 8, 4, 16],
]


def state(page):
    return page.evaluate("window.__2048.state()")


def data(page):
    return page.evaluate("window.__2048.data()")


def board(page):
    return page.evaluate("window.__2048.board()")


def start(page, mode="classic"):
    page.evaluate("mode => window.__2048.start(mode)", mode)


def set_board(page, grid):
    page.evaluate("grid => window.__2048.setBoard(grid)", grid)


def grid_6(rows):
    out = []
    for r in range(6):
        row = list(rows[r])[:6] if r < len(rows) else []
        row = [0 if v is None else v for v in row]
        row.extend([0] * (6 - len(row)))
        out.append(row)
    return out


def dead_grid_6():
    return [
        [2, 4, 2, 4, 2, 4] if r % 2 == 0 else [4, 2, 4, 2, 4, 2]
        for r in range(6)
    ]


def norm_grid(grid):
    return [[(v if v else 0) for v in row] for row in grid]


def tile_count(grid):
    return sum(1 for row in grid for v in row if v)


def flat_values(grid):
    return [v for row in grid for v in row if v]


def attach_error_collection(page, errors):
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append(str(exc)))


def assert_hint_cleared(page):
    assert page.evaluate(
        "!document.getElementById('hint-arrow').classList.contains('show')"
    ), "hint arrow should not keep .show"


def test_initial_menu(page, server_url):
    assert page.evaluate("window.__2048.getPage()") == "menu"
    assert page.locator("[data-testid=mode-classic]").is_visible()
    assert page.locator("[data-testid=mode-timed]").is_visible()
    assert page.locator("[data-testid=mode-challenge]").is_visible()
    assert page.title() == "2048 · 深空霓虹"
    body_text = page.locator("body").inner_text()
    assert "年度礼物" not in body_text
    assert "Toy" not in body_text and "toy" not in body_text.lower()
    assert "60 秒内冲击 500 分！" in body_text
    assert "100 步内合成目标 128！" in body_text
    assert page.locator(".cells .cell").count() == 36
    assert page.locator(".toy-kicker").count() == 0
    assert page.locator("#ad-overlay").count() == 0
    assert page.evaluate("Array.from(document.querySelectorAll('script[src]')).map(s => s.getAttribute('src'))") == []
    assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--size').trim()") == "6"
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    meta_desc = page.locator('meta[name="description"]').get_attribute("content")
    assert "礼物" not in meta_desc and "Toy" not in meta_desc and "6×6" in meta_desc

    # 静态与运行时 i18n 完整性自检：所有使用的 key 都有中英双语文案。
    html = INDEX_PATH.read_text(encoding="utf-8")
    assert not re.search(r"<script\b[^>]*\bsrc\s*=", html, re.I)
    i18n_block = html.split("var I18N = {", 1)[1].split("\n  };", 1)[0]
    entries = {
        m.group(1): (m.group(2), m.group(3))
        for m in re.finditer(
            r"^\s*(\w+):\s*\{\s*zh:\s*'([^']+)',\s*en:\s*'([^']+)'\s*\},?\s*$",
            i18n_block,
            re.M,
        )
    }
    assert len(entries) >= 80
    assert all(zh.strip() and en.strip() for zh, en in entries.values())
    literal_keys = set(re.findall(r"\bt\(\s*'([A-Za-z0-9_]+)'", html))
    literal_keys = {k for k in literal_keys if not k.endswith("_")}
    literal_keys |= set(re.findall(r'data-i18n(?:-aria)?="([A-Za-z0-9_]+)"', html))
    missing = literal_keys - set(entries)
    assert not missing, f"missing I18N keys: {sorted(missing)}"
    dynamic_keys = {"mode_classic", "mode_timed", "mode_challenge"}
    dynamic_keys |= {f"dir_{d}" for d in DIRECTIONS}
    for prefix in (
        "first_128", "first_256", "first_512", "first_1024", "first_2048",
        "games_10", "games_50", "games_100", "score_10000",
    ):
        dynamic_keys.add(f"ach_{prefix}_name")
        dynamic_keys.add(f"ach_{prefix}_desc")
    assert not (dynamic_keys - set(entries)), dynamic_keys - set(entries)
    for required in ("edition_badge", "keep_going", "keep_playing_hint", "revive_unlimited"):
        assert required in entries


def test_merge_undo_and_double_merge(page):
    start(page)
    initial = grid_6([[2, 2]])
    set_board(page, initial)
    page.evaluate("window.__2048.setScore(0)")
    page.keyboard.press("ArrowLeft")

    assert norm_grid(board(page))[0][:3] == [4, 0, 0]
    assert state(page)["score"] == 4
    assert state(page)["moves"] == 1
    assert math.isinf(state(page)["undoLeft"])

    page.locator("[data-testid=undo]").click()
    assert norm_grid(board(page)) == initial
    assert state(page)["score"] == 0
    assert state(page)["moves"] == 0
    assert math.isinf(state(page)["undoLeft"])
    assert state(page)["historyLength"] == 0

    set_board(page, grid_6([[2, 2, 2, 2]]))
    page.evaluate("window.__2048.setScore(0)")
    page.keyboard.press("ArrowLeft")
    assert norm_grid(board(page))[0][:3] == [4, 4, 0]
    assert state(page)["score"] == 8
    assert state(page)["maxTile"] == 4


def test_hint_is_unlimited_and_non_mutating(page):
    start(page)
    page.evaluate("window.__2048.setRng(4242)")
    set_board(page, SAMPLE_BOARD_6)
    before_board = board(page)
    before_state = state(page)

    for _ in range(14):
        assert page.locator("[data-testid=hint]").is_enabled()
        page.locator("[data-testid=hint]").click()
        hint_dir = page.evaluate("window.__2048.hintDir()")
        assert hint_dir in DIRECTIONS
        arrow = page.locator("#hint-arrow")
        assert "show" in (arrow.get_attribute("class") or "").split()
        assert arrow.inner_text() in GLYPHS
        assert board(page) == before_board
        st = state(page)
        assert st["score"] == before_state["score"]
        assert st["moves"] == before_state["moves"]
        assert st["historyLength"] == before_state["historyLength"]
        assert math.isinf(st["undoLeft"])

    direction = page.evaluate("window.__2048.hintDir()")
    assert page.evaluate("d => window.__2048.move(d)", direction) is True
    assert board(page) != before_board
    assert_hint_cleared(page)

    # 撤销、离开 game 页、重新开局、重置同样清理提示箭头。
    assert page.evaluate("window.__2048.hint()") is True
    assert page.evaluate("window.__2048.undo()") is True
    assert_hint_cleared(page)

    assert page.evaluate("window.__2048.hint()") is True
    assert page.evaluate("window.__2048.showPage('menu')") is True
    assert_hint_cleared(page)

    start(page, "classic")
    assert page.evaluate("window.__2048.hint()") is True
    start(page, "classic")
    assert_hint_cleared(page)

    assert page.evaluate("window.__2048.hint()") is True
    assert page.evaluate("window.__2048.reset()") is True
    assert_hint_cleared(page)


def test_undo_is_unlimited_and_continuous(page):
    start(page, "classic")
    page.evaluate("window.__2048.setRng(20261227)")
    set_board(page, grid_6([[2, 4, 0, 0, 0, 0]]))

    snapshots = []
    order = ["left", "right", "down", "up"]
    for step in range(14):
        snap_board = board(page)
        snap_state = state(page)
        offset = step % 4
        candidates = order[offset:] + order[:offset]
        chosen = None
        for d in candidates:
            if page.evaluate("dir => window.__2048.move(dir)", d):
                chosen = d
                break
        assert chosen is not None, f"expected a valid move at step {step}"
        snapshots.append((snap_board, snap_state["score"], snap_state["moves"], chosen))

    assert len(snapshots) == 14
    assert len({s[3] for s in snapshots}) >= 2, "moves should cover multiple directions"
    assert state(page)["historyLength"] == len(snapshots)

    for snap_board, snap_score, snap_moves, _ in reversed(snapshots):
        undo_btn = page.locator("[data-testid=undo]")
        assert undo_btn.is_enabled()
        undo_btn.click()
        assert board(page) == snap_board
        st = state(page)
        assert st["score"] == snap_score
        assert st["moves"] == snap_moves
        assert math.isinf(st["undoLeft"])

    assert state(page)["historyLength"] == 0
    assert page.locator("[data-testid=undo]").is_disabled()
    assert page.evaluate("window.__2048.undo()") is False
    assert board(page) == snapshots[0][0]
    assert state(page)["score"] == snapshots[0][1]
    assert state(page)["moves"] == snapshots[0][2]

    # 非 playing 状态（暂停中）禁止撤销。
    assert page.evaluate("window.__2048.move('right')") is True
    page.keyboard.press("Escape")
    assert state(page)["status"] == "paused"
    assert page.evaluate("window.__2048.undo()") is False
    page.evaluate("window.__2048.showPage('game')")
    page.locator("#btn-resume").click()
    assert state(page)["status"] == "playing"


def test_timed_win_reaches_result(page):
    start(page, "timed")
    set_board(page, grid_6([[2, 2]]))
    page.evaluate("window.__2048.setScore(496)")
    page.keyboard.press("ArrowLeft")
    # 中途达到 500 分不提前结束，必须等到 60 秒耗尽或死局。
    assert state(page)["score"] == 500
    assert state(page)["status"] == "playing"

    page.evaluate("window.__2048.setTime(0.05)")
    page.wait_for_function("window.__2048.state().status === 'win'", timeout=3000)
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=5000)
    assert page.locator("[data-testid=result-score]").is_visible()
    assert not page.locator("#btn-result-revive").is_visible()


def test_timed_loss(page):
    start(page, "timed")
    page.evaluate("window.__2048.setScore(0)")
    page.evaluate("window.__2048.setTime(0.05)")
    page.wait_for_function("window.__2048.state().status === 'game_over'", timeout=3000)


def test_timed_revive_and_undo_time_rules(page):
    # 撤销恢复棋盘/分数/步数，但不回拨限时时间。
    start(page, "timed")
    set_board(page, grid_6([[2, 2]]))
    page.evaluate("window.__2048.setTime(8)")
    page.keyboard.press("ArrowLeft")
    assert state(page)["moves"] == 1
    page.wait_for_timeout(1250)
    remaining_before_undo = state(page)["timeRemaining"]
    assert remaining_before_undo < 8
    assert page.evaluate("window.__2048.undo()") is True
    assert state(page)["moves"] == 0
    assert state(page)["timeRemaining"] <= remaining_before_undo

    # 死局提前失败且仍有剩余时间时，复活保留剩余时间。
    page.evaluate("window.__2048.setScore(0)")
    page.evaluate("window.__2048.setTime(40)")
    set_board(page, dead_grid_6())
    page.evaluate("window.__2048.move('left')")
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)
    assert state(page)["status"] == "game_over"
    assert 38 <= state(page)["timeRemaining"] <= 40
    page.locator("[data-testid=result-revive]").click()
    page.wait_for_function("window.__2048.state().status === 'playing'", timeout=1000)
    assert 37 <= state(page)["timeRemaining"] <= 40
    assert tile_count(board(page)) == 34

    # 时间耗尽失败复活补 10 秒。
    page.evaluate("window.__2048.setTime(0)")
    page.wait_for_function("window.__2048.state().status === 'game_over' && window.__2048.getPage() === 'result'", timeout=3000)
    page.locator("[data-testid=result-revive]").click()
    page.wait_for_function("window.__2048.state().status === 'playing'", timeout=1000)
    assert 8 <= state(page)["timeRemaining"] <= 10


def test_challenge_win(page):
    start(page, "challenge")
    set_board(page, grid_6([[64, 64]]))
    page.evaluate("window.__2048.setScore(0)")
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("window.__2048.state().status === 'win'", timeout=3000)
    assert state(page)["maxTile"] == 128
    assert page.inner_text("#result-title") == "恭喜获胜！"
    assert not page.locator("#btn-result-revive").is_visible()


def test_challenge_move_100_boundary(page):
    start(page, "challenge")
    chip_text = page.inner_text("#mode-chip")
    assert "128" in chip_text and "{" not in chip_text and "}" not in chip_text

    page.evaluate("window.__2048.setMoves(99)")
    set_board(page, grid_6([[2, 2]]))
    page.keyboard.press("ArrowLeft")
    assert state(page)["moves"] == 100
    assert state(page)["status"] == "game_over"
    assert page.evaluate("window.__2048.getPage()") == "result"

    start(page, "challenge")
    page.evaluate("window.__2048.setMoves(99)")
    set_board(page, grid_6([[64, 64]]))
    page.keyboard.press("ArrowLeft")
    assert state(page)["moves"] == 100
    assert state(page)["maxTile"] == 128
    assert state(page)["status"] == "win"


def test_achievement_unlocks_and_persists(page):
    start(page)
    set_board(page, grid_6([[64, 64]]))
    page.keyboard.press("ArrowLeft")
    page.wait_for_function(
        "window.__2048.data().achievements.includes('first_128')", timeout=3000
    )

    page.evaluate("window.__2048.showPage('achievements')")
    assert "已达成" in page.locator("body").inner_text()
    assert "unlocked" in (page.locator("[data-testid=ach-first_128]").get_attribute("class") or "")

    page.reload(wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    assert "first_128" in data(page)["achievements"]
    page.evaluate("window.__2048.showPage('achievements')")
    assert "unlocked" in (page.locator("[data-testid=ach-first_128]").get_attribute("class") or "")
    assert "已达成" in page.locator("[data-testid=ach-first_128]").inner_text()


def test_settings_language_and_reset(page):
    page.locator("[data-testid=settings]").click()
    page.wait_for_function("window.__2048.getPage() === 'settings'")
    page.locator("[data-testid=language-toggle]").click()

    assert page.evaluate("document.documentElement.lang") == "en"
    body_text = page.locator("body").inner_text()
    assert "Settings" in body_text and "Reset Data" in body_text
    assert page.locator('[data-i18n="edition_badge"]').text_content() == "6×6 · Smooth Edition"
    assert page.locator('[data-i18n="mode_timed_desc"]').text_content() == "Score 500 points in 60 seconds!"
    assert page.locator('[data-i18n="mode_challenge_desc"]').text_content() == "Reach 128 in 100 moves!"
    assert page.locator("[data-page=settings]").get_attribute("aria-label") == "Settings"
    page.reload(wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    assert page.evaluate("window.__2048.data().settings.language") == "en"

    page.evaluate("window.__2048.showPage('settings')")
    page.locator("[data-testid=reset-data]").click()
    page.locator("#btn-confirm-reset").click()
    assert page.evaluate("window.__2048.data().high_score") == 0
    assert page.evaluate("window.__2048.data().achievements.length") == 0
    assert page.evaluate("window.__2048.data().settings.language") == "zh"
    assert page.evaluate("document.getElementById('stage').inert") is False


def test_pause_overlay_and_timer(page):
    start(page, "timed")
    page.wait_for_timeout(250)
    page.keyboard.press("Escape")
    assert page.locator("#pause-overlay").is_visible()
    assert page.evaluate("document.getElementById('stage').inert") is True
    first = state(page)["timeRemaining"]
    board_before = board(page)
    page.keyboard.press("ArrowLeft")
    assert board(page) == board_before
    page.wait_for_timeout(700)
    assert state(page)["timeRemaining"] == first
    page.get_by_role("button", name=re.compile("继续|Resume")).click()
    page.wait_for_timeout(1200)
    assert state(page)["timeRemaining"] < first
    assert page.evaluate("document.getElementById('stage').inert") is False


def test_revive_after_game_over(page):
    # 老版本 localStorage 含 ad_stats 时应被忽略并在保存时清掉。
    page.evaluate(
        """() => localStorage.setItem('2048_web_v1', JSON.stringify({
            high_score: 5,
            ad_stats: { daily_ad_count: 5, last_ad_date: '2099-01-01', last_ad_time: 9999999999 }
        }))"""
    )
    page.reload(wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    page.evaluate("window.__2048.setInstant(true)")
    assert "ad_stats" not in data(page)
    assert data(page)["high_score"] == 5

    start(page)
    set_board(page, dead_grid_6())
    assert tile_count(board(page)) == 36
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)
    assert state(page)["status"] == "game_over"

    assert page.locator("#btn-result-revive").is_visible()
    assert page.inner_text("#result-title") == "游戏结束"
    assert page.inner_text("#result-revive-label") == "复活"
    assert page.locator("#result-revive-count").is_visible()
    assert page.inner_text("#result-revive-count") == "×∞"
    assert page.inner_text("#result-revive-hint") == "无限次 · 免广告"

    for round_idx in range(7):
        if round_idx > 0:
            set_board(page, dead_grid_6())
            assert page.evaluate("window.__2048.move('left')") is False
            page.wait_for_function(
                "window.__2048.getPage() === 'result' && window.__2048.state().status === 'game_over'",
                timeout=3000,
            )
        before = tile_count(board(page))
        assert before == 36
        page.locator("[data-testid=result-revive]").click()
        # 无广告流程：点击后立即回到 playing + game。
        page.wait_for_function(
            "window.__2048.state().status === 'playing' && window.__2048.getPage() === 'game'",
            timeout=1000,
        )
        after = tile_count(board(page))
        assert after == before - 2 == 34
        st = state(page)
        assert st["reviveUsed"] is True
        assert st["historyLength"] == 0
        assert st["keepPlaying"] is False
        assert page.evaluate("window.__2048.undo()") is False
        assert page.evaluate("window.__2048.revive()") is False
        assert page.locator("#ad-overlay").count() == 0
        assert "ad_stats" not in data(page)
        # 同一局重复复活不重复累计总局数。
        assert data(page)["total_games"] == 1
        assert page.locator("#btn-revive").is_disabled()

    saved = page.evaluate("JSON.parse(localStorage.getItem('2048_web_v1'))")
    assert "ad_stats" not in saved


def test_challenge_revive_grants_extra_moves(page):
    start(page, "challenge")
    set_board(page, grid_6([[2, 2]]))
    page.evaluate("window.__2048.setMoves(99)")
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("window.__2048.state().status === 'game_over'", timeout=3000)
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)
    assert state(page)["moves"] == 100

    page.locator("[data-testid=result-revive]").click()
    page.wait_for_function(
        "window.__2048.state().status === 'playing' && window.__2048.getPage() === 'game'",
        timeout=1000,
    )
    assert state(page)["moves"] == 90
    assert state(page)["historyLength"] == 0

    assert page.evaluate("window.__2048.move(window.__2048.hintDir())") is True
    assert state(page)["moves"] == 91
    assert state(page)["status"] == "playing"
    assert page.locator("#ad-overlay").count() == 0


def test_challenge_revive_keeps_lower_move_count(page):
    start(page, "challenge")
    page.evaluate("window.__2048.setMoves(20)")
    set_board(page, dead_grid_6())
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("window.__2048.state().status === 'game_over'", timeout=3000)
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)

    page.locator("[data-testid=result-revive]").click()
    page.wait_for_function("window.__2048.state().status === 'playing'", timeout=1000)
    assert state(page)["moves"] == 20
    assert page.evaluate("window.__2048.getPage()") == "game"


def test_no_ad_overlay_and_revive_during_pending_result(page):
    assert page.locator("#ad-overlay").count() == 0
    start(page)
    page.evaluate("window.__2048.setInstant(false)")

    # 在 750ms 结算延迟跳转前立即复活，应取消 pending 跳转（同步原子执行避免定时器窗口竞态）。
    res_loss = page.evaluate(
        """grid => {
            window.__2048.setBoard(grid);
            window.__2048.move('left');
            return {
                status: window.__2048.state().status,
                page: window.__2048.getPage(),
                ok: window.__2048.revive(),
            };
        }""",
        dead_grid_6(),
    )
    assert res_loss == {"status": "game_over", "page": "game", "ok": True}
    assert state(page)["status"] == "playing"
    assert page.evaluate("window.__2048.getPage()") == "game"
    assert page.locator("#ad-overlay").count() == 0
    page.wait_for_timeout(1100)
    assert page.evaluate("window.__2048.getPage()") == "game"
    assert state(page)["status"] == "playing"

    # 胜利后的 pending 跳转同样被「继续游戏」取消。
    page.evaluate("window.__2048.setInstant(false)")
    res_win = page.evaluate(
        """grid => {
            window.__2048.setBoard(grid);
            window.__2048.move('left');
            return {
                status: window.__2048.state().status,
                page: window.__2048.getPage(),
                ok: window.__2048.revive(),
            };
        }""",
        grid_6([[1024, 1024]]),
    )
    assert res_win == {"status": "win", "page": "game", "ok": True}
    page.wait_for_timeout(1000)
    assert page.evaluate("window.__2048.getPage()") == "game"
    assert state(page)["status"] == "playing"
    assert state(page)["keepPlaying"] is True


def test_classic_win_keep_going_and_clean_branding(page):
    start(page, "classic")
    set_board(page, grid_6([[1024, 1024]]))
    page.keyboard.press("ArrowLeft")
    assert state(page)["status"] == "win"
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)

    assert page.inner_text("#result-title") == "恭喜获胜！"
    body_text = page.locator("body").inner_text()
    assert "年度礼物" not in body_text and "拆开" not in body_text and "Gift unwrapped" not in body_text
    assert page.inner_text("#result-revive-label") == "继续游戏"
    assert page.inner_text("#result-revive-hint") == "继续挑战更高分"
    assert page.locator("#result-revive-count").is_hidden()

    page.evaluate("window.__2048.setLanguage('en')")
    assert page.inner_text("#result-title") == "You Won!"
    assert page.inner_text("#result-revive-label") == "Keep Going"
    assert page.inner_text("#result-revive-hint") == "Keep chasing a higher score"
    assert page.locator("#result-revive-count").is_hidden()
    page.evaluate("window.__2048.setLanguage('zh')")
    assert page.inner_text("#result-revive-label") == "继续游戏"

    win_board = board(page)
    win_score = state(page)["score"]
    win_moves = state(page)["moves"]
    page.locator("[data-testid=result-revive]").click()
    page.wait_for_function("window.__2048.state().status === 'playing'", timeout=1000)
    assert page.evaluate("window.__2048.getPage()") == "game"
    assert state(page)["keepPlaying"] is True
    assert state(page)["status"] == "playing"
    # 胜利继续游戏不删块、不清分。
    assert board(page) == win_board
    assert state(page)["score"] == win_score
    assert state(page)["moves"] == win_moves
    assert state(page)["historyLength"] == 0

    assert page.inner_text("#btn-revive").replace(" ", "").startswith("复活")
    assert "×∞" in page.inner_text("#btn-revive")
    assert page.locator("#btn-revive").is_disabled()

    # keepPlaying 后继续有效移动不再触发 2048 胜利。
    assert page.evaluate("window.__2048.move(window.__2048.hintDir())") is True
    assert state(page)["moves"] == win_moves + 1
    assert state(page)["status"] == "playing"
    assert state(page)["keepPlaying"] is True
    assert page.evaluate("window.__2048.showPage('result')") is False


def test_spawn_tier_progression(page):
    # 开局两个初始块都是 2（无随机 4）。
    for seed in range(5):
        page.evaluate(f"window.__2048.setRng({100 + seed})")
        start(page, "classic")
        b = board(page)
        assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--size').trim()") == "6"
        flat = [v for row in b for v in row if v]
        assert sorted(flat) == [2, 2], (seed, b)

    cases = [(32, 2), (64, 4), (128, 8), (256, 16), (512, 32), (1024, 64)]
    for max_val, expected_spawn in cases:
        start(page, "classic")
        page.evaluate(f"window.__2048.setRng({1000 + max_val})")
        grid = grid_6([])
        grid[0][5] = max_val
        grid[1][5] = 2
        set_board(page, grid)
        before = board(page)
        assert max(v for v in flat_values(before)) == max_val
        # 左移只平移不合并，移动后场上最大值仍为 max_val，spawn 档位据此决定。
        assert page.evaluate("window.__2048.move('left')") is True
        after = board(page)
        added_values = list((Counter(flat_values(after)) - Counter(flat_values(before))).elements())
        assert added_values == [expected_spawn], f"max={max_val}: spawned {added_values}, expected {expected_spawn}"
        assert state(page)["maxTile"] == max_val

    # 撤销合成出的大砖后 recomputeMax 降档：1024 -> 撤销回两个 512 -> 再移动刷出 32 而非 64。
    start(page, "classic")
    page.evaluate("window.__2048.setRng(77)")
    merge_setup = grid_6([[512, 512]])
    set_board(page, merge_setup)
    before_merge = board(page)
    assert page.evaluate("window.__2048.move('left')") is True
    after_merge = board(page)
    assert state(page)["maxTile"] == 1024
    merged_and_added = Counter(flat_values(after_merge)) - Counter(flat_values(before_merge))
    assert dict(merged_and_added) == {1024: 1, 64: 1}, (before_merge, after_merge)
    assert norm_grid(after_merge)[0][0] == 1024

    assert page.evaluate("window.__2048.undo()") is True
    assert board(page) == before_merge
    assert state(page)["maxTile"] == 512
    assert state(page)["moves"] == 0
    assert state(page)["score"] == 0

    after_undo = board(page)
    assert page.evaluate("window.__2048.move('down')") is True
    after_down = board(page)
    added_after_undo = list((Counter(flat_values(after_down)) - Counter(flat_values(after_undo))).elements())
    assert added_after_undo == [32], (after_undo, after_down)
    assert 64 not in flat_values(after_down)


def test_toy_sdk_conditional_integration(browser, server_url):
    # a) 容器已注入 window.toy：直接绑定安全区，绝不注入脚本，也绝不发外部请求。
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    mock_toy = """
        window.__toyCallbacks = 0;
        window.__toyGetCalls = 0;
        window.toy = {
          onContainerChange: function (cb) {
            window.__toyCallbacks += 1;
            window.__lastToyCb = cb;
            cb({ safeArea: { top: 24, bottom: '16px', left: 0, right: 0 } });
          },
          getContainerState: function () {
            window.__toyGetCalls += 1;
            return { safeArea: { top: 24, bottom: '16px', left: 0, right: 0 } };
          }
        };
    """
    context.add_init_script(script=mock_toy)
    try:
        page = context.new_page()
        errors = []
        requests = []
        attach_error_collection(page, errors)
        page.on("request", lambda req: requests.append(req.url))
        page.goto(server_url, wait_until="load")
        page.wait_for_function("window.__2048 !== undefined")
        page.wait_for_timeout(150)

        assert page.locator('script[src*="toy-sdk"]').count() == 0
        external = [
            u for u in requests
            if not (u.startswith(server_url) or u.startswith("data:") or u.startswith("blob:"))
        ]
        assert not external, external
        assert page.evaluate("window.__toyCallbacks") == 1
        assert page.evaluate("window.__toyGetCalls") == 1
        assert page.evaluate("document.documentElement.style.getPropertyValue('--toy-sa-top')") == "24px"
        assert page.evaluate("document.documentElement.style.getPropertyValue('--toy-sa-bottom')") == "16px"
        assert page.evaluate("getComputedStyle(document.body).paddingTop") == "24px"
        assert page.evaluate("getComputedStyle(document.body).paddingBottom") == "16px"
        assert page.evaluate(
            "document.documentElement.scrollHeight <= window.innerHeight && document.documentElement.scrollWidth <= window.innerWidth"
        )

        # 非法/负数安全区输入被校验归零，正常像素字符串被接受。
        page.evaluate(
            "window.__lastToyCb({ safeArea: { top: -10, bottom: 'abc', left: null, right: '8px' } })"
        )
        assert page.evaluate("document.documentElement.style.getPropertyValue('--toy-sa-top')") == "0px"
        assert page.evaluate("document.documentElement.style.getPropertyValue('--toy-sa-bottom')") == "0px"
        assert page.evaluate("document.documentElement.style.getPropertyValue('--toy-sa-left')") == "0px"
        assert page.evaluate("document.documentElement.style.getPropertyValue('--toy-sa-right')") == "8px"
        assert not errors, errors
    finally:
        context.close()

    # b) B站域名且容器未注入 window.toy：按需动态注入 SDK（测试内 route 拦截，零真实外网）。
    html = INDEX_PATH.read_text(encoding="utf-8")
    sdk_js = """
        window.__sdkLoadedCount = (window.__sdkLoadedCount || 0) + 1;
        window.toy = {
          onContainerChange: function (cb) {
            cb({ safeArea: { top: 30, bottom: 12, left: 0, right: 0 } });
          },
          getContainerState: function () {
            return Promise.resolve({ safeArea: { top: 30, bottom: 12, left: 0, right: 0 } });
          }
        };
    """
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    unexpected_requests = []

    def handle_unexpected(route):
        unexpected_requests.append(route.request.url)
        route.abort()

    context.route("**/*", handle_unexpected)

    def handle_sdk(route):
        route.fulfill(status=200, content_type="application/javascript", body=sdk_js)

    def handle_host(route):
        if route.request.resource_type == "document":
            route.fulfill(status=200, content_type="text/html", body=html)
        else:
            unexpected_requests.append(route.request.url)
            route.abort()

    try:
        page = context.new_page()
        errors = []
        attach_error_collection(page, errors)
        sdk_requests = []
        page.on(
            "request",
            lambda req: sdk_requests.append(req.url)
            if req.url.startswith("https://s1.hdslb.com/") else None,
        )
        page.route("https://s1.hdslb.com/bfs/seed/toy/app/sdk/toy-sdk.js*", handle_sdk)
        page.route("https://toy-host.bilibili.com/**", handle_host)

        page.goto("https://toy-host.bilibili.com/toy/test/index.html", wait_until="load")
        page.wait_for_function(
            "window.__2048 && document.documentElement.style.getPropertyValue('--toy-sa-top') === '30px'",
            timeout=5000,
        )
        page.wait_for_timeout(100)
        assert sdk_requests == ["https://s1.hdslb.com/bfs/seed/toy/app/sdk/toy-sdk.js"]
        assert page.locator('script[src*="toy-sdk"]').count() == 1
        assert page.evaluate("window.__sdkLoadedCount") == 1
        assert page.evaluate("document.documentElement.style.getPropertyValue('--toy-sa-bottom')") == "12px"
        assert page.evaluate("getComputedStyle(document.body).paddingTop") == "30px"
        assert not unexpected_requests, unexpected_requests

        page.evaluate("window.__2048.setInstant(true)")
        start(page, "classic")
        set_board(page, grid_6([[2, 2]]))
        assert page.evaluate("window.__2048.move('left')") is True
        assert norm_grid(board(page))[0][0] == 4
        assert page.evaluate("window.__2048.board().length") == 6
        assert not errors, errors
    finally:
        context.close()


def test_no_external_requests(page, server_url):
    requests = []
    page.on("request", lambda req: requests.append(req.url))
    page.reload(wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    page.wait_for_load_state("networkidle")
    start(page, "classic")
    set_board(page, grid_6([[2, 2]]))
    page.keyboard.press("ArrowLeft")

    allowed_prefixes = (server_url, "data:", "blob:")
    external = [url for url in requests if not url.startswith(allowed_prefixes)]
    assert not external, external
    assert page.evaluate("Array.from(document.querySelectorAll('script[src]')).length") == 0
    assert page.locator('script[src*="toy-sdk"]').count() == 0
    assert norm_grid(board(page))[0][0] == 4


def test_file_url_opens(browser):
    context = browser.new_context(viewport={"width": 390, "height": 844})
    try:
        page = context.new_page()
        errors = []
        requests = []
        attach_error_collection(page, errors)
        page.on("request", lambda req: requests.append(req.url))
        file_url = INDEX_PATH.as_uri()
        page.goto(file_url, wait_until="load")
        page.wait_for_function("window.__2048 !== undefined")
        assert page.evaluate("window.__2048.getPage()") == "menu"
        assert page.title() == "2048 · 深空霓虹"
        page.evaluate("window.__2048.setInstant(true)")
        start(page)
        set_board(page, grid_6([[2, 2]]))
        page.keyboard.press("ArrowLeft")
        assert board(page)[0][0] == 4
        assert state(page)["score"] == 4
        b = board(page)
        assert len(b) == 6 and all(len(row) == 6 for row in b)
        assert page.locator(".cells .cell").count() == 36
        assert page.locator('script[src*="toy-sdk"]').count() == 0
        external = [u for u in requests if not (u.startswith("file:") or u.startswith("data:"))]
        assert not external, external
        assert not errors, errors
    finally:
        context.close()


def test_mobile_layout_and_swipe(mobile_page):
    page = mobile_page
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    start(page)
    set_board(page, grid_6([[2, 2]]))
    box = page.locator("[data-testid=board]").bounding_box()
    assert box is not None
    assert box["x"] >= 0 and box["x"] + box["width"] <= 390

    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.mouse.move(cx - 80, cy, steps=6)
    page.mouse.up()
    page.wait_for_timeout(200)
    assert board(page)[0][0] == 4


def test_capture_visual_snapshots(page, mobile_page, browser, server_url):
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    targets = []

    page.evaluate("window.__2048.setLanguage('zh')")
    page.evaluate("window.__2048.showPage('menu')")
    p1 = SCREENSHOT_DIR / "web_menu_desktop.png"
    page.screenshot(path=str(p1), full_page=True)
    targets.append(p1)

    start(page, "classic")
    set_board(page, SAMPLE_BOARD_6)
    page.evaluate("window.__2048.setRng(88)")
    for _ in range(3):
        page.evaluate("window.__2048.move(window.__2048.hintDir())")
    p2 = SCREENSHOT_DIR / "web_game_desktop.png"
    page.screenshot(path=str(p2), full_page=True)
    targets.append(p2)

    assert page.evaluate("window.__2048.hint()") is True
    p_hint = SCREENSHOT_DIR / "web_hint_desktop.png"
    page.screenshot(path=str(p_hint), full_page=True)
    targets.append(p_hint)

    start(page, "timed")
    set_board(page, grid_6([[64, 64, 32]]))
    page.evaluate("window.__2048.setScore(440)")
    page.evaluate("window.__2048.move('left')")
    page.evaluate("window.__2048.setTime(0)")
    page.wait_for_function(
        "window.__2048.getPage() === 'result' && window.__2048.state().status === 'win'",
        timeout=3000,
    )
    assert page.locator("#btn-result-revive").is_hidden()
    page.evaluate("document.getElementById('toast-stack').innerHTML = ''")
    page.evaluate("window.__2048.showPage('result')")
    p_timed_win = SCREENSHOT_DIR / "web_result_timed_win.png"
    page.screenshot(path=str(p_timed_win), full_page=True)
    targets.append(p_timed_win)

    mobile_page.evaluate("window.__2048.showPage('menu')")
    p3 = SCREENSHOT_DIR / "web_menu_mobile.png"
    mobile_page.screenshot(path=str(p3), full_page=True)
    targets.append(p3)

    start(mobile_page, "classic")
    set_board(mobile_page, SAMPLE_BOARD_6)
    p4 = SCREENSHOT_DIR / "web_game_mobile.png"
    mobile_page.screenshot(path=str(p4), full_page=True)
    targets.append(p4)

    context = browser.new_context(
        viewport={"width": 844, "height": 390},
        is_mobile=True,
        has_touch=True,
        device_scale_factor=2,
    )
    try:
        land = context.new_page()
        errors = []
        attach_error_collection(land, errors)
        land.goto(server_url, wait_until="load")
        land.wait_for_function("window.__2048 !== undefined")
        land.evaluate("window.__2048.setInstant(true)")
        p5 = SCREENSHOT_DIR / "web_menu_landscape.png"
        land.screenshot(path=str(p5), full_page=True)
        targets.append(p5)

        start(land, "classic")
        set_board(land, SAMPLE_BOARD_6)
        p6 = SCREENSHOT_DIR / "web_game_landscape.png"
        land.screenshot(path=str(p6), full_page=True)
        targets.append(p6)
        assert not errors, errors
    finally:
        context.close()

    for path in targets:
        assert path.exists() and path.stat().st_size > 5000, path


def test_narrow_and_landscape_layouts(browser, server_url):
    def assert_no_overflow(page, viewport, label=""):
        width, height = viewport
        metrics = page.evaluate(
            """() => ({
                sw: document.documentElement.scrollWidth,
                sh: document.documentElement.scrollHeight,
                bsw: document.body.scrollWidth,
                bsh: document.body.scrollHeight,
                iw: window.innerWidth,
                ih: window.innerHeight
            })"""
        )
        assert metrics["sw"] <= width and metrics["bsw"] <= width, (label, viewport, metrics)
        assert metrics["sh"] <= height and metrics["bsh"] <= height, (label, viewport, metrics)

    def assert_inside(page, selector, width, height):
        loc = page.locator(selector).first
        assert loc.is_visible(), (selector, "not visible")
        box = loc.bounding_box()
        assert box is not None and box["width"] > 0 and box["height"] > 0, (selector, box)
        assert box["x"] >= -0.5 and box["y"] >= -0.5, (selector, box, width, height)
        assert box["x"] + box["width"] <= width + 0.5, (selector, box, width, height)
        assert box["y"] + box["height"] <= height + 0.5, (selector, box, width, height)
        return box

    def assert_tile_metrics(page):
        max_diff = page.evaluate(
            """() => {
                const board = document.getElementById('board');
                const cells = board.querySelector('.cells');
                const bg = Array.from(cells.children).map(el => el.getBoundingClientRect());
                const cellW = cells.clientWidth;
                const gap = parseFloat(getComputedStyle(cells).columnGap) || 0;
                const expected = (cellW - gap * 5) / 6;
                let diff = 0;
                board.querySelectorAll('.tile').forEach(t => {
                    const r = Number(t.getAttribute('data-row'));
                    const c = Number(t.getAttribute('data-col'));
                    const tr = t.getBoundingClientRect();
                    const br = bg[r * 6 + c];
                    diff = Math.max(
                        diff,
                        Math.abs(tr.left - br.left),
                        Math.abs(tr.top - br.top),
                        Math.abs(tr.width - br.width),
                        Math.abs(tr.width - expected)
                    );
                });
                return diff;
            }"""
        )
        assert max_diff < 1.5, f"tile/--cell geometry mismatch: {max_diff}"

    def assert_props_fit(page, width, height):
        boxes = []
        for test_id in ("undo", "hint", "revive"):
            selector = f"[data-testid={test_id}]"
            box = assert_inside(page, selector, width, height)
            boxes.append(box)
            info = page.evaluate(
                """(sel) => {
                    const b = document.querySelector(sel);
                    const r = b.getBoundingClientRect();
                    return {
                        scrollW: b.scrollWidth,
                        clientW: b.clientWidth,
                        left: r.left,
                        right: r.right,
                        top: r.top,
                        bottom: r.bottom,
                        kids: Array.from(b.children).map(el => {
                            const k = el.getBoundingClientRect();
                            return { left: k.left, right: k.right, top: k.top, bottom: k.bottom };
                        })
                    };
                }""",
                selector,
            )
            assert info["scrollW"] <= info["clientW"] + 1, (selector, info)
            for kid in info["kids"]:
                assert kid["left"] >= info["left"] - 0.5 and kid["right"] <= info["right"] + 0.5, (selector, info)
                assert kid["top"] >= info["top"] - 0.5 and kid["bottom"] <= info["bottom"] + 0.5, (selector, info)
        for first, second in zip(boxes, boxes[1:]):
            assert first["x"] + first["width"] <= second["x"] + 1, boxes
        chip = page.locator("#mode-chip")
        chip_text = chip.inner_text()
        assert "{" not in chip_text and "}" not in chip_text, chip_text
        assert_inside(page, "#mode-chip", width, height)
        for test_id in ("undo", "hint", "revive"):
            assert "×∞" in page.inner_text(f"[data-testid={test_id}]")

    viewports = (
        (320, 568),
        (568, 320),
        (667, 375),
        (844, 390),
        (390, 430),
        (1366, 768),
        (1920, 1080),
    )
    for width, height in viewports:
        viewport = (width, height)
        context = browser.new_context(
            viewport={"width": width, "height": height},
            is_mobile=width <= 844,
            has_touch=width <= 844,
            device_scale_factor=1 if width >= 1000 else 2,
        )
        try:
            page = context.new_page()
            errors = []
            attach_error_collection(page, errors)
            page.goto(server_url, wait_until="load")
            page.wait_for_function("window.__2048 !== undefined")
            page.evaluate("window.__2048.setInstant(true); window.__2048.setLanguage('zh');")

            assert_no_overflow(page, viewport, "menu-zh")
            assert_inside(page, "[data-testid=settings]", width, height)
            assert_inside(page, "[data-testid=achievements]", width, height)

            start(page, "classic")
            assert_no_overflow(page, viewport, "game-classic-zh")
            assert_inside(page, "[data-testid=board]", width, height)
            assert_props_fit(page, width, height)
            assert_tile_metrics(page)

            start(page, "timed")
            assert_no_overflow(page, viewport, "game-timed-zh")
            assert_inside(page, "[data-testid=board]", width, height)
            assert_props_fit(page, width, height)
            assert_tile_metrics(page)

            start(page, "challenge")
            assert_no_overflow(page, viewport, "game-challenge-zh")
            assert "128" in page.inner_text("#mode-chip")

            start(page, "classic")
            set_board(page, dead_grid_6())
            page.keyboard.press("ArrowLeft")
            page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)
            assert_no_overflow(page, viewport, "result-loss-zh")
            assert_inside(page, "#btn-again", width, height)
            assert_inside(page, "#btn-result-menu", width, height)
            if page.locator("#btn-result-revive").is_visible():
                assert_inside(page, "#btn-result-revive", width, height)

            start(page, "classic")
            set_board(page, grid_6([[1024, 1024]]))
            assert page.evaluate("window.__2048.move('left')") is True
            page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)
            assert_no_overflow(page, viewport, "result-win-zh")
            assert_inside(page, "#btn-again", width, height)
            assert_inside(page, "#btn-result-menu", width, height)
            assert_inside(page, "#btn-result-revive", width, height)

            page.evaluate("window.__2048.showPage('settings')")
            assert_no_overflow(page, viewport, "settings-zh")
            assert_inside(page, "#btn-settings-back", width, height)

            page.evaluate("window.__2048.showPage('achievements')")
            assert_no_overflow(page, viewport, "achievements-zh")
            assert_inside(page, "#btn-ach-back", width, height)
            panel_bottom = page.locator(".ach-panel").bounding_box()
            back_box = page.locator("#btn-ach-back").bounding_box()
            assert panel_bottom["y"] + panel_bottom["height"] <= back_box["y"] + 1, (viewport, panel_bottom, back_box)

            if viewport in ((320, 568), (844, 390)):
                page.evaluate("window.__2048.setLanguage('en')")
                page.evaluate("window.__2048.showPage('menu')")
                assert_no_overflow(page, viewport, "menu-en")
                assert_inside(page, "[data-testid=settings]", width, height)
                assert_inside(page, "[data-testid=achievements]", width, height)

                start(page, "classic")
                assert_no_overflow(page, viewport, "game-classic-en")
                assert_props_fit(page, width, height)
                assert_tile_metrics(page)

                start(page, "timed")
                assert_no_overflow(page, viewport, "game-timed-en")
                assert_props_fit(page, width, height)

                set_board(page, dead_grid_6())
                page.evaluate("window.__2048.move('left')")
                page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)
                assert_no_overflow(page, viewport, "result-en")
                assert_inside(page, "#btn-again", width, height)
                assert_inside(page, "#btn-result-menu", width, height)
                if page.locator("#btn-result-revive").is_visible():
                    assert_inside(page, "#btn-result-revive", width, height)

                page.evaluate("window.__2048.showPage('settings')")
                assert_no_overflow(page, viewport, "settings-en")
                assert_inside(page, "#btn-settings-back", width, height)
                page.evaluate("window.__2048.showPage('achievements')")
                assert_no_overflow(page, viewport, "achievements-en")
                assert_inside(page, "#btn-ach-back", width, height)

            assert not errors, (viewport, errors)
        finally:
            context.close()


def test_win_continue_gating_and_no_dead_loop(page):
    page.evaluate("window.__2048.setInstant(false)")

    # 1) 挑战胜利不提供继续游戏；失败 revive 不清 pending endTimer。
    # 触发移动、pending 断言与失败 revive 放在同一同步 evaluate 内，规避 CPU 负载下 750ms 窗口竞态。
    start(page, "challenge")
    pending1 = page.evaluate(
        """grid => {
            window.__2048.setBoard(grid);
            window.__2048.move('left');
            const statusBefore = window.__2048.state().status;
            const pageBefore = window.__2048.getPage();
            const disabled = document.getElementById('btn-revive').disabled;
            const rv = window.__2048.revive();
            return {
                statusBefore,
                pageBefore,
                disabled,
                rv,
                statusAfter: window.__2048.state().status,
                pageAfter: window.__2048.getPage(),
            };
        }""",
        grid_6([[64, 64]]),
    )
    assert pending1["statusBefore"] == "win"
    assert pending1["pageBefore"] == "game"
    assert pending1["disabled"] is True
    assert pending1["rv"] is False
    assert pending1["statusAfter"] == "win"
    assert pending1["pageAfter"] == "game"
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=5000)
    assert not page.locator("#btn-result-revive").is_visible()
    assert not page.locator("#result-revive-hint").is_visible()
    assert page.evaluate("window.__2048.revive()") is False
    assert state(page)["status"] == "win"

    layout_info = page.evaluate(
        """() => {
            const card = document.getElementById('result-card');
            const btns = Array.from(card.querySelectorAll('button')).filter(b => {
                const r = b.getBoundingClientRect();
                return getComputedStyle(b).display !== 'none' && !b.hidden && r.width > 0 && r.height > 0;
            }).map(b => {
                const r = b.getBoundingClientRect();
                return { id: b.id, l: r.left, r: r.right, t: r.top, b: r.bottom };
            });
            const stats = document.querySelector('.result-stats').getBoundingClientRect();
            const actions = document.querySelector('.result-actions').getBoundingClientRect();
            const cr = card.getBoundingClientRect();
            return { btns, gapAfterStats: actions.top - stats.bottom, cardBottom: cr.bottom, vh: window.innerHeight };
        }"""
    )
    assert [b["id"] for b in layout_info["btns"]] == ["btn-again", "btn-result-menu"]
    assert layout_info["gapAfterStats"] < 40, layout_info
    assert layout_info["cardBottom"] <= layout_info["vh"] + 1, layout_info
    for i, b1 in enumerate(layout_info["btns"]):
        for b2 in layout_info["btns"][i + 1:]:
            ow = min(b1["r"], b2["r"]) - max(b1["l"], b2["l"])
            oh = min(b1["b"], b2["b"]) - max(b1["t"], b2["t"])
            assert ow <= 1.5 or oh <= 1.5, (b1, b2)

    # 2) 限时胜利（超时达标 & 提前死局达标）均不提供继续。
    start(page, "timed")
    page.evaluate("window.__2048.setScore(500); window.__2048.setTime(0.05)")
    page.wait_for_function("window.__2048.state().status === 'win'", timeout=3000)
    assert page.locator("#btn-revive").is_disabled()
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)
    assert not page.locator("#btn-result-revive").is_visible()
    assert page.evaluate("window.__2048.revive()") is False
    assert state(page)["status"] == "win"

    start(page, "timed")
    page.evaluate("window.__2048.setScore(500); window.__2048.setTime(40)")
    set_board(page, dead_grid_6())
    assert page.evaluate("window.__2048.move('left')") is False
    page.wait_for_function(
        "window.__2048.getPage() === 'result' && window.__2048.state().status === 'win'",
        timeout=3000,
    )
    assert not page.locator("#btn-result-revive").is_visible()
    assert page.evaluate("window.__2048.revive()") is False
    assert state(page)["status"] == "win"

    # 3) 经典胜利且可移动：正常提供继续游戏，不删块、不改步数/分数，不重复触发胜利。
    start(page, "classic")
    set_board(page, grid_6([[1024, 1024]]))
    page.evaluate("window.__2048.move('left')")
    assert state(page)["status"] == "win"
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)
    assert page.locator("#btn-result-revive").is_visible()
    assert "继续游戏" in page.inner_text("#btn-result-revive")

    page.evaluate("window.__2048.setLanguage('en')")
    assert page.inner_text("#result-revive-label") == "Keep Going"
    assert page.locator("#result-revive-count").is_hidden()
    page.evaluate("window.__2048.setLanguage('zh')")
    assert page.inner_text("#result-revive-label") == "继续游戏"

    win_board = board(page)
    win_moves = state(page)["moves"]
    win_score = state(page)["score"]
    page.locator("#btn-result-revive").click()
    page.wait_for_function("window.__2048.state().status === 'playing'", timeout=1000)
    assert state(page)["keepPlaying"] is True
    assert board(page) == win_board
    assert state(page)["moves"] == win_moves
    assert state(page)["score"] == win_score
    assert page.locator("#btn-revive").is_disabled()

    assert page.evaluate("window.__2048.move(window.__2048.hintDir())") is True
    assert state(page)["moves"] == win_moves + 1
    assert state(page)["status"] == "playing"
    assert state(page)["keepPlaying"] is True

    # 4) 经典胜利但恰好死盘：不提供继续、revive 返回 False 且保留 pending 跳转。
    start(page, "classic")
    win_dead_board = [
        [1024, 1024, 2, 4, 8, 16],
        [128, 256, 128, 256, 128, 256],
        [256, 128, 256, 128, 256, 128],
        [128, 256, 128, 256, 128, 256],
        [256, 128, 256, 128, 256, 128],
        [128, 256, 128, 256, 128, 256],
    ]
    pending4 = page.evaluate(
        """grid => {
            window.__2048.setBoard(grid);
            window.__2048.move('left');
            return {
                status: window.__2048.state().status,
                page: window.__2048.getPage(),
                nonEmpty: window.__2048.board().flat().filter(v => !!v).length,
                hint: window.__2048.hintDir(),
                disabled: document.getElementById('btn-revive').disabled,
                rv: window.__2048.revive(),
                pageAfter: window.__2048.getPage(),
                statusAfter: window.__2048.state().status,
            };
        }""",
        win_dead_board,
    )
    assert pending4["status"] == "win", pending4
    assert pending4["nonEmpty"] == 36, pending4
    assert pending4["hint"] is None
    assert pending4["page"] == "game"
    assert pending4["disabled"] is True
    assert pending4["rv"] is False
    assert pending4["pageAfter"] == "game"
    assert pending4["statusAfter"] == "win"
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=5000)
    assert not page.locator("#btn-result-revive").is_visible()
    assert page.evaluate("window.__2048.revive()") is False
    assert state(page)["status"] == "win"

    # 5) game_over 英文复活按钮口径：Revive + ×∞。
    page.evaluate("window.__2048.setInstant(true)")
    start(page, "classic")
    set_board(page, dead_grid_6())
    page.evaluate("window.__2048.move('left')")
    assert state(page)["status"] == "game_over"
    page.evaluate("window.__2048.setLanguage('en')")
    assert page.locator("#btn-result-revive").is_visible()
    assert page.inner_text("#result-revive-label") == "Revive"
    assert page.locator("#result-revive-count").is_visible()
    assert page.inner_text("#result-revive-count") == "×∞"
    page.evaluate("window.__2048.setLanguage('zh')")


def test_sparse_revive_refill_and_max_tile(page):
    start(page, "timed")
    set_board(page, grid_6([[512, 0, 512]]))
    assert state(page)["maxTile"] == 512
    assert tile_count(board(page)) == 2
    page.evaluate("window.__2048.setScore(0); window.__2048.setTime(0.05)")
    page.wait_for_function(
        "window.__2048.state().status === 'game_over' && window.__2048.getPage() === 'result'",
        timeout=3000,
    )
    assert state(page)["maxTile"] == 512

    assert page.evaluate("window.__2048.revive()") is True
    st = state(page)
    assert st["status"] == "playing"
    assert st["page"] == "game"
    vals = flat_values(board(page))
    assert len(vals) == 2 and sorted(vals) == [2, 2], board(page)
    assert st["maxTile"] == 2
    assert page.evaluate("window.__2048.hintDir()") in DIRECTIONS

    # 再次正常超时结束：结算页最大方块反映真实盘面，本局总局数仍为 1。
    page.evaluate("window.__2048.setScore(0); window.__2048.setTime(0.05)")
    page.wait_for_function(
        "window.__2048.state().status === 'game_over' && window.__2048.getPage() === 'result'",
        timeout=3000,
    )
    assert state(page)["maxTile"] == 2
    assert int(page.inner_text("#result-max")) == 2
    assert data(page)["total_games"] == 1


def check_toasts_clear(page, min_count=1, min_desc=None, label=None):
    res = page.evaluate(
        """() => {
            const sels = ['#btn-pause', '#btn-back', '.score-box', '.props .prop', '#mode-chip'];
            const controls = [];
            for (const sel of sels) {
                document.querySelectorAll(sel).forEach(el => {
                    const r = el.getBoundingClientRect();
                    if (r.width > 0 && r.height > 0) controls.push({ sel, r });
                });
            }
            const out = [];
            const stack = document.getElementById('toast-stack');
            const stackDisplay = getComputedStyle(stack).display;
            const toasts = Array.from(document.querySelectorAll('#toast-stack .toast'))
                .filter(t => getComputedStyle(t).display !== 'none' && !t.classList.contains('out'));
            let descCount = 0;
            for (const t of toasts) {
                const r = t.getBoundingClientRect();
                if (t.querySelector('.toast-desc')) descCount += 1;
                if (r.left < -1 || r.right > window.innerWidth + 1 || r.top < -1 || r.bottom > window.innerHeight + 1) {
                    out.push({
                        kind: 'offscreen', left: r.left, right: r.right, top: r.top, bottom: r.bottom,
                        vw: window.innerWidth, vh: window.innerHeight,
                    });
                }
                for (const c of controls) {
                    const ow = Math.min(r.right, c.r.right) - Math.max(r.left, c.r.left);
                    const oh = Math.min(r.bottom, c.r.bottom) - Math.max(r.top, c.r.top);
                    if (ow > 1.5 && oh > 1.5) out.push({ kind: c.sel, ow, oh, top: r.top, bottom: r.bottom });
                }
            }
            return { stackDisplay, count: toasts.length, descCount, out };
        }"""
    )
    assert res["out"] == [], (label, res)
    if min_count is not None:
        assert res["count"] >= min_count, (label, res)
    if min_desc is not None:
        assert res["descCount"] >= min_desc, (label, res)
    return res


def test_score_label_and_toast_clear_of_controls(browser, server_url):
    viewports = [
        (1280, 800), (1366, 768), (1280, 640),
        (390, 844), (844, 390), (390, 430),
        (320, 568), (320, 480), (568, 300),
    ]
    for vw, vh in viewports:
        context = browser.new_context(
            viewport={"width": vw, "height": vh},
            is_mobile=vw <= 900,
            has_touch=vw <= 900,
        )
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda exc, e=errors: e.append(str(exc)))
        page.on("console", lambda msg, e=errors: e.append(msg.text) if msg.type == "error" else None)
        try:
            page.goto(server_url)
            page.evaluate("localStorage.clear()")
            page.reload()
            page.wait_for_function("!!window.__2048")
            page.evaluate("window.__2048.setInstant(true)")
            start(page, "classic")

            gaps = page.evaluate(
                """() => Array.from(document.querySelectorAll('.score-box')).map(box => {
                    const b = box.getBoundingClientRect();
                    const l = box.querySelector('.score-label').getBoundingClientRect();
                    const cs = getComputedStyle(box, '::before');
                    const barBottom = b.top + parseFloat(cs.top) + parseFloat(cs.height);
                    return l.top - barBottom;
                })"""
            )
            assert len(gaps) == 2
            assert all(g >= 3 for g in gaps), (vw, vh, gaps)

            set_board(page, SAMPLE_BOARD_6)
            page.evaluate("for (let i = 0; i < 4; i++) { window.__2048.hint(); }")
            page.wait_for_timeout(320)
            res1 = check_toasts_clear(page, min_count=1)
            assert res1["stackDisplay"] != "none", (vw, vh, res1)

            # 连发 14 条提示 toast 压力测试（叠加前一批仍在生命期内的 toast）。
            page.evaluate("for (let i = 0; i < 14; i++) { window.__2048.hint(); }")
            page.wait_for_timeout(320)
            check_toasts_clear(page, min_count=1)

            # 两条带描述文字的两行成就 toast 叠加 hint toast。
            page.evaluate("document.getElementById('toast-stack').innerHTML = ''")
            start(page, "classic")
            set_board(page, grid_6([[128, 128]]))
            page.evaluate("window.__2048.move('left'); window.__2048.hint();")
            page.wait_for_timeout(350)
            res3 = check_toasts_clear(page, min_count=2, min_desc=1, label=(vw, vh))
            assert res3["stackDisplay"] != "none", (vw, vh, res3)

            # 暂停遮罩打开时 toast 立即隐藏，恢复后重新显示且仍零重叠。
            page.locator("#btn-pause").click()
            page.wait_for_function("!document.getElementById('pause-overlay').hidden")
            assert page.locator("#pause-overlay").is_visible()
            assert page.evaluate("getComputedStyle(document.getElementById('toast-stack')).display") == "none"
            assert not page.locator("#toast-stack").is_visible()

            page.locator("#btn-resume").click()
            page.wait_for_function("document.getElementById('pause-overlay').hidden")
            assert page.evaluate("getComputedStyle(document.getElementById('toast-stack')).display") != "none"
            page.evaluate("window.__2048.hint()")
            page.wait_for_timeout(300)
            res_after = check_toasts_clear(page, min_count=1, label=(vw, vh))
            assert res_after["stackDisplay"] != "none", (vw, vh, res_after)
            assert not errors, (vw, vh, errors)
        finally:
            context.close()


def test_safe_area_bounds_race_and_dynamic_toast(browser, server_url):
    # a) 上限 120px 与非法 safeArea 载荷忽略。
    context = browser.new_context(viewport={"width": 1440, "height": 1200})
    context.add_init_script(
        script="""
        window.toy = {
          onContainerChange: function (cb) { window.__pushSa = cb; },
          getContainerState: function () {
            return Promise.resolve({ safeArea: { top: 10, bottom: 0, left: 0, right: 0 } });
          }
        };
        """
    )
    try:
        page = context.new_page()
        errors = []
        attach_error_collection(page, errors)
        page.goto(server_url, wait_until="load")
        page.wait_for_function("!!(window.__2048 && window.__pushSa)")
        page.wait_for_function("getComputedStyle(document.body).paddingTop === '10px'")
        page.evaluate("window.__2048.setInstant(true)")
        start(page, "classic")

        page.evaluate(
            "window.__pushSa({ safeArea: { top: 9999, bottom: '9999px', left: 0, right: 0 } })"
        )
        assert page.evaluate(
            "getComputedStyle(document.documentElement).getPropertyValue('--toy-sa-top').trim()"
        ) == "120px"
        assert page.evaluate("getComputedStyle(document.body).paddingTop") == "120px"
        b = page.locator("#board").bounding_box()
        assert b is not None and b["width"] > 100 and b["height"] > 100, b
        assert abs(b["width"] - b["height"]) < 1.5, b
        assert b["y"] >= -0.5 and b["y"] + b["height"] <= 1200 + 0.5, b
        for pid in ("undo", "hint", "revive"):
            pb = page.locator(f"[data-testid={pid}]").bounding_box()
            assert pb is not None and pb["y"] >= 0 and pb["y"] + pb["height"] <= 1200, (pid, pb)

        page.evaluate("window.__pushSa({ foo: 1 })")
        page.evaluate("window.__pushSa(null)")
        page.evaluate("window.__pushSa({ safeArea: 'bad' })")
        assert page.evaluate("getComputedStyle(document.body).paddingTop") == "120px"
        assert page.evaluate("getComputedStyle(document.body).paddingBottom") == "120px"

        page.evaluate("window.__pushSa({ safeArea: { top: 0 } })")
        assert page.evaluate("getComputedStyle(document.body).paddingTop") == "0px"
        assert not errors, errors
    finally:
        context.close()

    # b) 慢 getContainerState 初始快照不能覆盖更新的 onContainerChange 推送。
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    context.add_init_script(
        script="""
        window.toy = {
          onContainerChange: function (cb) {
            window.__pushSaSlow = cb;
            cb({ safeArea: { top: 24, bottom: 0, left: 0, right: 0 } });
            setTimeout(function () { cb({ safeArea: { top: 24, bottom: 0, left: 0, right: 0 } }); }, 50);
            setTimeout(function () { cb({ safeArea: { top: 5, bottom: 0, left: 0, right: 0 } }); }, 100);
          },
          getContainerState: function () {
            return new Promise(function (resolve) {
              setTimeout(function () { resolve({ safeArea: { top: 24, bottom: 0, left: 0, right: 0 } }); }, 400);
            });
          }
        };
        """
    )
    try:
        page = context.new_page()
        errors = []
        attach_error_collection(page, errors)
        page.goto(server_url, wait_until="load")
        page.wait_for_function("window.__2048 !== undefined")
        page.wait_for_timeout(200)
        assert page.evaluate("getComputedStyle(document.body).paddingTop") == "5px"
        page.wait_for_timeout(550)
        assert page.evaluate("getComputedStyle(document.body).paddingTop") == "5px"
        assert page.evaluate(
            "document.documentElement.style.getPropertyValue('--toy-sa-top')"
        ) == "5px"
        assert not errors, errors
    finally:
        context.close()

    # c) 安全区收缩后已存在的 Toast 立即重排，不压顶部 HUD。
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        is_mobile=True,
        has_touch=True,
    )
    context.add_init_script(
        script="""
        window.toy = {
          onContainerChange: function (cb) { window.__pushSaShrink = cb; },
          getContainerState: function () {
            return Promise.resolve({ safeArea: { top: 0, bottom: 0, left: 0, right: 0 } });
          }
        };
        """
    )
    try:
        page = context.new_page()
        errors = []
        attach_error_collection(page, errors)
        page.goto(server_url, wait_until="load")
        page.wait_for_function("!!(window.__2048 && window.__pushSaShrink)")
        page.evaluate("window.__2048.setInstant(true)")
        start(page, "classic")
        set_board(page, SAMPLE_BOARD_6)

        page.evaluate(
            "window.__pushSaShrink({ safeArea: { top: 120, bottom: 0, left: 0, right: 0 } })"
        )
        assert page.evaluate("window.__2048.hint()") is True
        page.wait_for_timeout(300)

        metrics = page.evaluate(
            """() => {
                window.__pushSaShrink({ safeArea: { top: 0, bottom: 0, left: 0, right: 0 } });
                const gr = document.querySelector('.game-top').getBoundingClientRect();
                const toasts = Array.from(document.querySelectorAll('#toast-stack .toast'))
                    .filter(t => getComputedStyle(t).display !== 'none' && !t.classList.contains('out'));
                let maxOverlap = 0;
                for (const t of toasts) {
                    const r = t.getBoundingClientRect();
                    const ow = Math.max(0, Math.min(r.right, gr.right) - Math.max(r.left, gr.left));
                    const oh = Math.max(0, Math.min(r.bottom, gr.bottom) - Math.max(r.top, gr.top));
                    maxOverlap = Math.max(maxOverlap, ow * oh);
                }
                return {
                    count: toasts.length,
                    maxOverlap,
                    paddingTop: getComputedStyle(document.body).paddingTop,
                };
            }"""
        )
        assert metrics["count"] >= 1, metrics
        assert metrics["paddingTop"] == "0px", metrics
        assert metrics["maxOverlap"] <= 1.5, metrics
        assert not errors, errors
    finally:
        context.close()


def test_lookalike_domains_never_inject_sdk(browser):
    urls = [
        "https://evilbilibili.com/toy/test/",
        "https://notbilibili.com/toy/test/",
        "https://bilibili.com.evil.com/toy/test/",
        "https://user.github.io/toy/test/",
        "http://localhost:18765/toy/test/",
    ]
    html = INDEX_PATH.read_text(encoding="utf-8")
    for url in urls:
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        try:
            requests_seen = []
            aborted = []

            def handle(route):
                u = route.request.url
                requests_seen.append(u)
                if route.request.resource_type == "document":
                    route.fulfill(status=200, content_type="text/html", body=html)
                else:
                    if not u.startswith("data:"):
                        aborted.append(u)
                    route.abort()

            context.route("**/*", handle)
            page = context.new_page()
            errors = []
            attach_error_collection(page, errors)
            page.goto(url, wait_until="load")
            page.wait_for_function("window.__2048 !== undefined")
            assert page.locator('script[src*="toy-sdk"]').count() == 0
            assert page.evaluate("Array.from(document.querySelectorAll('script[src]')).length") == 0
            sdk_reqs = [u for u in requests_seen if "hdslb.com" in u]
            assert sdk_reqs == [], (url, sdk_reqs)
            assert aborted == [], (url, aborted)
            assert not page.evaluate("typeof window.toy !== 'undefined'"), url

            page.evaluate("window.__2048.setInstant(true)")
            start(page, "classic")
            set_board(page, grid_6([[2, 2]]))
            assert page.evaluate("window.__2048.move('left')") is True
            assert norm_grid(board(page))[0][0] == 4
            assert not errors, (url, errors)
        finally:
            context.close()


def test_hint_rng_purity_and_timer_reset(page):
    # a) hint 严格不消耗 RNG：setRng 后 20 次 hint 与 0 次 hint 的后续移动结果完全一致。
    start(page, "classic")
    set_board(page, SAMPLE_BOARD_6)
    page.evaluate("window.__2048.setRng(4242)")
    d0 = page.evaluate("window.__2048.hintDir()")
    assert d0 in DIRECTIONS
    assert page.evaluate("d => window.__2048.move(d)", d0) is True
    board_a = board(page)
    score_a = state(page)["score"]

    start(page, "classic")
    set_board(page, SAMPLE_BOARD_6)
    page.evaluate("window.__2048.setRng(4242)")
    for _ in range(20):
        assert page.evaluate("window.__2048.hint()") is True
    d1 = page.evaluate("window.__2048.hintDir()")
    assert d1 == d0
    assert page.evaluate("d => window.__2048.move(d)", d1) is True
    assert board(page) == board_a
    assert state(page)["score"] == score_a

    # b) 重复提示重置隐藏计时：旧定时器不能提前清掉新箭头。
    assert page.evaluate("window.__2048.hint()") is True
    page.wait_for_timeout(1200)
    assert page.evaluate("window.__2048.hint()") is True
    page.wait_for_timeout(800)
    arrow_cls = page.locator("#hint-arrow").get_attribute("class") or ""
    assert "show" in arrow_cls.split(), "hint arrow cleared by stale timer before 1800ms elapsed"


def test_cross_page_timer_and_pending_guard(page):
    # a) 非 game 页不扣限时时间。
    page.evaluate("window.__2048.setInstant(true)")
    start(page, "timed")
    page.evaluate("window.__2048.setTime(5); window.__2048.showPage('settings')")
    page.wait_for_timeout(1200)
    st = state(page)
    assert st["timeRemaining"] == 5
    assert st["status"] == "playing"
    assert page.evaluate("window.__2048.getPage()") == "settings"
    assert not page.locator("#pause-overlay").is_visible()

    # 暂停中切到非 game 页也不残留暂停弹窗。
    start(page, "classic")
    page.keyboard.press("Escape")
    assert state(page)["status"] == "paused"
    assert page.locator("#pause-overlay").is_visible()
    assert page.evaluate("window.__2048.showPage('settings')") is True
    assert not page.locator("#pause-overlay").is_visible()
    assert page.evaluate("document.getElementById('stage').inert") is False

    # b) pending 胜利切到 settings 不被旧 endTimer 强拉回 result。
    page.evaluate("window.__2048.setInstant(false)")
    start(page, "challenge")
    pending_b = page.evaluate(
        """grid => {
            window.__2048.setBoard(grid);
            window.__2048.move('left');
            const before = { status: window.__2048.state().status, page: window.__2048.getPage() };
            const ok = window.__2048.showPage('settings');
            return { before, ok };
        }""",
        grid_6([[64, 64]]),
    )
    assert pending_b["before"] == {"status": "win", "page": "game"}
    assert pending_b["ok"] is True
    page.wait_for_timeout(1000)
    assert page.evaluate("window.__2048.getPage()") == "settings"
    assert state(page)["status"] == "win"
    assert not page.locator("#pause-overlay").is_visible()

    # c) pending 胜利/失败切到 menu 同样不被拉回 result。
    start(page, "challenge")
    pending_c1 = page.evaluate(
        """grid => {
            window.__2048.setBoard(grid);
            window.__2048.move('left');
            const before = { status: window.__2048.state().status, page: window.__2048.getPage() };
            const ok = window.__2048.showPage('menu');
            return { before, ok };
        }""",
        grid_6([[64, 64]]),
    )
    assert pending_c1["before"] == {"status": "win", "page": "game"}
    assert pending_c1["ok"] is True
    page.wait_for_timeout(1200)
    assert page.evaluate("window.__2048.getPage()") == "menu"

    start(page, "classic")
    pending_c2 = page.evaluate(
        """grid => {
            window.__2048.setBoard(grid);
            window.__2048.move('left');
            const before = { status: window.__2048.state().status, page: window.__2048.getPage() };
            const ok = window.__2048.showPage('menu');
            return { before, ok };
        }""",
        dead_grid_6(),
    )
    assert pending_c2["before"] == {"status": "game_over", "page": "game"}
    assert pending_c2["ok"] is True
    page.wait_for_timeout(1000)
    assert page.evaluate("window.__2048.getPage()") == "menu"

    page.evaluate("window.__2048.setInstant(true)")
