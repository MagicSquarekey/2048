# -*- coding: utf-8 -*-
# @Function: 核心模型单元测试 - GameBoard 滑动合并算法测试（6×6 爽快版）

import unittest
from src.config import BOARD_SIZE
from src.models.board import GameBoard
from src.models.tile import Tile


def _empty_grid(size: int):
    return [[None] * size for _ in range(size)]


def _fill_values(board: GameBoard, values: list) -> None:
    n = board.size
    board.grid = _empty_grid(n)
    for r in range(n):
        for c in range(n):
            v = values[r][c] if r < len(values) and c < len(values[r]) else 0
            if v:
                board.set_tile(r, c, Tile(value=v, row=r, col=c))


def _deadlock_values(n: int) -> list:
    return [[2 if (r + c) % 2 == 0 else 4 for c in range(n)] for r in range(n)]


class TestTile(unittest.TestCase):
    """Tile 模型测试"""

    def test_create_tile(self):
        tile = Tile(value=2, row=0, col=0)
        self.assertEqual(tile.value, 2)
        self.assertEqual(tile.row, 0)
        self.assertEqual(tile.col, 0)
        self.assertTrue(tile.is_new)

    def test_set_position(self):
        tile = Tile(value=4, row=1, col=1)
        tile.set_position(2, 3, save_prev=True)
        self.assertEqual(tile.row, 2)
        self.assertEqual(tile.col, 3)
        self.assertEqual(tile.prev_row, 1)
        self.assertEqual(tile.prev_col, 1)

    def test_to_dict(self):
        tile = Tile(value=8, row=2, col=3)
        data = tile.to_dict()
        self.assertEqual(data, {"value": 8, "row": 2, "col": 3})

    def test_from_dict(self):
        data = {"value": 16, "row": 1, "col": 2}
        tile = Tile.from_dict(data)
        self.assertEqual(tile.value, 16)
        self.assertEqual(tile.row, 1)
        self.assertEqual(tile.col, 2)
        self.assertFalse(tile.is_new)


