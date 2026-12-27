# -*- coding: utf-8 -*-
# @Function: 用户场景集成测试 - 模拟完整用户操作流程（6×6 爽快版）

import os
import sys
import time
import unittest
import tempfile
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.data_paths import redirect_data_dir  # noqa: E402
redirect_data_dir(os.path.join(tempfile.gettempdir(), "2048_game_unittest_safe"))

from src.models.board import GameBoard
from src.models.tile import Tile
from src.models.game_state import GameState
from src.config import UNDO_LIMIT_DEFAULT
from src.models.data_manager import DataManager
from src.models.achievements import ACHIEVEMENTS, check_achievements


def _count_tiles(board: GameBoard) -> int:
    return len(board.get_all_tiles())


def _board_has_value(board: GameBoard, value: int) -> bool:
    return any(t.value == value for t in board.get_all_tiles())


def _fill_board_with_pattern(board: GameBoard, pattern: list) -> None:
    """用指定模式填充棋盘（超出 pattern 范围补 0，适配 6×6）"""
    board.grid = [[None] * board.size for _ in range(board.size)]
    for r in range(board.size):
        for c in range(board.size):
            v = pattern[r][c] if r < len(pattern) and c < len(pattern[r]) else 0
            if v:
                board.set_tile(r, c, Tile(v, r, c))


def _deadlock_pattern(n: int) -> list:
    """N×N 满盘交错死局矩阵"""
    return [[2 if (r + c) % 2 == 0 else 4 for c in range(n)] for r in range(n)]


class TestUserScenario_StartGame(unittest.TestCase):
    def setUp(self):
        DataManager._instance = None
        self.dm = DataManager()

    def test_start_classic_game(self):
        gs = GameState()
        gs.start_game("classic")
        self.assertEqual(gs.state, GameState.STATE_PLAYING)
        self.assertEqual(gs.mode, "classic")
        self.assertIsNotNone(gs.board)
        self.assertGreaterEqual(_count_tiles(gs.board), 2)
        self.assertEqual(gs.undo_count, UNDO_LIMIT_DEFAULT)

    def test_board_has_valid_initial_tiles(self):
        gs = GameState()
        gs.start_game("classic")
        for tile in gs.board.get_all_tiles():
            self.assertEqual(tile.value, 2)
            self.assertTrue(tile.is_new)


class TestUserScenario_GamePlay(unittest.TestCase):
    def setUp(self):
        self.gs = GameState()
        self.gs.start_game("classic")

    def test_move_left_merges(self):
        _fill_board_with_pattern(self.gs.board, [[2, 2, 0, 0]])
        self.gs.save_for_undo()
        with patch.object(self.gs.board, "_spawn_tile"):
            moved = self.gs.board.move("left")
        self.assertTrue(moved)
        self.assertEqual(self.gs.board.grid[0][0].value, 4)
        self.assertIsNone(self.gs.board.grid[0][1])
        self.assertEqual(self.gs.board.score, 4)

    def test_move_right_merges(self):
        _fill_board_with_pattern(self.gs.board, [[0, 0, 2, 2]])
        moved = self.gs.board.move("right")
        self.assertTrue(moved)
        self.assertEqual(self.gs.board.grid[0][self.gs.board.size - 1].value, 4)

    def test_move_up_merges(self):
        _fill_board_with_pattern(self.gs.board, [
            [2, 0, 0, 0],
            [2, 0, 0, 0],
        ])
        moved = self.gs.board.move("up")
        self.assertTrue(moved)
        self.assertEqual(self.gs.board.grid[0][0].value, 4)

    def test_move_down_merges(self):
        pattern = [[0, 0, 0, 0] for _ in range(self.gs.board.size)]
        pattern[2][0] = 2
        pattern[3][0] = 2
        _fill_board_with_pattern(self.gs.board, pattern)
        moved = self.gs.board.move("down")
        self.assertTrue(moved)
        self.assertEqual(self.gs.board.grid[self.gs.board.size - 1][0].value, 4)

    def test_score_accumulates(self):
        _fill_board_with_pattern(self.gs.board, [[2, 2, 0, 0]])
        self.gs.board.move("left")
        score1 = self.gs.board.score

        _fill_board_with_pattern(self.gs.board, [[4, 4, 0, 0]])
        self.gs.board.score = 0
        self.gs.board.move("left")
        score2 = self.gs.board.score

        self.assertEqual(score1, 4)
        self.assertEqual(score2, 8)

    def test_different_values_dont_merge(self):
        _fill_board_with_pattern(self.gs.board, [[2, 4, 0, 0]])
        self.assertFalse(self.gs.board.move("left"))

    def test_move_adds_new_tile(self):
        _fill_board_with_pattern(self.gs.board, [[2, 2, 0, 0]])
        self.gs.board.move("left")
        self.assertEqual(_count_tiles(self.gs.board), 2)


