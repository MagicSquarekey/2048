# -*- coding: utf-8 -*-
# @Function: 6×6 爽快版专项回归测试 - 布局/升档刷砖/无限撤销/纯函数提示/无限免广告复活/统计防重

import copy
import os
import random
import tempfile
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pygame
import pytest

from src.config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, BOARD_SIZE, TILE_SIZE, TILE_GAP, BOARD_PADDING,
    BOARD_X, BOARD_Y, MODE_CONFIG, UNDO_LIMIT_DEFAULT,
)
from src.data_paths import redirect_data_dir
from src.models import data_manager as dm_module
from src.models.board import GameBoard, simulate_move_values, best_hint_direction
from src.models.data_manager import DataManager
from src.models.game_state import GameState
from src.models.tile import Tile
from src.views.board_view import BoardView, TileRenderer, tile_font_size
from src.views.pages.game_page import GamePage
from src.views.pages.result_page import ResultPage
from src.views.pages.menu_page import MenuPage
from src.views.pages.achievements_page import AchievementsPage
from src.i18n import t, set_language, get_current_lang
import src.main as main_module


DEFAULT_TEST_DATA_DIR = os.path.join(tempfile.gettempdir(), "2048_game_test_data")


@pytest.fixture(autouse=True)
def _ensure_display_and_zh():
    if not pygame.get_init():
        pygame.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.HIDDEN)
    prev_lang = get_current_lang()
    set_language("zh")
    yield
    set_language(prev_lang if prev_lang in ("zh", "en") else "zh")


def _restore_default_redirect() -> None:
    redirect_data_dir(DEFAULT_TEST_DATA_DIR)
    DataManager._instance = None


def _grid_values(board: GameBoard) -> list:
    return [[board.grid[r][c].value if board.grid[r][c] is not None else 0
             for c in range(board.size)] for r in range(board.size)]


def _fill_values(board: GameBoard, values: list, update_max: bool = True) -> None:
    n = board.size
    board.grid = [[None] * n for _ in range(n)]
    max_v = 0
    for r in range(n):
        for c in range(n):
            v = values[r][c] if r < len(values) and c < len(values[r]) else 0
            if v:
                tile = Tile(value=v, row=r, col=c)
                tile.is_new = False
                board.set_tile(r, c, tile)
                max_v = max(max_v, v)
    if update_max:
        board.max_tile = max_v


def _deadlock_values(n: int) -> list:
    return [[2 if (r + c) % 2 == 0 else 4 for c in range(n)] for r in range(n)]


def _fill_deadlock(board: GameBoard) -> None:
    _fill_values(board, _deadlock_values(board.size), update_max=True)
    board._check_game_state()


# ---------------------------------------------------------------------------
# 1. 6×6 配置、布局与三键无限显示
# ---------------------------------------------------------------------------

def test_6x6_layout_and_unlimited_prop_labels():
    assert BOARD_SIZE == 6
    assert (TILE_SIZE, TILE_GAP, BOARD_PADDING) == (60, 8, 12)
    outer = TILE_SIZE * BOARD_SIZE + TILE_GAP * (BOARD_SIZE - 1) + 2 * BOARD_PADDING
    assert outer == 424 and BOARD_X == 188 and BOARD_Y == 116

    assert MODE_CONFIG["challenge"]["move_limit"] == 100
    assert MODE_CONFIG["challenge"]["target_tile"] == 128
    assert MODE_CONFIG["challenge"]["icon"] == "128"
    assert MODE_CONFIG["timed"]["time_limit"] == 60
    assert MODE_CONFIG["timed"]["target_score"] == 500

    # 字号约束与超 2048 自适应
    from src.config import TILE_FONT_SIZES
    assert TILE_FONT_SIZES[2] > TILE_FONT_SIZES[16] > TILE_FONT_SIZES[128] > TILE_FONT_SIZES[1024]
    assert TILE_FONT_SIZES[2] > TILE_FONT_SIZES[2048]
    assert all(v <= 40 for v in TILE_FONT_SIZES.values())
    for val in (4096, 16384, 65536):
        assert 10 <= tile_font_size(val) <= 18

    page = GamePage()
    try:
        page.on_enter(mode="classic")
        bv = page.board_view
        assert bv.board_rect.centerx == WINDOW_WIDTH // 2 == 400
        assert bv.board_rect.width == outer
        assert bv.board_rect.bottom < page.btn_undo.rect.top

        # 36 格矩形与 TileRenderer 完全对齐
        for r in range(6):
            for c in range(6):
                rect = TileRenderer.get_tile_rect(r, c)
                assert rect.width == TILE_SIZE and rect.height == TILE_SIZE
                assert bv.get_cell_from_pos(rect.center) == (r, c)
        assert bv.get_cell_from_pos((5, 5)) is None

        expected_zh = (f"{t('undo')} ×∞", f"{t('hint')} ×∞", f"{t('revive')} ×∞")
        assert (page.btn_undo.text, page.btn_hint.text, page.btn_revive.text) == expected_zh
        assert expected_zh == ("撤销 ×∞", "提示 ×∞", "复活 ×∞")

        rects = [b.rect for b in (page.btn_undo, page.btn_hint, page.btn_revive)]
        for i, r1 in enumerate(rects):
            assert 0 <= r1.left and r1.right <= WINDOW_WIDTH
            assert 0 <= r1.top and r1.bottom <= WINDOW_HEIGHT
            for r2 in rects[i + 1:]:
                assert not r1.colliderect(r2)

        # 英文切换刷新，且不溢出按钮
        set_language("en")
        page.on_enter(resume_existing=True)
        assert (page.btn_undo.text, page.btn_hint.text, page.btn_revive.text) == (
            "Undo ×∞", "Hint ×∞", "Revive ×∞"
        )
        font = page.btn_undo.font_size
        from src.utils import get_font_manager
        f = get_font_manager().get_font(font, bold=True)
        for b in (page.btn_undo, page.btn_hint, page.btn_revive):
            assert f.size(b.text)[0] <= b.rect.width - 16
        set_language("zh")
        page._update_props_ui()
        assert page.btn_undo.text == "撤销 ×∞"
    finally:
        page.on_leave()
        set_language("zh")


def test_default_mode_config_merged_and_explicit_override():
    gs = GameState()
    gs.start_game("challenge")
    assert (gs.move_limit, gs.target_tile) == (100, 128)
    gs.start_game("challenge", {"move_limit": 50})
    assert gs.move_limit == 50 and gs.target_tile == 128
    gs.start_game("timed")
    assert gs.time_limit == 60 and gs.target_score == 500 and gs.time_remaining == 60
    gs.start_game("timed", {"time_limit": 12, "target_score": 300})
    assert gs.time_limit == 12 and gs.target_score == 300 and gs.time_remaining == 12


def test_from_dict_ignores_out_of_bounds_tiles():
    board = GameBoard()
    data = {
        "size": board.size,
        "score": 40,
        "tiles": [
            {"value": 8, "row": 2, "col": 5},
            {"value": 16, "row": -1, "col": 0},
            {"value": 32, "row": 6, "col": 0},
            {"value": 64, "row": 0, "col": 99},
            {"value": 128},
        ],
    }
    restored = GameBoard.from_dict(data)
    assert restored.score == 40
    assert restored.size == BOARD_SIZE
    assert restored.grid[2][5].value == 8
    assert len(restored.get_all_tiles()) == 1


