# -*- coding: utf-8 -*-
# @Function: GameState 模型单元测试（6×6 爽快版）

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.data_paths import redirect_data_dir  # noqa: E402
redirect_data_dir(os.path.join(tempfile.gettempdir(), "2048_game_unittest_safe"))

from src.models.game_state import GameState
from src.models.board import GameBoard
from src.models.tile import Tile
from src.config import UNDO_LIMIT_DEFAULT


def _fill_board(board: GameBoard, pattern: list) -> None:
    """用指定模式填充棋盘（超出 pattern 的格子补 0，支持 6×6）"""
    n = board.size
    board.grid = [[None] * n for _ in range(n)]
    for r in range(n):
        for c in range(n):
            v = pattern[r][c] if r < len(pattern) and c < len(pattern[r]) else 0
            if v:
                board.set_tile(r, c, Tile(v, r, c))


def _deadlock_pattern(n: int) -> list:
    return [[2 if (r + c) % 2 == 0 else 4 for c in range(n)] for r in range(n)]


class TestGameState(unittest.TestCase):
    """GameState 运行时状态测试"""

    def test_initial_state(self):
        gs = GameState()
        self.assertEqual(gs.state, GameState.STATE_IDLE)
        self.assertIsNone(gs.board)
        self.assertEqual(gs.mode, "classic")

    def test_start_game_classic(self):
        gs = GameState()
        gs.start_game("classic")
        self.assertEqual(gs.state, GameState.STATE_PLAYING)
        self.assertEqual(gs.mode, "classic")
        self.assertIsInstance(gs.board, GameBoard)
        self.assertEqual(gs.undo_count, UNDO_LIMIT_DEFAULT)

    def test_start_game_timed(self):
        gs = GameState()
        gs.start_game("timed", {"time_limit": 60})
        self.assertEqual(gs.state, GameState.STATE_PLAYING)
        self.assertEqual(gs.mode, "timed")
        self.assertEqual(gs.time_remaining, 60)

    def test_pause_resume(self):
        gs = GameState()
        gs.start_game("classic")
        self.assertEqual(gs.state, GameState.STATE_PLAYING)

        gs.pause()
        self.assertEqual(gs.state, GameState.STATE_PAUSED)

        gs.resume()
        self.assertEqual(gs.state, GameState.STATE_PLAYING)

    def test_undo(self):
        gs = GameState()
        gs.start_game("classic")
        initial_undo = gs.undo_count

        _fill_board(gs.board, [
            [2, 2],
            [0, 0],
        ])
        gs.save_for_undo()
        gs.board.move("left")
        self.assertTrue(gs.undo())
        self.assertEqual(gs.undo_count, initial_undo)  # 无限撤销不扣次数
        self.assertEqual(gs.board.score, 0)
        self.assertEqual(gs.board.grid[0][0].value, 2)
        self.assertEqual(gs.board.grid[0][1].value, 2)

    def test_undo_no_moves(self):
        gs = GameState()
        gs.start_game("classic")
        gs.undo_count = 0
        self.assertFalse(gs.undo())

    def test_clean(self):
        gs = GameState()
        gs.start_game("classic")
        gs.clean_count = 1

        _fill_board(gs.board, [
            [2, 0, 0, 0],
            [0, 4, 0, 0],
        ])
        result = gs.use_clean()
        self.assertTrue(result)
        self.assertIsNone(gs.board.get_tile(0, 0))
        self.assertIsNotNone(gs.board.get_tile(1, 1))

    def test_check_game_over(self):
        gs = GameState()
        gs.start_game("classic")
        _fill_board(gs.board, _deadlock_pattern(gs.board.size))
        gs.board._check_game_state()
        self.assertTrue(gs.board.is_game_over)

    def test_check_win(self):
        gs = GameState()
        gs.start_game("classic")
        _fill_board(gs.board, [
            [1024, 1024, 0, 0],
        ])
        gs.board.move("left")
        self.assertTrue(gs.board.is_won)
        self.assertEqual(gs.board.grid[0][0].value, 2048)

    def test_game_over_state(self):
        gs = GameState()
        gs.start_game("classic")
        _fill_board(gs.board, _deadlock_pattern(gs.board.size))
        gs.board._check_game_state()
        self.assertTrue(gs.board.is_game_over)
        gs.update(0.016)
        self.assertEqual(gs.state, gs.STATE_GAME_OVER)


class TestGameBoardExtended(unittest.TestCase):
    """GameBoard 扩展测试"""

    def test_move_left(self):
        board = GameBoard()
        _fill_board(board, [[2, 2, 0, 0]])
        moved = board.move("left")
        self.assertTrue(moved)
        self.assertEqual(board.grid[0][0].value, 4)

    def test_move_right(self):
        board = GameBoard()
        _fill_board(board, [[0, 0, 2, 2]])
        moved = board.move("right")
        self.assertTrue(moved)
        self.assertEqual(board.grid[0][board.size - 1].value, 4)

    def test_move_up(self):
        board = GameBoard()
        _fill_board(board, [
            [2, 0, 0, 0],
            [2, 0, 0, 0],
        ])
        moved = board.move("up")
        self.assertTrue(moved)
        self.assertEqual(board.grid[0][0].value, 4)

    def test_move_down(self):
        board = GameBoard()
        pattern = [[0] * 4 for _ in range(6)]
        pattern[2][0] = 2
        pattern[3][0] = 2
        _fill_board(board, pattern)
        moved = board.move("down")
        self.assertTrue(moved)
        self.assertEqual(board.grid[board.size - 1][0].value, 4)

    def test_no_move(self):
        board = GameBoard()
        _fill_board(board, _deadlock_pattern(board.size))
        moved = board.move("left")
        self.assertFalse(moved)

    def test_get_empty_cells(self):
        board = GameBoard()
        _fill_board(board, [[2]])
        empty = board.get_empty_cells()
        self.assertEqual(len(empty), board.size * board.size - 1)

    def test_get_all_tiles(self):
        board = GameBoard()
        _fill_board(board, [
            [2, 0, 0, 0],
            [0, 4, 0, 0],
        ])
        tiles = board.get_all_tiles()
        self.assertEqual(len(tiles), 2)
        values = [t.value for t in tiles]
        self.assertIn(2, values)
        self.assertIn(4, values)

    def test_serialization_roundtrip(self):
        board = GameBoard()
        _fill_board(board, [
            [2, 0, 0, 0],
            [0, 4, 0, 0],
        ])
        board.score = 100

        data = board.to_dict()
        board2 = GameBoard.from_dict(data)

        self.assertEqual(board2.score, 100)
        self.assertEqual(board2.grid[0][0].value, 2)
        self.assertEqual(board2.grid[1][1].value, 4)


if __name__ == "__main__":
    unittest.main()