class TestUserScenario_Props(unittest.TestCase):
    def setUp(self):
        self.gs = GameState()
        self.gs.start_game("classic")

    def test_undo_restores_previous_state(self):
        _fill_board_with_pattern(self.gs.board, [[2, 2, 0, 0]])
        original_score = self.gs.board.score

        self.gs.save_for_undo()
        self.gs.board.move("left")
        self.assertGreater(self.gs.board.score, 0)

        result = self.gs.undo()
        self.assertTrue(result)
        self.assertEqual(self.gs.board.score, original_score)

    def test_undo_multiple_steps_unlimited(self):
        """连续多步快照可连续撤销且不扣次数"""
        initial = self.gs.undo_count
        snapshots = []
        for step in range(5):
            snapshots.append((self.gs.board._clone_grid(), self.gs.board.score,
                              self.gs.board.move_count))
            self.gs.save_for_undo()
            self.gs.board.move("left" if step % 2 == 0 else "down")

        for prev_grid, prev_score, prev_moves in reversed(snapshots):
            self.assertTrue(self.gs.undo())
            self.assertEqual(self.gs.board.score, prev_score)
            self.assertEqual(self.gs.board.move_count, prev_moves)
            for r in range(self.gs.board.size):
                for c in range(self.gs.board.size):
                    exp = prev_grid[r][c].value if prev_grid[r][c] else None
                    got = self.gs.board.grid[r][c].value if self.gs.board.grid[r][c] else None
                    self.assertEqual(got, exp)
        self.assertEqual(self.gs.undo_count, initial)
        self.assertFalse(self.gs.undo())

    def test_no_undo_when_history_empty(self):
        """undo_count=0 但有历史仍可撤销；历史为空才返回 False"""
        self.gs.undo_count = 0
        self.assertFalse(self.gs.undo())

        _fill_board_with_pattern(self.gs.board, [[2, 2, 0, 0]])
        self.gs.save_for_undo()
        self.gs.board.move("left")
        self.assertTrue(self.gs.undo())
        self.assertEqual(self.gs.undo_count, 0)
        self.assertFalse(self.gs.undo())

    def test_clean_removes_smallest_tile(self):
        """模型层旧清理接口兼容保留"""
        _fill_board_with_pattern(self.gs.board, [
            [2, 0, 0, 0],
            [0, 4, 0, 0],
            [0, 0, 8, 0],
        ])
        self.gs.clean_count = 1
        occupied_before = _count_tiles(self.gs.board)
        result = self.gs.use_clean()
        occupied_after = _count_tiles(self.gs.board)

        self.assertTrue(result)
        self.assertEqual(occupied_after, occupied_before - 1)
        self.assertFalse(_board_has_value(self.gs.board, 2))
        self.assertTrue(_board_has_value(self.gs.board, 4))
        self.assertTrue(_board_has_value(self.gs.board, 8))

    def test_no_clean_when_no_count(self):
        self.gs.clean_count = 0
        self.assertFalse(self.gs.use_clean())