# ---------------------------------------------------------------------------
# 2. 升档刷砖边界与回落
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "cur_max,expected",
    [
        (0, 2), (2, 2), (63, 2), (64, 4), (127, 4), (128, 8), (255, 8),
        (256, 16), (511, 16), (512, 32), (1023, 32), (1024, 64), (4096, 64),
    ],
)
def test_spawn_tier_boundaries(cur_max, expected):
    board = GameBoard()
    if cur_max > 0:
        board.set_tile(0, 0, Tile(cur_max, 0, 0))
        board.max_tile = cur_max
    for _ in range(100):
        tile = board._spawn_tile()
        assert tile is not None
        assert tile.value == expected, f"cur_max={cur_max} spawned {tile.value} != {expected}"
        # 移除刚刷出的砖以保持单块基准盘面，可连续采样 100 次
        board.grid[tile.row][tile.col] = None
        assert board.current_max() == cur_max


def test_spawn_tier_drops_after_undo_and_clean():
    gs = GameState()
    gs.start_game("classic")
    board = gs.board
    _fill_values(board, [[64]])
    gs.save_for_undo()
    # 撤销前加入 512 大砖，撤销后 512 消失，current_max 回落到 64
    board.set_tile(5, 5, Tile(512, 5, 5))
    assert board.current_max() == 512
    with patch("random.choice", side_effect=lambda cells: cells[0]):
        high_spawn = board._spawn_tile()
    assert high_spawn.value == 32
    board.grid[high_spawn.row][high_spawn.col] = None

    assert gs.undo() is True
    assert board.current_max() == 64
    with patch("random.choice", side_effect=lambda cells: cells[0]):
        low_spawn = board._spawn_tile()
    assert low_spawn.value == 4

    # 单块盘面清理后 current_max 归零，升档随之下调
    solo = GameBoard()
    solo.set_tile(0, 0, Tile(256, 0, 0))
    assert solo.current_max() == 256
    assert solo.clean_min_tile() == (0, 0)
    assert solo.current_max() == 0
    assert solo._spawn_tile().value == 2


# ---------------------------------------------------------------------------
# 3. 无限多步撤销与无效移动不污染历史
# ---------------------------------------------------------------------------

def test_unlimited_undo_ten_steps_and_invalid_move_discarded():
    page = GamePage()
    try:
        page.on_enter(mode="classic")
        gs = page._game_state
        _fill_values(gs.board, [[2, 2]])
        gs.board.score = 0
        gs.board.move_count = 0
        undo_count_before = gs.undo_count

        pre_states = []
        dirs = ["left", "right"] * 5
        with patch.object(gs.board, "_spawn_tile", return_value=None):
            for d in dirs:
                page.board_view.finish()
                pre_states.append((_grid_values(gs.board), gs.board.score, gs.board.move_count))
                assert page._do_move(d) is True
                page.board_view.finish()
                assert gs.board.move_count == pre_states[-1][2] + 1

        assert len(gs.history) == 10
        assert gs.board.grid[0][5] is not None and gs.board.grid[0][5].value == 4

        # 在右边界单砖处再按右键：无效移动不入撤销栈，不原地空转一次
        before_invalid = (_grid_values(gs.board), gs.board.score, gs.board.move_count)
        page._do_move("right")
        page.board_view.finish()
        assert len(gs.history) == 10
        assert (_grid_values(gs.board), gs.board.score, gs.board.move_count) == before_invalid

        # 撤销时清空输入队列，下一帧不会自动走棋；这一步对应第 10 次撤销栈顶 pre_states[9]
        page._input_queue = ["left", "up"]
        assert page._on_undo() is True
        assert page._input_queue == []
        assert _grid_values(gs.board) == pre_states[9][0]
        assert gs.board.move_count == pre_states[9][2]
        page.update(0.016)
        assert gs.board.move_count == pre_states[9][2]

        # 再连续撤销剩余 9 步，共 10 步精确回到最初快照
        for idx in range(8, -1, -1):
            assert page._on_undo() is True
            page.board_view.finish()
            vals, score, moves = pre_states[idx]
            assert _grid_values(gs.board) == vals
            assert gs.board.score == score
            assert gs.board.move_count == moves

        assert gs.undo() is False  # 第 11 次历史已空
        assert gs.undo_count == undo_count_before

        # 快捷键 Z 与 U 同样触发无限撤销且不记滑动
        page._input_queue.clear()
        assert page._on_hint() is True
        page.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z))
        assert page._swipe_start is None
    finally:
        page.on_leave()


# ---------------------------------------------------------------------------
# 4. 纯数值模拟与提示 UI
# ---------------------------------------------------------------------------

def test_simulate_and_best_hint_are_pure_and_correct():
    grid = [
        [2, 2, 2, 2, 0, 0],
        [4, 0, 8, 0, 0, 0],
        [0, 0, 0, 16, 16, 0],
        [2, 4, 8, 16, 32, 64],
        [0, 0, 0, 0, 0, 0],
        [4, 0, 0, 0, 0, 2],
    ]
    original = copy.deepcopy(grid)
    moved, gained, out = simulate_move_values(grid, "left")
    assert moved is True and gained == 8 + 32
    assert out[0] == [4, 4, 0, 0, 0, 0]  # 每个砖每步只合并一次
    assert grid == original

    rng_before = random.getstate()
    choice = best_hint_direction(grid)
    for _ in range(50):
        assert best_hint_direction(grid) == choice
    assert random.getstate() == rng_before
    assert grid == original
    assert choice in ("left", "down", "right", "up")
    assert simulate_move_values(grid, choice)[0] is True

    locked = _deadlock_values(BOARD_SIZE)
    assert best_hint_direction(locked) is None


def test_hint_ui_lifetime_manual_move_clear_and_unlimited_clicks():
    page = GamePage()
    surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    try:
        page.on_enter(mode="classic")
        gs = page._game_state
        _fill_values(gs.board, [
            [2, 2, 4, 8, 16, 32],
            [4, 8, 16, 32, 64, 128],
            [0, 0, 2, 4, 8, 16],
        ])

        board_before = copy.deepcopy(gs.board.to_dict())
        score_before = gs.board.score
        for _ in range(10):
            down = pygame.event.Event(
                pygame.MOUSEBUTTONDOWN, button=1, pos=page.btn_hint.rect.center
            )
            up = pygame.event.Event(
                pygame.MOUSEBUTTONUP, button=1, pos=page.btn_hint.rect.center
            )
            page.handle_event(down)
            assert page._swipe_start is None  # 按住道具拖动不触发滑动
            page.handle_event(up)
            assert page.btn_hint.enabled is True

        assert page.btn_hint.text == "提示 ×∞"
        assert gs.undo_count == UNDO_LIMIT_DEFAULT
        assert gs.history == []
        assert gs.board.to_dict() == board_before
        assert gs.board.score == score_before
        assert page._hint_dir in ("left", "down", "right", "up")

        for _ in range(3):
            page.update(0.1)
        assert 0 < page._hint_elapsed <= 2.2
        assert page._hint_dir is not None
        page.draw(surface)

        page.update(2.2)
        assert page._hint_dir is None

        # 再次提示后手动移动立即清除箭头
        assert page._on_hint() is True
        assert page._hint_dir is not None
        page.board_view.finish()
        page._do_move(page._hint_dir or "left")
        assert page._hint_dir is None
        page.board_view.finish()

        # 全锁死棋盘提示返回 False 并弹 toast
        _fill_deadlock(gs.board)
        assert page._on_hint() is False
        assert page._hint_dir is None
        assert any(item["text"] == t("toast_no_hint") for item in page._toasts)

        # 快捷键 H / 键盘方向在结束时不会继续走棋
        gs.state = GameState.STATE_PLAYING
        _fill_values(gs.board, [[2, 2]])
        page.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_h))
        assert page._hint_dir is not None
    finally:
        page.on_leave()