class TestGameBoard(unittest.TestCase):
    """GameBoard 棋盘核心逻辑测试"""

    def test_initial_state(self):
        board = GameBoard()
        board.reset()
        tiles = board.get_all_tiles()
        self.assertEqual(len(tiles), 2)
        for tile in tiles:
            self.assertEqual(tile.value, 2)  # 空盘升档刷砖档位为 2
        self.assertEqual(board.score, 0)
        self.assertFalse(board.is_game_over)
        self.assertFalse(board.is_won)

    def test_empty_cells(self):
        board = GameBoard()
        board.reset()
        empty = board.get_empty_cells()
        self.assertEqual(len(empty), BOARD_SIZE * BOARD_SIZE - 2)

    def test_slide_left(self):
        board = GameBoard()
        board.grid = _empty_grid(board.size)
        board.grid[0][0] = Tile(value=2, row=0, col=0)
        board.grid[0][2] = Tile(value=2, row=0, col=2)
        moved = board._slide_left()
        self.assertTrue(moved)
        self.assertEqual(board.grid[0][0].value, 4)
        for c in range(1, board.size):
            self.assertIsNone(board.grid[0][c])
        self.assertEqual(board.score, 4)

    def test_slide_right(self):
        board = GameBoard()
        board.grid = _empty_grid(board.size)
        board.grid[0][0] = Tile(value=2, row=0, col=0)
        board.grid[0][2] = Tile(value=2, row=0, col=2)
        moved = board._slide_right()
        self.assertTrue(moved)
        last = board.size - 1
        for c in range(last):
            self.assertIsNone(board.grid[0][c])
        self.assertIsNotNone(board.grid[0][last])
        self.assertEqual(board.grid[0][last].value, 4)
        self.assertEqual(board.score, 4)

    def test_slide_up(self):
        board = GameBoard()
        board.grid = _empty_grid(board.size)
        board.grid[0][0] = Tile(value=4, row=0, col=0)
        board.grid[2][0] = Tile(value=4, row=2, col=0)
        moved = board._slide_up()
        self.assertTrue(moved)
        self.assertEqual(board.grid[0][0].value, 8)
        for r in range(1, board.size):
            self.assertIsNone(board.grid[r][0])
        self.assertEqual(board.score, 8)

    def test_slide_down(self):
        board = GameBoard()
        board.grid = _empty_grid(board.size)
        board.grid[0][0] = Tile(value=2, row=0, col=0)
        board.grid[2][0] = Tile(value=2, row=2, col=0)
        moved = board._slide_down()
        self.assertTrue(moved)
        last = board.size - 1
        for r in range(last):
            self.assertIsNone(board.grid[r][0])
        self.assertIsNotNone(board.grid[last][0])
        self.assertEqual(board.grid[last][0].value, 4)
        self.assertEqual(board.score, 4)

    def test_merge_multiple(self):
        board = GameBoard()
        board.grid = _empty_grid(board.size)
        for c in range(4):
            board.grid[0][c] = Tile(value=2, row=0, col=c)
        moved = board._slide_left()
        self.assertTrue(moved)
        self.assertEqual(board.grid[0][0].value, 4)
        self.assertEqual(board.grid[0][1].value, 4)
        for c in range(2, board.size):
            self.assertIsNone(board.grid[0][c])
        self.assertEqual(board.score, 8)

    def test_no_merge_different_values(self):
        board = GameBoard()
        board.grid = _empty_grid(board.size)
        board.grid[0][0] = Tile(value=2, row=0, col=0)
        board.grid[0][1] = Tile(value=4, row=0, col=1)
        moved = board._slide_left()
        self.assertFalse(moved)

    def test_win_condition(self):
        board = GameBoard()
        board.grid = _empty_grid(board.size)
        board.grid[0][0] = Tile(value=1024, row=0, col=0)
        board.grid[0][1] = Tile(value=1024, row=0, col=1)
        board._slide_left()
        self.assertTrue(board.is_won)
        self.assertEqual(board.grid[0][0].value, 2048)

    def test_game_over_detection(self):
        board = GameBoard()
        _fill_values(board, _deadlock_values(board.size))
        board._check_game_state()
        self.assertTrue(board.is_game_over)

    def test_undo(self):
        board = GameBoard()
        board.grid = _empty_grid(board.size)
        board.grid[0][0] = Tile(value=2, row=0, col=0)
        board.grid[0][2] = Tile(value=2, row=0, col=2)
        board.score = 0

        prev_grid = board._clone_grid()
        prev_score = board.score

        board._slide_left()
        self.assertEqual(board.score, 4)

        board.undo(prev_grid, prev_score)
        self.assertEqual(board.score, 0)
        self.assertEqual(board.grid[0][0].value, 2)
        self.assertEqual(board.grid[0][2].value, 2)

    def test_clean_min_tile(self):
        board = GameBoard()
        board.grid = _empty_grid(board.size)
        board.grid[0][0] = Tile(value=2, row=0, col=0)
        board.grid[0][1] = Tile(value=4, row=0, col=1)
        board.grid[0][2] = Tile(value=8, row=0, col=2)

        pos = board.clean_min_tile()
        self.assertEqual(pos, (0, 0))
        self.assertIsNone(board.grid[0][0])

    def test_serialization(self):
        board = GameBoard()
        board.grid = _empty_grid(board.size)
        board.grid[0][0] = Tile(value=2, row=0, col=0)
        board.grid[1][1] = Tile(value=4, row=1, col=1)
        board.score = 100

        data = board.to_dict()
        restored = GameBoard.from_dict(data)

        self.assertEqual(restored.score, 100)
        self.assertEqual(restored.size, BOARD_SIZE)
        self.assertIsNotNone(restored.grid[0][0])
        self.assertEqual(restored.grid[0][0].value, 2)
        self.assertIsNotNone(restored.grid[1][1])
        self.assertEqual(restored.grid[1][1].value, 4)


if __name__ == "__main__":
    unittest.main()