class TestUserScenario_GameEnd(unittest.TestCase):
    def setUp(self):
        self.gs = GameState()
        self.gs.start_game("classic")

    def test_win_detection(self):
        _fill_board_with_pattern(self.gs.board, [[1024, 1024, 0, 0]])
        self.gs.board.move("left")
        self.assertTrue(self.gs.board.is_won)

    def test_win_at_1024_plus_1024(self):
        _fill_board_with_pattern(self.gs.board, [[1024, 1024, 0, 0]])
        self.gs.board.move("left")
        self.assertTrue(self.gs.board.is_won)
        self.assertEqual(self.gs.board.grid[0][0].value, 2048)

    def test_game_over_detection(self):
        _fill_board_with_pattern(self.gs.board, _deadlock_pattern(self.gs.board.size))
        self.gs.board._check_game_state()
        self.assertTrue(self.gs.board.is_game_over)

    def test_not_game_over_with_empty_cell(self):
        pattern = _deadlock_pattern(self.gs.board.size)
        pattern[self.gs.board.size - 1][self.gs.board.size - 1] = 0
        _fill_board_with_pattern(self.gs.board, pattern)
        self.gs.board._check_game_state()
        self.assertFalse(self.gs.board.is_game_over)

    def test_not_game_over_with_adjacent_same(self):
        pattern = _deadlock_pattern(self.gs.board.size)
        # 在最后一行制造一对相邻相同且不与上一行冲突：改最后一格与其左邻同为 8
        last = self.gs.board.size - 1
        pattern[last][last - 1] = 16
        pattern[last][last] = 16
        _fill_board_with_pattern(self.gs.board, pattern)
        self.gs.board._check_game_state()
        self.assertFalse(self.gs.board.is_game_over)

    def test_keep_playing_after_win(self):
        _fill_board_with_pattern(self.gs.board, [[1024, 1024, 0, 0]])
        self.gs.board.move("left")
        self.assertTrue(self.gs.board.is_won)

        self.gs.board.continue_after_win()
        self.assertFalse(self.gs.board.is_won)
        self.assertTrue(self.gs.board.keep_playing)


class TestUserScenario_TimedMode(unittest.TestCase):
    def test_start_timed_mode(self):
        gs = GameState()
        gs.start_game("timed", {"time_limit": 60})
        self.assertEqual(gs.mode, "timed")
        self.assertEqual(gs.time_remaining, 60)

    def test_time_tick(self):
        gs = GameState()
        gs.start_game("timed", {"time_limit": 60})
        # 通过真实时钟起点前移 1.2 秒驱动模型计时（ceil 后落在 59）
        gs.start_time -= 1.2
        gs.update(0.016)
        self.assertEqual(gs.time_remaining, 59)

    def test_time_up_game_over(self):
        gs = GameState()
        gs.start_game("timed", {"time_limit": 60, "target_score": 500})
        gs.board.score = 0
        gs.start_time -= 61
        gs.update(0.016)
        self.assertEqual(gs.time_remaining, 0)
        self.assertEqual(gs.state, gs.STATE_GAME_OVER)


class TestUserScenario_ChallengeMode(unittest.TestCase):
    def test_start_challenge_mode(self):
        gs = GameState()
        gs.start_game("challenge", {"move_limit": 100, "target_tile": 128})
        self.assertEqual(gs.mode, "challenge")
        self.assertEqual(gs.move_limit, 100)
        self.assertEqual(gs.target_tile, 128)

        default_gs = GameState()
        default_gs.start_game("challenge")
        self.assertEqual(default_gs.move_limit, 100)
        self.assertEqual(default_gs.target_tile, 128)

    def test_move_count_increases(self):
        gs = GameState()
        gs.start_game("challenge", {"move_limit": 100, "target_tile": 128})
        _fill_board_with_pattern(gs.board, [[2, 2, 0, 0]])
        initial_count = gs.board.move_count
        gs.board.move("left")
        self.assertEqual(gs.board.move_count, initial_count + 1)

    def test_target_tile_check(self):
        gs = GameState()
        gs.start_game("challenge", {"move_limit": 100, "target_tile": 128})
        gs.board.max_tile = 128
        gs.update(0.016)
        self.assertGreaterEqual(gs.board.max_tile, gs.target_tile)
        self.assertEqual(gs.state, gs.STATE_WIN)
        self.assertTrue(gs.board.is_won)


class TestUserScenario_PauseResume(unittest.TestCase):
    def test_pause_game(self):
        gs = GameState()
        gs.start_game("classic")
        gs.pause()
        self.assertEqual(gs.state, GameState.STATE_PAUSED)

    def test_resume_game(self):
        gs = GameState()
        gs.start_game("classic")
        gs.pause()
        gs.resume()
        self.assertEqual(gs.state, GameState.STATE_PLAYING)

    def test_pause_preserves_board(self):
        gs = GameState()
        gs.start_game("classic")
        _fill_board_with_pattern(gs.board, [[2]])
        gs.pause()
        tile = gs.board.get_tile(0, 0)
        self.assertIsNotNone(tile)
        self.assertEqual(tile.value, 2)

    def test_no_pause_when_not_playing(self):
        gs = GameState()
        gs.state = GameState.STATE_IDLE
        gs.pause()
        self.assertEqual(gs.state, GameState.STATE_IDLE)

    def test_no_resume_when_not_paused(self):
        gs = GameState()
        gs.start_game("classic")
        gs.resume()
        self.assertEqual(gs.state, GameState.STATE_PLAYING)