def test_dragging_from_prop_button_does_not_swipe():
    page = GamePage()
    try:
        page.on_enter(mode="classic")
        with patch.object(page, "_do_move") as do_move:
            page.handle_event(pygame.event.Event(
                pygame.MOUSEBUTTONDOWN, button=1, pos=page.btn_hint.rect.center
            ))
            assert page._swipe_start is None
            page.handle_event(pygame.event.Event(
                pygame.MOUSEMOTION, pos=(300, 300), rel=(-200, -270), buttons=(1, 0, 0)
            ))
            page.handle_event(pygame.event.Event(
                pygame.MOUSEBUTTONUP, button=1, pos=(300, 300)
            ))
            do_move.assert_not_called()

        # 留边抬起只清手势不移动（保留旧契约）
        page._swipe_start = (600, 300)
        outside_up = pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(0, 300))
        outside_up.outside_viewport = True
        with patch.object(page, "_do_move") as do_move:
            page.handle_event(outside_up)
            do_move.assert_not_called()
        assert page._swipe_start is None
    finally:
        page.on_leave()


# ---------------------------------------------------------------------------
# 5. 无限免广告复活
# ---------------------------------------------------------------------------

def test_model_revive_unlimited_without_touching_ad_stats(tmp_path):
    redirect_data_dir(str(tmp_path))
    try:
        dm = DataManager()
        today = time.strftime("%Y-%m-%d")
        dm.set("ad_stats", {"daily_ad_count": 5, "last_ad_date": today, "last_ad_time": time.time()})
        ad_before = copy.deepcopy(dm.get("ad_stats"))
        assert dm.can_watch_ad() is False  # 今日 5 次已满且冷却中

        for _ in range(8):
            gs = GameState()
            gs.start_game("classic")
            assert gs.revive() is False  # 非结束状态不可复活
            _fill_deadlock(gs.board)
            gs.update(0.016)
            assert gs.state == GameState.STATE_GAME_OVER
            assert gs.revive() is True
            assert gs.state == GameState.STATE_PLAYING
            assert len(gs.board.get_empty_cells()) == 2
            gs.update(0.016)
            assert gs.state == GameState.STATE_PLAYING
            assert dm.get("ad_stats") == ad_before
    finally:
        _restore_default_redirect()


def test_timed_revive_after_dwell_restores_10s_without_counting_result_wait():
    for simulated_dwell_shift in (0.0, 30.0, -30.0):
        gs = GameState()
        gs.start_game("timed")
        gs.board.score = 0
        gs.start_time -= 61
        gs.update(0.016)
        assert gs.state == GameState.STATE_GAME_OVER and gs.ended_at is not None
        elapsed_at_end = gs.get_elapsed_time()

        # 模拟在结算页停留 30 秒：ended_at 冻结不变（停留不计时），同时测试偏移 ended_at 的容错
        time.sleep(0.01)
        if simulated_dwell_shift > 0:
            # 用 mock 的真实时钟向前推进 30 秒，ended_at 保持冻结
            real_now = time.time()
            with patch("src.models.game_state.time.time", return_value=real_now + 30.0):
                assert abs(gs.get_elapsed_time() - elapsed_at_end) < 0.05
                assert gs.revive() is True
                assert gs.state == GameState.STATE_PLAYING
                gs.update(0.016)
                assert gs.state == GameState.STATE_PLAYING
                assert 8 <= gs.time_remaining <= 10
                assert abs(gs.get_elapsed_time() - (gs.time_limit - gs.time_remaining)) < 1.2
        else:
            if simulated_dwell_shift < 0:
                gs.ended_at += simulated_dwell_shift
            assert gs.revive() is True
            assert gs.state == GameState.STATE_PLAYING
            gs.update(0.016)
            assert gs.state == GameState.STATE_PLAYING
            assert 8 <= gs.time_remaining <= 10


def test_timed_revive_on_early_deadlock_preserves_remaining_time():
    gs = GameState()
    gs.start_game("timed")
    # 模拟已玩 20 秒后因死局提前结束（剩余约 40 秒）
    gs.start_time -= 20
    _fill_deadlock(gs.board)
    gs.update(0.016)
    assert gs.state == GameState.STATE_GAME_OVER
    assert gs.time_remaining >= 39
    assert gs.revive() is True
    gs.update(0.016)
    assert gs.state == GameState.STATE_PLAYING
    assert 38 <= gs.time_remaining <= 40


def test_timed_500_score_win_and_499_lose():
    gs = GameState()
    gs.start_game("timed")
    gs.board.score = 500
    gs.start_time -= 61
    gs.update(0.016)
    assert gs.state == GameState.STATE_WIN
    assert gs.get_result()["is_win"] is True
    assert gs.get_result()["is_game_over"] is False
    # 结算态时间冻结
    elapsed_win = gs.get_elapsed_time()
    time.sleep(0.01)
    assert gs.get_elapsed_time() == elapsed_win

    gs2 = GameState()
    gs2.start_game("timed")
    gs2.board.score = 499
    gs2.start_time -= 61
    gs2.update(0.016)
    assert gs2.state == GameState.STATE_GAME_OVER
    assert gs2.get_result()["is_win"] is False
    assert gs2.get_result()["is_game_over"] is True


def test_challenge_revive_and_win_rules_and_100th_move_boundary():
    gs = GameState()
    gs.start_game("challenge")
    gs.board.move_count = 100
    gs.board.max_tile = 64
    gs.update(0.016)
    assert gs.state == GameState.STATE_GAME_OVER
    assert gs.get_result()["is_game_over"] is True
    assert gs.revive() is True
    assert gs.board.move_count == 90
    gs.update(0.016)
    assert gs.state == GameState.STATE_PLAYING

    # 提前死局（20 步）复活保持 20 步
    _fill_deadlock(gs.board)
    gs.board.move_count = 20
    gs.update(0.016)
    assert gs.state == GameState.STATE_GAME_OVER
    assert gs.revive() is True
    assert gs.board.move_count == 20

    # 挑战胜利：不再提供胜利复活/继续游戏，revive 返回 False 且保持 STATE_WIN
    gs_w = GameState()
    gs_w.start_game("challenge")
    gs_w.board.max_tile = 128
    gs_w.update(0.016)
    assert gs_w.state == GameState.STATE_WIN
    assert gs_w.get_result()["can_continue"] is False
    assert gs_w.revive() is False
    assert gs_w.state == GameState.STATE_WIN
    assert gs_w.board.keep_playing is False

    # 限时胜利：同样不可胜利复活/继续游戏
    gs_tw = GameState()
    gs_tw.start_game("timed")
    gs_tw.board.score = 600
    gs_tw.start_time -= 61
    gs_tw.update(0.016)
    assert gs_tw.state == GameState.STATE_WIN
    assert gs_tw.revive() is False
    assert gs_tw.state == GameState.STATE_WIN

    # 经典胜利且棋盘仍有合法移动：revive True、keep_playing=True、不删块
    gs_c = GameState()
    gs_c.start_game("classic")
    _fill_values(gs_c.board, [[1024, 1024]])
    gs_c.board.move("left")
    gs_c.update(0.016)
    assert gs_c.state == GameState.STATE_WIN
    assert gs_c.get_result()["can_continue"] is True
    tiles_before = len(gs_c.board.get_all_tiles())
    grid_before = _grid_values(gs_c.board)
    assert gs_c.revive() is True
    assert gs_c.state == GameState.STATE_PLAYING
    assert gs_c.board.keep_playing is True and gs_c.board.is_won is False
    assert len(gs_c.board.get_all_tiles()) == tiles_before
    assert _grid_values(gs_c.board) == grid_before
    gs_c.update(0.016)
    assert gs_c.state == GameState.STATE_PLAYING

    # 第 100 步恰好合成 128：判胜优先于步数耗尽
    gs_100 = GameState()
    gs_100.start_game("challenge")
    _fill_values(gs_100.board, [[64, 64]])
    gs_100.board.move_count = 99
    with patch.object(gs_100.board, "_spawn_tile", return_value=None):
        assert gs_100.board.move("left") is True
    assert gs_100.board.move_count == 100 and gs_100.board.max_tile == 128
    gs_100.update(0.016)
    assert gs_100.state == GameState.STATE_WIN

    # 未达目标且用尽 100 步：判负
    gs_100.board.is_won = False
    gs_100.board.keep_playing = True
    gs_100.state = GameState.STATE_PLAYING
    gs_100.board.max_tile = 64
    gs_100.board.move_count = 100
    gs_100.update(0.016)
    assert gs_100.state == GameState.STATE_GAME_OVER


