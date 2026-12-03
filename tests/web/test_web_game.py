# -*- coding: utf-8 -*-
# @Function: 网页版 2048 端到端测试 / Web 2048 end-to-end tests

import os
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_WEB_TESTS") != "1",
    reason="set RUN_WEB_TESTS=1 to run browser tests",
)

SCREENSHOT_DIR = Path(__file__).resolve().parents[1] / "screenshots"


def state(page):
    return page.evaluate("window.__2048.state()")


def board(page):
    return page.evaluate("window.__2048.board()")


def start(page, mode="classic"):
    page.evaluate("mode => window.__2048.start(mode)", mode)


def set_board(page, grid):
    page.evaluate("grid => window.__2048.setBoard(grid)", grid)


def test_initial_menu(page, server_url):
    assert page.evaluate("window.__2048.getPage()") == "menu"
    assert page.locator("[data-testid=mode-classic]").is_visible()
    assert page.locator("[data-testid=mode-timed]").is_visible()
    assert page.locator("[data-testid=mode-challenge]").is_visible()
    assert page.title().strip()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def test_merge_undo_and_double_merge(page):
    start(page)
    set_board(page, [[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.evaluate("window.__2048.setScore(0)")
    page.keyboard.press("ArrowLeft")

    assert board(page)[0][0] == 4
    assert state(page)["score"] == 4

    page.locator("[data-testid=undo]").click()
    assert board(page)[0][0] == 2
    assert board(page)[0][1] == 2
    assert state(page)["score"] == 0
    assert state(page)["undoLeft"] == 2

    set_board(page, [[2, 2, 2, 2], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.evaluate("window.__2048.setScore(0)")
    page.keyboard.press("ArrowLeft")
    assert board(page)[0][:2] == [4, 4]
    assert state(page)["score"] == 8


def test_clean_removes_smallest(page):
    start(page)
    set_board(page, [[2, 4, 8, 16], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.locator("[data-testid=clean]").click()

    flat = [v for row in board(page) for v in row if v is not None]
    assert 2 not in flat
    assert state(page)["cleanLeft"] == 0


def test_undo_limit_is_three(page):
    start(page)
    for expected in (2, 1, 0):
        set_board(page, [[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
        page.keyboard.press("ArrowLeft")
        page.locator("[data-testid=undo]").click()
        assert state(page)["undoLeft"] == expected

    set_board(page, [[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.keyboard.press("ArrowLeft")
    page.evaluate("window.__2048.undo()")
    assert state(page)["undoLeft"] == 0


def test_timed_win_reaches_result(page):
    start(page, "timed")
    page.evaluate("window.__2048.setScore(500)")
    page.evaluate("window.__2048.setTime(0.05)")
    page.wait_for_function("window.__2048.state().status === 'win'", timeout=3000)
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=5000)
    assert page.locator("[data-testid=result-score]").is_visible()


def test_timed_loss(page):
    start(page, "timed")
    page.evaluate("window.__2048.setScore(0)")
    page.evaluate("window.__2048.setTime(0.05)")
    page.wait_for_function("window.__2048.state().status === 'game_over'", timeout=3000)


def test_challenge_win(page):
    start(page, "challenge")
    set_board(page, [[64, 64, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.evaluate("window.__2048.setScore(0)")
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("window.__2048.state().status === 'win'", timeout=3000)
    assert state(page)["maxTile"] == 128


def test_achievement_unlocks_and_persists(page):
    start(page)
    set_board(page, [[64, 64, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.keyboard.press("ArrowLeft")
    page.wait_for_function(
        "window.__2048.data().achievements.includes('first_128')", timeout=3000
    )

    page.evaluate("window.__2048.showPage('achievements')")
    assert "已达成" in page.locator("body").inner_text()


def test_settings_language_and_reset(page):
    page.locator("[data-testid=settings]").click()
    page.wait_for_function("window.__2048.getPage() === 'settings'")
    page.locator("[data-testid=language-toggle]").click()

    assert page.evaluate("document.documentElement.lang") == "en"
    assert "Settings" in page.locator("body").inner_text()
    assert page.locator("[data-page=settings]").get_attribute("aria-label") == "Settings"
    page.reload(wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    assert page.evaluate("window.__2048.data().settings.language") == "en"

    page.evaluate("window.__2048.showPage('settings')")
    page.locator("[data-testid=reset-data]").click()
    page.locator("#btn-confirm-reset").click()
    assert page.evaluate("window.__2048.data().high_score") == 0
    assert page.evaluate("window.__2048.data().achievements.length") == 0


def test_pause_overlay_and_timer(page):
    start(page, "timed")
    page.wait_for_timeout(250)
    page.keyboard.press("Escape")
    assert page.locator("#pause-overlay").is_visible()
    assert page.evaluate("document.getElementById('stage').inert") is True
    first = state(page)["timeRemaining"]
    page.wait_for_timeout(700)
    assert state(page)["timeRemaining"] == first
    page.get_by_role("button", name=re.compile("继续|Resume")).click()
    page.wait_for_timeout(1200)
    assert state(page)["timeRemaining"] < first
    assert page.evaluate("document.getElementById('stage').inert") is False


def test_revive_after_game_over(page):
    start(page)
    set_board(page, [[2, 4, 2, 4], [4, 2, 4, 2], [2, 4, 2, 4], [4, 2, 4, 2]])
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)
    before = sum(1 for row in board(page) for v in row if v is not None)

    page.locator("[data-testid=result-revive]").click()
    page.wait_for_function("!document.querySelector('#ad-overlay').hidden", timeout=1000)
    page.wait_for_function("window.__2048.state().status === 'playing'", timeout=5000)
    after = sum(1 for row in board(page) for v in row if v is not None)
    assert after == before - 2
    assert state(page)["reviveUsed"] is True
    assert page.evaluate("window.__2048.data().ad_stats.daily_ad_count") == 1


def test_challenge_revive_grants_extra_moves(page):
    start(page, "challenge")
    set_board(page, [[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.evaluate("window.__2048.setMoves(50)")
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("window.__2048.state().status === 'game_over'", timeout=3000)
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)

    page.locator("[data-testid=result-revive]").click()
    page.wait_for_function("!document.querySelector('#ad-overlay').hidden", timeout=1000)
    page.wait_for_function("window.__2048.state().status === 'playing'", timeout=5000)
    assert state(page)["moves"] == 40

    set_board(page, [[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.keyboard.press("ArrowLeft")
    page.wait_for_timeout(200)
    assert board(page)[0][0] == 4
    assert state(page)["moves"] == 41
    assert state(page)["status"] == "playing"


def test_challenge_revive_keeps_lower_move_count(page):
    start(page, "challenge")
    page.evaluate("window.__2048.setMoves(20)")
    set_board(page, [[2, 4, 2, 4], [4, 2, 4, 2], [2, 4, 2, 4], [4, 2, 4, 2]])
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("window.__2048.state().status === 'game_over'", timeout=3000)
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)

    page.locator("[data-testid=result-revive]").click()
    page.wait_for_function("!document.querySelector('#ad-overlay').hidden", timeout=1000)
    page.wait_for_function("window.__2048.state().status === 'playing'", timeout=5000)
    assert state(page)["moves"] == 20


def test_cancel_revive_ad_returns_to_result(page):
    start(page)
    page.evaluate("window.__2048.setInstant(false)")
    set_board(page, [[2, 4, 2, 4], [4, 2, 4, 2], [2, 4, 2, 4], [4, 2, 4, 2]])
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("window.__2048.state().status === 'game_over'", timeout=3000)

    page.evaluate("document.querySelector('#btn-revive').click()")
    page.wait_for_function("!document.querySelector('#ad-overlay').hidden", timeout=1000)
    assert page.evaluate("window.__2048.getPage()") == "game"

    page.locator("#btn-ad-cancel").click()
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)
    assert page.locator("#ad-overlay").is_hidden()


def test_settings_sound_music_toggles_persist(page):
    page.evaluate("window.__2048.showPage('settings')")
    page.locator("#toggle-sound").click()
    page.locator("#toggle-music").click()
    assert page.evaluate("window.__2048.data().settings.sound_enabled") is False
    assert page.evaluate("window.__2048.data().settings.music_enabled") is False

    page.reload(wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    assert page.evaluate("window.__2048.data().settings.sound_enabled") is False
    assert page.evaluate("window.__2048.data().settings.music_enabled") is False


def test_result_stats_and_new_record(page):
    start(page, "challenge")
    set_board(page, [[64, 64, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.evaluate("window.__2048.setScore(100)")
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)

    assert page.inner_text("#result-score") == "228"
    assert page.inner_text("#result-max") == "128"
    assert page.inner_text("#result-moves") == "1"
    assert page.inner_text("#result-mode") == "挑战模式"
    assert page.locator("#record-badge").is_visible()
    assert page.evaluate("window.__2048.data().high_score") == 228
    assert page.evaluate("window.__2048.data().total_games") == 1


def test_high_score_persists_after_reload(page):
    start(page, "challenge")
    set_board(page, [[64, 64, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.evaluate("window.__2048.setScore(100)")
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)

    page.reload(wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    assert page.evaluate("window.__2048.data().high_score") == 228
    assert page.inner_text("[data-testid=menu-best]") == "228"


def test_restart_from_pause_and_back_to_menu(page):
    start(page)
    set_board(page, [[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.keyboard.press("ArrowLeft")
    page.keyboard.press("Escape")
    page.locator("#btn-restart").click()
    assert state(page)["status"] == "playing"
    assert state(page)["score"] == 0
    assert sum(1 for row in board(page) for v in row if v is not None) == 2

    page.locator("#btn-back").click()
    assert page.evaluate("window.__2048.getPage()") == "menu"


def test_corrupt_storage_falls_back(page):
    page.evaluate("localStorage.setItem('2048_web_v1', '{bad json')")
    page.reload(wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    assert page.evaluate("window.__2048.getPage()") == "menu"
    assert page.evaluate("window.__2048.data().high_score") == 0


def test_no_external_requests(page, server_url):
    requests = []
    page.on("request", lambda req: requests.append(req.url))
    page.reload(wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    external = [url for url in requests if not url.startswith(server_url) and not url.startswith("data:")]
    assert not external, external


def test_file_url_opens(browser):
    context = browser.new_context()
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    file_url = (Path(__file__).resolve().parents[2] / "web" / "index.html").as_uri()
    page.goto(file_url, wait_until="load")
    page.wait_for_function("window.__2048 !== undefined")
    assert page.evaluate("window.__2048.getPage()") == "menu"
    page.evaluate("window.__2048.setInstant(true)")
    start(page)
    set_board(page, [[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
    page.keyboard.press("ArrowLeft")
    assert board(page)[0][0] == 4
    assert not errors, errors
    context.close()


def test_mobile_layout_and_swipe(mobile_page):
    page = mobile_page
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    start(page)
    set_board(page, [[2, 2, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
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
    page.screenshot(path=str(SCREENSHOT_DIR / "web_menu_desktop.png"), full_page=True)
    start(page)
    set_board(page, [[2, 4, 8, 16], [32, 64, 128, 256], [2, 4, 8, 16], [0, 0, 2, 4]])
    page.screenshot(path=str(SCREENSHOT_DIR / "web_game_desktop.png"), full_page=True)
    mobile_page.screenshot(path=str(SCREENSHOT_DIR / "web_menu_mobile.png"), full_page=True)
    start(mobile_page)
    set_board(mobile_page, [[2, 4, 8, 16], [32, 64, 128, 256], [2, 4, 8, 16], [0, 0, 2, 4]])
    mobile_page.screenshot(path=str(SCREENSHOT_DIR / "web_game_mobile.png"), full_page=True)
    assert (SCREENSHOT_DIR / "web_game_mobile.png").exists()

    context = browser.new_context(
        viewport={"width": 844, "height": 390},
        is_mobile=True,
        has_touch=True,
        device_scale_factor=2,
    )
    land = context.new_page()
    land.goto(server_url, wait_until="load")
    land.wait_for_function("window.__2048 !== undefined")
    land.evaluate("window.__2048.setInstant(true)")
    land.screenshot(path=str(SCREENSHOT_DIR / "web_menu_landscape.png"), full_page=True)
    start(land)
    set_board(land, [[2, 4, 8, 16], [32, 64, 128, 256], [2, 4, 8, 16], [0, 0, 2, 4]])
    land.screenshot(path=str(SCREENSHOT_DIR / "web_game_landscape.png"), full_page=True)
    assert (SCREENSHOT_DIR / "web_game_landscape.png").exists()
    context.close()


def test_narrow_and_landscape_layouts(browser, server_url):
    def assert_no_overflow(page, viewport):
        width, height = viewport
        scroll = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.scrollHeight]")
        assert scroll[0] <= width, (viewport, scroll)
        assert scroll[1] <= height, (viewport, scroll)

    def assert_inside(page, selector, width, height):
        box = page.locator(selector).bounding_box()
        assert box is not None, selector
        assert box["x"] >= 0 and box["x"] + box["width"] <= width, selector
        assert box["y"] >= 0 and box["y"] + box["height"] <= height, selector

    for width, height in ((320, 568), (568, 320), (667, 375), (844, 390), (1366, 768), (1920, 1080)):
        context = browser.new_context(
            viewport={"width": width, "height": height},
            is_mobile=width <= 844,
            has_touch=width <= 844,
            device_scale_factor=2,
        )
        page = context.new_page()
        page.goto(server_url, wait_until="load")
        page.wait_for_function("window.__2048 !== undefined")
        page.evaluate("window.__2048.setInstant(true)")
        assert_no_overflow(page, (width, height))
        assert_inside(page, "[data-testid=settings]", width, height)
        assert_inside(page, "[data-testid=achievements]", width, height)

        start(page)
        assert_no_overflow(page, (width, height))
        assert_inside(page, "[data-testid=board]", width, height)

        set_board(page, [[2, 4, 2, 4], [4, 2, 4, 2], [2, 4, 2, 4], [4, 2, 4, 2]])
        page.keyboard.press("ArrowLeft")
        page.wait_for_function("window.__2048.getPage() === 'result'", timeout=3000)
        assert_no_overflow(page, (width, height))
        assert_inside(page, "#btn-again", width, height)
        assert_inside(page, "#btn-result-menu", width, height)

        page.evaluate("window.__2048.showPage('settings')")
        assert_no_overflow(page, (width, height))
        assert_inside(page, "#btn-settings-back", width, height)

        page.evaluate("window.__2048.showPage('achievements')")
        assert_no_overflow(page, (width, height))
        assert_inside(page, "#btn-ach-back", width, height)
        context.close()