class TestUserScenario_DataPersistence(unittest.TestCase):
    def setUp(self):
        DataManager._instance = None
        self.dm = DataManager()
        self.dm.reset_data()

    def test_high_score_saved(self):
        self.dm.update_high_score(1000)
        self.assertEqual(self.dm.get("high_score"), 1000)

    def test_high_score_not_decreased(self):
        self.dm.update_high_score(1000)
        self.dm.update_high_score(500)
        self.assertEqual(self.dm.get("high_score"), 1000)

    def test_total_games_increases(self):
        initial = self.dm.get("total_games")
        self.dm.increment_games()
        self.assertEqual(self.dm.get("total_games"), initial + 1)

    def test_max_tile_updated(self):
        self.dm.update_max_tile(512)
        self.assertEqual(self.dm.get("max_tile"), 512)

    def test_settings_saved(self):
        self.dm.update_setting("sound_enabled", False)
        self.assertFalse(self.dm.get_settings()["sound_enabled"])
        self.dm.update_setting("sound_enabled", True)

    def test_achievement_unlocked(self):
        self.dm.add_achievement("first_128")
        self.assertTrue(self.dm.has_achievement("first_128"))

    def test_achievement_not_duplicated(self):
        self.dm.add_achievement("first_128")
        self.dm.add_achievement("first_128")
        self.assertEqual(self.dm.get("achievements").count("first_128"), 1)


class TestUserScenario_Achievements(unittest.TestCase):
    def setUp(self):
        DataManager._instance = None
        self.dm = DataManager()
        self.dm.reset_data()

    def test_first_128_achievement(self):
        newly = check_achievements(max_tile=128, total_games=0, high_score=0)
        self.assertIn("first_128", newly)

    def test_first_2048_achievement(self):
        newly = check_achievements(max_tile=2048, total_games=0, high_score=0)
        self.assertIn("first_2048", newly)

    def test_games_10_achievement(self):
        for _ in range(10):
            self.dm.increment_games()
        newly = check_achievements(max_tile=0, total_games=10, high_score=0)
        self.assertIn("games_10", newly)

    def test_no_repeat_achievement(self):
        self.dm.add_achievement("first_128")
        newly = check_achievements(max_tile=128, total_games=0, high_score=0)
        self.assertNotIn("first_128", newly)

    def test_achievement_definitions_complete(self):
        self.assertEqual(len(ACHIEVEMENTS), 9)
        for key, ach in ACHIEVEMENTS.items():
            self.assertIn("name", ach)
            self.assertIn("description", ach)
            self.assertIn("icon", ach)
            self.assertIn("condition", ach)


class TestUserScenario_Serialization(unittest.TestCase):
    def test_save_load_board(self):
        board = GameBoard()
        _fill_board_with_pattern(board, [
            [2, 0, 0, 0],
            [0, 128, 0, 0],
        ])
        board.score = 500
        data = board.to_dict()
        board2 = GameBoard.from_dict(data)
        self.assertEqual(board2.score, 500)
        self.assertEqual(board2.grid[0][0].value, 2)
        self.assertEqual(board2.grid[1][1].value, 128)

    def test_undo_state_save_restore(self):
        gs = GameState()
        gs.start_game("classic")
        _fill_board_with_pattern(gs.board, [[2, 2, 0, 0]])
        gs.save_for_undo()
        self.assertTrue(gs.board.move("left"))
        self.assertTrue(gs.undo())
        self.assertEqual(gs.board.grid[0][0].value, 2)
        self.assertEqual(gs.board.grid[0][1].value, 2)


class TestUserScenario_TileProbability(unittest.TestCase):
    def test_spawn_tile_is_2_or_4(self):
        for _ in range(100):
            board = GameBoard()
            tile = board._spawn_tile()
            if tile:
                self.assertIn(tile.value, [2, 4])

    def test_spawn_tile_in_empty_cell(self):
        board = GameBoard()
        _fill_board_with_pattern(board, [[2]])
        tile = board._spawn_tile()
        if tile:
            self.assertNotEqual((tile.row, tile.col), (0, 0))