# ---------------------------------------------------------------------------
# 6. 结算页复活路由与防重复计局数
# ---------------------------------------------------------------------------

def test_result_page_revive_route_and_no_double_game_count(tmp_path):
    redirect_data_dir(str(tmp_path / "saves"))
    page = GamePage()
    result_page = ResultPage()
    try:
        dm = DataManager()
        dm.reset_data()
        dm.record_game_result("classic", 100, count_game=True)  # 已有 1 局历史
        base_games = dm.get("total_games")
        base_played = dm.get("mode_stats")["classic"]["played"]

        page.on_enter(mode="classic")
        gs_obj = page._game_state
        board_obj = gs_obj.board
        _fill_deadlock(board_obj)
        board_obj.score = 1200
        board_obj.max_tile = 128

        target = None
        for _ in range(80):
            target = page.update(0.05)
            if target:
                break
        assert target == "result"
        first_result = page.get_game_result()
        assert first_result is not None and first_result["is_game_over"] is True
        assert dm.get("total_games") == base_games + 1
        assert dm.get("mode_stats")["classic"]["played"] == base_played + 1

        result_page.on_enter(result=first_result)
        assert result_page.btn_revive.text == "复活 ×∞"
        # 三个按钮互不相交且宽松排布
        b_rects = [result_page.btn_revive.rect, result_page.btn_retry.rect, result_page.btn_menu.rect]
        for i, r1 in enumerate(b_rects):
            assert result_page.panel_rect.contains(r1)
            for r2 in b_rects[i + 1:]:
                assert not r1.colliderect(r2)

        # 真实鼠标点击「复活」按钮触发回调并返回 revive_game 路由
        result_page.handle_event(pygame.event.Event(
            pygame.MOUSEMOTION, pos=result_page.btn_revive.rect.center, rel=(0, 0), buttons=(0, 0, 0)
        ))
        result_page.handle_event(pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, pos=result_page.btn_revive.rect.center, button=1
        ))
        result_page.handle_event(pygame.event.Event(
            pygame.MOUSEBUTTONUP, pos=result_page.btn_revive.rect.center, button=1
        ))
        assert result_page._target_page == "revive_game"
        assert result_page.update(0.016) == "revive_game"

        # 模拟 main.py 的 revive_game 分支动作
        assert page.perform_revive() is True
        page.on_enter(resume_existing=True)
        assert page._game_state is gs_obj
        assert page._game_state.board is board_obj
        assert page._game_state.state == GameState.STATE_PLAYING
        assert len(board_obj.get_all_tiles()) == 34  # 延续原局而非新开 2 块
        assert page._game_result is None and page._ending is False

        # 复活后再次死局：局数不再 +1，最高分/模式最佳分正常更新，且新结果不被旧缓存阻挡
        _fill_deadlock(board_obj)
        board_obj.score = 1800
        target2 = None
        for _ in range(80):
            target2 = page.update(0.05)
            if target2:
                break
        assert target2 == "result"
        assert page.get_game_result() is not None
        assert page.get_game_result()["score"] == 1800
        assert page.get_game_result()["is_new_record"] is True
        assert dm.get("total_games") == base_games + 1
        assert dm.get("mode_stats")["classic"]["played"] == base_played + 1
        assert dm.get("high_score") == 1800
        assert dm.get("mode_stats")["classic"]["best_score"] == 1800

        # 胜利结算页：仅经典可动胜利（can_continue=True）显示「继续游戏」
        result_page.on_enter(result={
            "score": 2048, "is_win": True, "mode": "classic", "can_continue": True,
        })
        assert result_page.btn_revive.visible is True
        assert result_page.btn_revive.text == "继续游戏"
        assert result_page.revive_hint_label.visible is True
        assert result_page.revive_hint_label.text == "继续挑战更高分"
        # 未传 can_continue 的胜利结果按新规则默认不开放继续
        result_page.on_enter(result={"score": 2048, "is_win": True, "mode": "classic"})
        assert result_page.btn_revive.visible is False
        set_language("en")
        result_page.on_enter(result={"score": 600, "is_win": False, "mode": "classic"})
        assert result_page.btn_revive.text == "Revive ×∞"
        assert result_page.btn_retry.text == "Play Again"
        set_language("zh")
    finally:
        page.on_leave()
        _restore_default_redirect()


# ---------------------------------------------------------------------------
# 7. 成就页 9 项全显示、菜单多语言刷新与数据重定向安全
# ---------------------------------------------------------------------------

def test_achievements_page_shows_all_nine_cards():
    dm = DataManager()
    original_unlocked = list(dm.get("achievements", []))
    try:
        dm.set("achievements", ["first_128", "first_256", "games_10"])
        page = AchievementsPage()
        page.on_enter()
        assert len(page._achievements) == 9

        surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        page.draw(surf)
        cards = page._last_card_rects
        assert len(cards) == 9
        for i, rect in enumerate(cards):
            assert result_contains(page.panel_rect, rect)
            assert rect.bottom <= page.panel_rect.bottom - 8
            if i:
                assert not rect.colliderect(cards[i - 1])
        assert page.btn_back.rect.top >= page.panel_rect.bottom
        assert page.btn_back.rect.bottom <= WINDOW_HEIGHT
        assert page.btn_back.rect.collidepoint((400, 558))  # 兼容常见点击位置

        # 返回按钮真实点击可用
        page.handle_event(pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, button=1, pos=page.btn_back.rect.center
        ))
        page.handle_event(pygame.event.Event(
            pygame.MOUSEBUTTONUP, button=1, pos=page.btn_back.rect.center
        ))
        assert page.update(0.016) == "menu"
    finally:
        dm.set("achievements", original_unlocked)


def result_contains(outer: pygame.Rect, inner: pygame.Rect) -> bool:
    return outer.left <= inner.left and outer.right >= inner.right and \
        outer.top <= inner.top and outer.bottom >= inner.bottom


def test_menu_cards_refresh_on_language_switch():
    page = MenuPage()
    try:
        set_language("zh")
        page.on_enter()
        assert page.mode_cards[2].desc == "100 步内合成目标 128！"
        assert page.mode_cards[1].desc == "60 秒内冲击 500 分！"
        set_language("en")
        page.on_enter()
        assert page.mode_cards[2].desc == "Reach 128 in 100 moves!"
        assert page.mode_cards[2].name == "Challenge"
        assert page.btn_settings.text == "Settings"
        assert page.btn_achievements.text == "Awards"
        set_language("zh")
    finally:
        set_language("zh")


def test_redirect_data_dir_updates_loaded_data_manager(tmp_path):
    assert "src.models.data_manager" in __import__("sys").modules
    target = tmp_path / "redirected_save_dir"
    try:
        redirect_data_dir(str(target))
        expected_file = os.path.join(str(target), "game_data.json")
        import src.config as cfg
        assert cfg.DATA_FILE == expected_file
        assert dm_module.DATA_FILE == expected_file
        assert DataManager._instance is None

        dm = DataManager()
        dm.update_high_score(4321)
        dm.increment_games()
        assert Path(expected_file).exists()
        assert dm_module.DATA_FILE == expected_file

        # 再重定向一次，新 DataManager 必须写新目录
        target2 = tmp_path / "redirected_second"
        redirect_data_dir(str(target2))
        dm2 = DataManager()
        dm2.update_high_score(8888)
        assert Path(os.path.join(str(target2), "game_data.json")).exists()
        assert Path(os.path.join(str(target2), "game_data.json")) != Path(expected_file)
    finally:
        _restore_default_redirect()


def test_blocked_move_on_dead_board_flags_game_over_and_clears_prev_pos():
    board = GameBoard()
    _fill_deadlock(board)
    board.is_game_over = False
    assert board.move("left") is False
    assert board.is_game_over is True
    for tile in board.get_all_tiles():
        assert tile.prev_row is None and tile.prev_col is None


def test_sound_hooks_for_move_merge_win_gameover_and_achievement(tmp_path):
    redirect_data_dir(str(tmp_path))
    page = GamePage()
    surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    try:
        from unittest.mock import MagicMock
        fake_sound = MagicMock()
        with patch("src.views.pages.game_page.get_sound_manager", return_value=fake_sound):
            page.on_enter(mode="classic")
            _fill_values(page._game_state.board, [[0, 2, 0, 4]])
            with patch.object(page._game_state.board, "_spawn_tile", return_value=None):
                page._execute_move("left")
            assert "move" in [c.args[0] for c in fake_sound.play_sfx.call_args_list]

            fake_sound.reset_mock()
            _fill_values(page._game_state.board, [[2, 2]])
            page.board_view.finish()
            with patch.object(page._game_state.board, "_spawn_tile", return_value=None):
                page._execute_move("left")
            assert "merge" in [c.args[0] for c in fake_sound.play_sfx.call_args_list]

            fake_sound.reset_mock()
            _fill_values(page._game_state.board, [[64, 64]])
            page._game_state.board.max_tile = 64
            page.board_view.finish()
            with patch.object(page._game_state.board, "_spawn_tile", return_value=None):
                page._execute_move("left")
            played = [c.args[0] for c in fake_sound.play_sfx.call_args_list]
            assert "merge" in played and "achievement" in played
            assert any(item["kind"] == "achievement" and "初窥门径" in item["text"]
                       for item in page._toasts)
            page.draw(surface)

            fake_sound.reset_mock()
            page._begin_ending(is_win=True)
            assert fake_sound.play_sfx.call_args_list[-1].args[0] == "win"
            page._ending = False
            page._begin_ending(is_win=False)
            assert fake_sound.play_sfx.call_args_list[-1].args[0] == "game_over"
    finally:
        page.on_leave()
        _restore_default_redirect()


# ---------------------------------------------------------------------------
# 8. 审查报告 P2/P3 回归：undo 守卫/跨尺寸网格、复活规则、提示保留、粒子/toast 保留、路由
# ---------------------------------------------------------------------------

def test_undo_rejected_when_not_playing_and_timer_untouched():
    gs = GameState()
    gs.start_game("timed")
    _fill_values(gs.board, [[2, 2]])
    gs.save_for_undo()
    assert gs.board.move("left") is True
    gs.pause()
    assert gs.state == GameState.STATE_PAUSED

    hist_before = len(gs.history)
    pause_dur_before = gs.total_pause_duration
    with patch("src.models.game_state.time.time", return_value=time.time() + 20.0):
        elapsed_before = gs.get_elapsed_time()
        assert gs.undo() is False
        assert gs.state == GameState.STATE_PAUSED
        assert gs.get_elapsed_time() == elapsed_before
        assert gs.total_pause_duration == pause_dur_before
        assert len(gs.history) == hist_before

    # GAME_OVER / WIN 状态下同样不可撤销
    gs_over = GameState()
    gs_over.start_game("classic")
    _fill_deadlock(gs_over.board)
    gs_over.update(0.016)
    assert gs_over.state == GameState.STATE_GAME_OVER
    assert gs_over.undo() is False
    assert gs_over.state == GameState.STATE_GAME_OVER

    gs_win = GameState()
    gs_win.start_game("classic")
    gs_win.state = GameState.STATE_WIN
    gs_win.save_for_undo()
    assert gs_win.undo() is False
    assert gs_win.state == GameState.STATE_WIN


def test_undo_legacy_prev_move_count_and_deadlock_flag():
    gs = GameState()
    gs.start_game("classic")
    _fill_values(gs.board, [[2, 2, 4]])
    gs.board.move_count = 10
    gs.save_for_undo()
    assert gs.board.move("left") is True
    assert gs.board.move_count == 11
    # 清空 history 强制走 legacy prev_board_state 分支，仍恢复 10 步
    gs.history.clear()
    assert gs.undo() is True
    assert gs.board.move_count == 10

    # history 栈路径同样恢复步数
    gs.start_game("classic")
    gs.board.move_count = 10
    gs.save_for_undo()
    _fill_values(gs.board, [[2, 2]])
    gs.board.move("left")
    assert gs.board.move_count == 11
    assert gs.undo() is True
    assert gs.board.move_count == 10

    # P3-2：恢复非死局网格时清除过期 is_game_over=True 标记
    gs.board.is_game_over = True
    assert gs.state == GameState.STATE_PLAYING
    assert gs.undo() is False  # 栈已空且 prev_board_state 已清空
    gs.save_for_undo()
    gs.board.is_game_over = True
    assert gs.undo() is True
    assert gs.board.is_game_over is False

    # 恢复到满盘死局快照时重算 is_game_over=True
    _fill_deadlock(gs.board)
    gs.save_for_undo()
    _fill_values(gs.board, [[2, 2]])
    gs.board.is_game_over = False
    assert gs.board.is_game_over is False
    assert gs.undo() is True
    assert gs.board.is_game_over is True
    assert gs.state == GameState.STATE_PLAYING


def test_board_undo_cross_size_and_int_grid_safe():
    b4 = GameBoard(size=4)
    b4.grid[0][0] = Tile(value=8, row=0, col=0)
    b4.grid[0][3] = Tile(value=8, row=0, col=3)
    b4.grid[3][2] = Tile(value=4, row=3, col=2)
    b6 = GameBoard(size=6)
    b6.grid[5][5] = Tile(value=128, row=5, col=5)  # 旧 6x6 残留应被清掉

    assert b6.undo(b4.grid, 10) is True
    assert b6.size == 6
    assert len(b6.grid) == 6 and all(len(row) == 6 for row in b6.grid)
    assert b6.score == 10 and b6.max_tile == 8
    tiles = b6.get_all_tiles()
    assert sorted(t.value for t in tiles) == [4, 8, 8]
    assert b6.grid[5][5] is None
    assert all((t.row, t.col) == (r, c) for r in range(6) for c in range(6)
               for t in [b6.grid[r][c]] if t is not None)
    b6.move("left")
    b6._check_game_state()
    assert b6.size == 6 and len(b6.get_empty_cells()) <= 36

    # 兼容 int 数值矩阵与 None / 超长行列裁剪
    b6.undo([[2, 2, 0, 0, 0, 0, 64], [0, 4, 0]], 16)
    assert b6.score == 16
    assert b6.grid[0][0].value == 2 and b6.grid[1][1].value == 4
    assert all(row[c] is None for row in b6.grid for c in [5])