class TestUserScenario_EdgeCases(unittest.TestCase):
    def test_move_empty_board(self):
        board = GameBoard()
        board.grid = [[None] * board.size for _ in range(board.size)]
        self.assertFalse(board.move("left"))

    def test_full_board_no_merge_possible(self):
        board = GameBoard()
        _fill_board_with_pattern(board, _deadlock_pattern(board.size))
        self.assertEqual(len(board.get_empty_cells()), 0)
        board._check_game_state()
        self.assertTrue(board.is_game_over)

    def test_single_tile_move(self):
        board = GameBoard()
        _fill_board_with_pattern(board, [
            [0, 0, 0, 0],
            [0, 2, 0, 0],
        ])
        moved = board.move("left")
        self.assertTrue(moved)
        moved_tile = board.grid[1][0]
        self.assertEqual(moved_tile.value, 2)
        for r in range(board.size):
            for c in range(board.size):
                t = board.grid[r][c]
                if t and t is not moved_tile and t.is_new:
                    board.grid[r][c] = None
        self.assertEqual(board.grid[1][0].value, 2)
        self.assertIsNone(board.grid[1][1])

    def test_chain_merge_left(self):
        board = GameBoard()
        _fill_board_with_pattern(board, [[2, 2, 2, 2]])
        board.move("left")
        self.assertEqual(board.grid[0][0].value, 4)
        self.assertEqual(board.grid[0][1].value, 4)

    def test_large_tile_merge(self):
        board = GameBoard()
        _fill_board_with_pattern(board, [[1024, 1024, 0, 0]])
        board.move("left")
        self.assertEqual(board.grid[0][0].value, 2048)
        self.assertEqual(board.score, 2048)


class TestUserScenario_I18n(unittest.TestCase):
    def test_default_language_is_chinese(self):
        from src.i18n import get_language
        self.assertEqual(get_language(), "zh")

    def test_translate_chinese(self):
        from src.i18n import t
        self.assertEqual(t("mode_classic"), "经典模式")

    def test_translate_english(self):
        from src.i18n import t, set_language
        try:
            set_language("en")
            self.assertEqual(t("mode_classic"), "Classic")
        finally:
            set_language("zh")

    def test_missing_key_returns_key(self):
        from src.i18n import t
        self.assertEqual(t("nonexistent_key_xyz"), "nonexistent_key_xyz")


class TestUserScenario_Config(unittest.TestCase):
    def test_board_size_is_6x6(self):
        from src.config import BOARD_SIZE
        self.assertEqual(BOARD_SIZE, 6)

    def test_window_size(self):
        from src.config import WINDOW_WIDTH, WINDOW_HEIGHT
        self.assertEqual(WINDOW_WIDTH, 800)
        self.assertEqual(WINDOW_HEIGHT, 600)

    def test_initial_tiles_count(self):
        from src.config import INITIAL_TILES
        self.assertEqual(INITIAL_TILES, 2)

    def test_win_tile_value(self):
        from src.config import WIN_TILE
        self.assertEqual(WIN_TILE, 2048)


class TestUserScenario_FullFlow(unittest.TestCase):
    def test_play_until_merge(self):
        gs = GameState()
        gs.start_game("classic")
        _fill_board_with_pattern(gs.board, [[2, 2, 0, 0]])
        gs.board.score = 0

        gs.save_for_undo()
        self.assertEqual(gs.board.score, 0)
        gs.board.move("left")
        self.assertEqual(gs.board.score, 4)

        self.assertTrue(gs.undo())
        self.assertEqual(gs.board.score, 0)

    def test_play_and_lose(self):
        gs = GameState()
        gs.start_game("classic")
        _fill_board_with_pattern(gs.board, _deadlock_pattern(gs.board.size))
        gs.board._check_game_state()
        self.assertTrue(gs.board.is_game_over)
        gs.update(0.016)
        self.assertEqual(gs.state, gs.STATE_GAME_OVER)

    def test_play_and_win(self):
        gs = GameState()
        gs.start_game("classic")
        _fill_board_with_pattern(gs.board, [[1024, 1024, 0, 0]])
        gs.board.move("left")
        self.assertTrue(gs.board.is_won)
        self.assertEqual(gs.board.grid[0][0].value, 2048)


if __name__ == "__main__":
    unittest.main()