def test_simulate_move_values_rectangular_and_6x6_fuzz():
    # 1×6 横排左移
    moved, gained, out = simulate_move_values([[2, 2, 0, 0, 0, 0]], "left")
    assert moved is True and gained == 4 and out == [[4, 0, 0, 0, 0, 0]]
    moved_r, gained_r, out_r = simulate_move_values([[2, 2, 0, 0, 0, 0]], "right")
    assert moved_r is True and gained_r == 4 and out_r == [[0, 0, 0, 0, 0, 4]]
    assert simulate_move_values([], "left") == (False, 0, [])
    assert simulate_move_values([[], []], "up") == (False, 0, [[], []])

    # 矩形矩阵多方向形状与参考实现交叉验证
    def ref_slide(mat, direction):
        rows = len(mat)
        cols = max((len(r) for r in mat if r is not None), default=0)
        res = [[0] * cols for _ in range(rows)]
        gain = 0
        line_count = rows if direction in ("left", "right") else cols
        for idx in range(line_count):
            if direction in ("left", "right"):
                coords = [(idx, c) for c in range(cols)]
            else:
                coords = [(r, idx) for r in range(rows)]
            if direction in ("right", "down"):
                coords = list(reversed(coords))
            vals = [(mat[r][c] if c < len(mat[r]) else 0) for r, c in coords]
            vals = [v for v in vals if v]
            merged = []
            i = 0
            while i < len(vals):
                if i + 1 < len(vals) and vals[i] == vals[i + 1]:
                    merged.append(vals[i] * 2)
                    gain += vals[i] * 2
                    i += 2
                else:
                    merged.append(vals[i])
                    i += 1
            for pos_idx, (r, c) in enumerate(coords):
                res[r][c] = merged[pos_idx] if pos_idx < len(merged) else 0
        moved_any = False
        for r in range(rows):
            for c in range(cols):
                orig = (mat[r][c] if c < len(mat[r]) else 0) or 0
                if orig != res[r][c]:
                    moved_any = True
        return moved_any, gain, res

    rng = random.Random(20261227)
    for _ in range(120):
        rows = rng.randint(1, 4)
        cols = rng.randint(1, 7)
        mat = [[rng.choice([0, 2, 2, 4, 8]) for _ in range(cols)] for _ in range(rows)]
        orig = copy.deepcopy(mat)
        for d in ("left", "right", "up", "down"):
            got = simulate_move_values(mat, d)
            assert got == ref_slide(mat, d)
            assert len(got[2]) == rows and all(len(r) == cols for r in got[2])
        assert mat == orig

    # 500 个随机 6×6 盘与 GameBoard.move（不刷新生成块）交叉 fuzz，0 mismatch
    with patch.object(GameBoard, "_spawn_tile", return_value=None):
        for _ in range(500):
            mat = [[rng.choice([0, 0, 2, 2, 4, 8, 16, 32]) for _ in range(6)] for _ in range(6)]
            for d in ("left", "right", "up", "down"):
                sm, sg, sout = simulate_move_values(mat, d)
                b = GameBoard(size=6)
                for r in range(6):
                    for c in range(6):
                        if mat[r][c]:
                            b.set_tile(r, c, Tile(mat[r][c], r, c))
                assert b.move(d) == sm
                assert b.last_move_score == sg
                got_vals = [[b.grid[r][c].value if b.grid[r][c] else 0 for c in range(6)]
                            for r in range(6)]
                assert got_vals == sout


def test_discard_last_undo_empty_stack_no_side_effect():
    gs = GameState()
    gs.start_game("classic")
    manual_grid = [[Tile(value=4, row=0, col=0)]]
    gs.history = []
    gs.prev_board_state = manual_grid
    gs.prev_score = 77
    gs.prev_move_count = 9
    gs.discard_last_undo()
    assert gs.prev_board_state is manual_grid
    assert gs.prev_score == 77 and gs.prev_move_count == 9
    assert gs.history == []


def test_invalid_move_keeps_hint_until_valid_move():
    page = GamePage()
    surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    try:
        page.on_enter(mode="classic")
        gs = page._game_state
        # 顶行 [2,4,8,16,32,64]；全盘无横向相邻相等（左右必无效），仅第 5 列有纵向可合并对
        _fill_values(gs.board, [
            [2, 4, 8, 16, 32, 64],
            [4, 8, 16, 32, 64, 16],
            [8, 16, 32, 64, 2, 16],
            [2, 4, 8, 16, 32, 4],
            [4, 8, 16, 32, 64, 8],
            [8, 16, 32, 64, 2, 32],
        ])
        assert simulate_move_values(gs.board.values_grid(), "left")[0] is False
        assert page._on_hint() is True
        hint_dir = page._hint_dir
        assert hint_dir in ("up", "down")
        assert any(item["kind"] == "hint" for item in page._toasts)

        page.board_view.finish()
        assert page._do_move("left") is False
        assert page._hint_dir == hint_dir
        assert page._hint_elapsed < page._hint_life
        assert any(item["kind"] == "hint" for item in page._toasts)
        page.draw(surface)  # 提示徽章仍可正常绘制

        # 动画早期入队但未立即执行移动时也不清提示
        with patch.object(page.board_view, "is_animating", True), \
                patch.object(page.board_view, "animation_progress", return_value=0.0):
            assert page._do_move("down") is True
        assert page._hint_dir == hint_dir
        page._input_queue.clear()
        page.board_view.finish()

        # 随后按提示方向有效移动 → 提示清除
        assert page._do_move(hint_dir) is True
        assert page._hint_dir is None
        assert not any(item["kind"] == "hint" for item in page._toasts)
    finally:
        page.on_leave()


def test_sparse_board_timed_game_over_revive_spawns_two_2s():
    gs = GameState()
    gs.start_game("timed")
    gs.board.grid = [[None] * gs.board.size for _ in range(gs.board.size)]
    gs.board.set_tile(1, 2, Tile(value=512, row=1, col=2))
    gs.board.set_tile(4, 5, Tile(value=512, row=4, col=5))
    gs.board.max_tile = 512
    gs.board.score = 0
    gs.start_time -= 61
    gs.update(0.016)
    assert gs.state == GameState.STATE_GAME_OVER

    assert gs.revive() is True
    tiles = gs.board.get_all_tiles()
    assert len(tiles) == 2
    assert all(t.value == 2 for t in tiles)
    assert gs.board.current_max() == 2
    assert gs.board.max_tile == 2
    assert gs.state == GameState.STATE_PLAYING
    assert 8 <= gs.time_remaining <= 10
    gs.update(0.016)
    assert gs.state == GameState.STATE_PLAYING


def test_result_page_dynamic_revive_and_continue_layout():
    rpage = ResultPage()
    # 1) 经典胜利但死盘：不可继续，两按钮居中偏下且不重叠、在面板内，R/点击隐藏按钮均不触发
    gs_dead_win = GameState()
    gs_dead_win.start_game("classic")
    _fill_deadlock(gs_dead_win.board)
    gs_dead_win.state = GameState.STATE_WIN
    assert gs_dead_win.board.can_move() is False
    assert gs_dead_win.revive() is False
    res_dead_win = gs_dead_win.get_result()
    assert res_dead_win["can_continue"] is False

    rpage.btn_revive.is_hovered = True
    rpage.on_enter(result=res_dead_win)
    assert rpage.btn_revive.visible is False
    assert rpage.btn_revive.is_hovered is False
    assert rpage.revive_hint_label.visible is False
    assert rpage.revive_hint_label.text == ""
    assert rpage.btn_retry.rect.y == 382 and rpage.btn_menu.rect.y == 382
    assert (rpage.btn_retry.rect.x, rpage.btn_menu.rect.x) == (222, 406)
    assert (rpage.btn_retry.rect.width, rpage.btn_retry.rect.height) == (172, 44)
    assert not rpage.btn_retry.rect.colliderect(rpage.btn_menu.rect)
    assert rpage.panel_rect.contains(rpage.btn_retry.rect)
    assert rpage.panel_rect.contains(rpage.btn_menu.rect)

    rpage._on_revive()
    assert rpage._target_page is None
    rpage.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r))
    assert rpage._target_page is None
    for et in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        rpage.handle_event(pygame.event.Event(et, pos=rpage.btn_revive.rect.center, button=1))
    assert rpage._target_page is None
    assert rpage.update(0.016) is None

    # 2) 挑战/限时胜利同样不显示继续/复活按钮，两按钮布局平衡
    for mode in ("challenge", "timed"):
        gsw = GameState()
        gsw.start_game(mode)
        if mode == "challenge":
            gsw.board.max_tile = 128
        else:
            gsw.board.score = 600
            gsw.start_time -= 61
        gsw.update(0.016)
        assert gsw.state == GameState.STATE_WIN
        assert gsw.revive() is False
        rpage.on_enter(result=gsw.get_result())
        assert rpage.btn_revive.visible is False
        assert not rpage.btn_retry.rect.colliderect(rpage.btn_menu.rect)
        assert rpage.panel_rect.contains(rpage.btn_retry.rect)
        assert rpage.panel_rect.contains(rpage.btn_menu.rect)
        # 游戏页底部道具栏复活按钮在挑战/限时胜利态也禁用
        gp = GamePage()
        gp._game_state = gsw
        gp._update_props_ui()
        assert gp.btn_revive.enabled is False

    # 3) 经典胜利且可移动：三按钮坐标、文案「继续游戏」、点击/路由正常回到同一局且不删块
    gs_c = GameState()
    gs_c.start_game("classic")
    _fill_values(gs_c.board, [[1024, 1024], [4, 8, 16]])
    gs_c.board.move("left")
    gs_c.update(0.016)
    assert gs_c.state == GameState.STATE_WIN and gs_c.board.can_move() is True

    gp = GamePage()
    gp._game_state = gs_c
    try:
        gp._update_props_ui()
        assert gp.btn_revive.enabled is True
        rpage.on_enter(result=gs_c.get_result())
        assert rpage.btn_revive.visible is True
        assert rpage.btn_revive.text == "继续游戏"
        assert (rpage.btn_revive.rect.y, rpage.btn_retry.rect.y, rpage.btn_menu.rect.y) == (358, 414, 414)
        assert rpage.revive_hint_label.visible is True

        pos = rpage.btn_revive.rect.center
        rpage.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1))
        rpage.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos, button=1))
        assert rpage._target_page == "revive_game"
        assert rpage.update(0.016) == "revive_game"

        # 路由动作：perform_revive 成功 → resume_existing=True 回到同一局
        tiles_before = len(gs_c.board.get_all_tiles())
        assert gp.perform_revive() is True
        gp.on_enter(resume_existing=True)
        assert gp._game_state is gs_c and gs_c.state == GameState.STATE_PLAYING
        assert gs_c.board.keep_playing is True
        assert len(gs_c.board.get_all_tiles()) == tiles_before
        gp._update_props_ui()
        assert gp.btn_revive.enabled is False  # PLAYING 时禁用底部复活按钮
    finally:
        gp.on_leave()


def test_result_revive_preserves_toast_and_particles_on_resume(tmp_path):
    redirect_data_dir(str(tmp_path))
    page = GamePage()
    try:
        page.on_enter(mode="classic")
        gs = page._game_state
        _fill_deadlock(gs.board)
        gs.update(0.016)
        assert gs.state == GameState.STATE_GAME_OVER

        assert page.perform_revive() is True
        toast_count_after_revive = len(page._toasts)
        assert toast_count_after_revive >= 1 and len(page.particles.particles) > 0

        page._swipe_start = (100, 100)
        page._input_queue.append("left")
        page.on_enter(resume_existing=True)
        assert len(page._toasts) >= 1
        assert any(item["kind"] == "revive" for item in page._toasts)
        assert len(page.particles.particles) > 0
        assert page._swipe_start is None and page._input_queue == []
        assert page._ending is False and page._game_result is None and page._target_page is None
        surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        page.draw(surface)
    finally:
        page.on_leave()
        _restore_default_redirect()


def _make_isolated_pm():
    """构造独立 PageManager 实例（绕过全局单例，避免污染其他测试）"""
    from src.views.pages.base_page import PageManager
    from src.views.pages import SettingsPage, PausePage, LoginPage
    pm = object.__new__(PageManager)
    pm._pages = {}
    pm._page_stack = []
    pm._current_page = None
    for p in (MenuPage(), GamePage(), ResultPage(), SettingsPage(),
              AchievementsPage(), PausePage(), LoginPage()):
        pm.register_page(p)
    return pm


def _run_real_main(pm, get_events, max_ticks=300):
    """驱动真实 src.main.main() 主循环与内部 handle_page_switch 路由执行若干帧。"""
    fake_dm = MagicMock()
    fake_dm.canvas = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    fake_dm.is_inside_viewport.side_effect = lambda pos: True
    fake_dm.translate_event.side_effect = lambda ev: None
    fake_clock = MagicMock()
    fake_clock.tick.return_value = 100  # 固定 dt=0.1s，加快过渡与结束计时
    counter = {"tick": 0}

    def fake_get():
        counter["tick"] += 1
        if counter["tick"] > max_ticks:
            return [pygame.event.Event(pygame.QUIT)]
        return list(get_events(counter["tick"], pm) or [])

    with patch.object(main_module, "init_pygame", return_value=fake_dm), \
            patch.object(main_module, "register_pages", return_value=pm), \
            patch.object(pygame.time, "Clock", return_value=fake_clock), \
            patch.object(pygame.event, "get", side_effect=fake_get), \
            patch.object(pygame, "quit", return_value=None):
        with pytest.raises(SystemExit):
            main_module.main()


def _mouse_click_seq(pos, stage):
    if stage == 0:
        return [
            pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0), buttons=(0, 0, 0)),
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1),
        ]
    return [pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos, button=1)]


def test_main_routing_result_revive_success_real_main_loop(tmp_path):
    """真实 main() 路由：经典死局 → 结算三按钮 → 点击复活 → 回原局并保留复活反馈"""
    redirect_data_dir(str(tmp_path))
    pm = _make_isolated_pm()
    game_page = pm.get_page("game")
    result_page = pm.get_page("result")
    menu_center = pm.get_page("menu").mode_cards[0].rect.center
    st = {"menu_stage": 0, "deadlock": False, "revive_stage": 0, "quit_tick": None,
          "result_seen_tick": None}
    captured = {}

    def get_events(tick, pm_obj):
        if st["quit_tick"] is not None and tick >= st["quit_tick"]:
            return [pygame.event.Event(pygame.QUIT)]
        if pm_obj.current_page.name == "menu" and st["menu_stage"] < 2:
            s = st["menu_stage"]
            st["menu_stage"] += 1
            return _mouse_click_seq(menu_center, s)
        if pm_obj.current_page is game_page and game_page._game_state \
                and not st["deadlock"] and game_page._game_state.mode == "classic":
            st["deadlock"] = True
            gs = game_page._game_state
            captured["gs"] = gs
            _fill_deadlock(gs.board)
            gs.board.score = 1200
            # 不手动触发胜负/结算，交给 main 循环内 game_page.update(dt) 自然进入结果页
            return []
        if pm_obj.current_page is result_page and result_page.btn_revive.visible \
                and st["revive_stage"] < 2:
            if st["result_seen_tick"] is None:
                st["result_seen_tick"] = tick
            # 等淡入过渡完全结束（phase=""）后再点击，避免过渡中路由请求被忽略
            if tick < st["result_seen_tick"] + 5:
                return []
            assert result_page._result_data.get("is_game_over") is True
            assert result_page._result_data.get("can_continue") is False
            s = st["revive_stage"]
            st["revive_stage"] += 1
            return _mouse_click_seq(result_page.btn_revive.rect.center, s)
        if st["revive_stage"] >= 2 and pm_obj.current_page is game_page \
                and game_page._game_state and game_page._game_state.state == GameState.STATE_PLAYING:
            st["quit_tick"] = tick + 1
        return []

    try:
        _run_real_main(pm, get_events)
        assert st["revive_stage"] == 2, "应真实点击了结算页复活按钮"
        assert pm.current_page is game_page
        assert game_page._game_state is captured["gs"]
        assert game_page._game_state.state == GameState.STATE_PLAYING
        assert game_page._game_state.board.keep_playing is False
        assert len(game_page._game_state.board.get_all_tiles()) == 34
        assert len(game_page._toasts) >= 1
        assert any(item["kind"] == "revive" for item in game_page._toasts)
        assert len(game_page.particles.particles) > 0
    finally:
        game_page.on_leave()
        _restore_default_redirect()


def test_main_routing_nonclassic_win_no_revive_and_failure_stays_on_result(tmp_path):
    """真实 main() 路由：挑战胜利无继续按钮、R 无效；强制 revive_game 失败也留在结算页"""
    redirect_data_dir(str(tmp_path))
    pm = _make_isolated_pm()
    game_page = pm.get_page("game")
    result_page = pm.get_page("result")
    challenge_center = pm.get_page("menu").mode_cards[2].rect.center
    st = {
        "menu_stage": 0, "win_set": False, "r_sent": False, "r_tick": 0,
        "result_seen_tick": None, "force_sent": False,
        "quit_tick": None, "tick_now": 0, "route_tick": 0,
    }
    route_state = {"returned": False}
    orig_update = result_page.update

    def get_events(tick, pm_obj):
        if st["quit_tick"] is not None and tick >= st["quit_tick"]:
            return [pygame.event.Event(pygame.QUIT)]
        if pm_obj.current_page.name == "menu" and st["menu_stage"] < 2:
            s = st["menu_stage"]
            st["menu_stage"] += 1
            return _mouse_click_seq(challenge_center, s)
        if pm_obj.current_page is game_page and game_page._game_state \
                and not st["win_set"]:
            st["win_set"] = True
            game_page._game_state.board.max_tile = 128
            return []
        if pm_obj.current_page is result_page and st["win_set"]:
            if st["result_seen_tick"] is None:
                st["result_seen_tick"] = tick
            assert result_page.btn_revive.visible is False
            assert pm_obj.current_page is result_page
            if not st["r_sent"] and tick >= st["result_seen_tick"] + 5:
                st["r_sent"] = True
                st["r_tick"] = tick
                return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r)]
            if st["r_sent"] and not st["force_sent"] and tick >= st["r_tick"] + 8:
                # K_r 后 8 帧仍在结算页（未被路由走），再模拟边缘残留/外部 revive_game 请求
                assert not route_state["returned"]
                st["force_sent"] = True
        return []

    def update_and_route(dt):
        orig_update(dt)
        if st.get("force_sent") and not route_state["returned"] and pm.current_page is result_page:
            route_state["returned"] = True
            st["route_tick"] = st["tick_now"]
            return "revive_game"
        return None

    result_page.update = update_and_route

    def get_events_full(tick, pm_obj):
        st["tick_now"] = tick
        if st["quit_tick"] is None and route_state["returned"] and tick >= st["route_tick"] + 8:
            st["quit_tick"] = tick
        return get_events(tick, pm_obj)

    try:
        _run_real_main(pm, get_events_full)
        assert st["win_set"] is True and st["r_sent"] is True
        assert route_state["returned"] is True, "应执行过强制 revive_game 路由"
        assert pm.current_page is result_page, "复活失败后必须留在原结算页而非踢回主菜单"
        assert game_page._game_state.state == GameState.STATE_WIN
        assert game_page._game_state.board.keep_playing is False
        assert game_page._game_state.board.max_tile == 128
    finally:
        result_page.update = orig_update
        game_page.on_leave()
        _restore_default_redirect()


def test_main_pause_clears_input_queue_and_swipe_start_real_main_loop(tmp_path):
    """真实 main() pause/resume 路由：暂停清输入队列与手势起点，恢复后不自动走棋"""
    redirect_data_dir(str(tmp_path))
    pm = _make_isolated_pm()
    game_page = pm.get_page("game")
    menu_center = pm.get_page("menu").mode_cards[0].rect.center
    st = {
        "menu_stage": 0, "esc_pause": False, "esc_resume": False,
        "quit_tick": None, "moves_at_pause": None,
        "game_seen_tick": None, "pause_seen_tick": None,
    }

    def get_events(tick, pm_obj):
        if st["quit_tick"] is not None and tick >= st["quit_tick"]:
            return [pygame.event.Event(pygame.QUIT)]
        if pm_obj.current_page.name == "menu" and st["menu_stage"] < 2:
            s = st["menu_stage"]
            st["menu_stage"] += 1
            return _mouse_click_seq(menu_center, s)
        if pm_obj.current_page is game_page and game_page._game_state \
                and not st["esc_pause"]:
            if st["game_seen_tick"] is None:
                st["game_seen_tick"] = tick
            if tick < st["game_seen_tick"] + 5:
                return []
            st["esc_pause"] = True
            gs = game_page._game_state
            orig_p = gs.pause

            def wrapped_pause():
                orig_p()
                # 模拟暂停生效瞬间仍残留于缓冲区的方向键与进行中的手势
                game_page._input_queue.extend(["left", "right", "up"])
                game_page._swipe_start = (200, 220)

            gs.pause = wrapped_pause
            return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)]
        if pm_obj.current_page.name == "pause" and st["esc_pause"] and not st["esc_resume"]:
            if st["pause_seen_tick"] is None:
                st["pause_seen_tick"] = tick
            st["moves_at_pause"] = game_page._game_state.board.move_count
            assert len(game_page._input_queue) == 0
            assert game_page._swipe_start is None
            if tick < st["pause_seen_tick"] + 5:
                return []
            st["esc_resume"] = True
            return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)]
        if st["esc_resume"] and pm_obj.current_page is game_page \
                and game_page._game_state and game_page._game_state.state == GameState.STATE_PLAYING:
            if st["quit_tick"] is None:
                st["quit_tick"] = tick + 15  # 恢复后再跑约 1.5 秒帧，验证无缓存方向自动执行
        return []

    try:
        _run_real_main(pm, get_events)
        assert st["esc_pause"] and st["esc_resume"]
        assert st["moves_at_pause"] is not None
        assert pm.current_page is game_page
        assert game_page._game_state.state == GameState.STATE_PLAYING
        assert game_page._game_state.board.move_count == st["moves_at_pause"]
    finally:
        game_page.on_leave()
        _restore_default_redirect()
