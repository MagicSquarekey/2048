# -*- coding: utf-8 -*-
# @Function: GameBoard 数据模型 - 棋盘状态、滑动合并算法、游戏逻辑

import random
import copy
from typing import List, Optional, Tuple

from src.config import BOARD_SIZE, INITIAL_TILES, WIN_TILE
from src.models.tile import Tile


def simulate_move_values(grid, direction: str):
    """纯数值模拟一次滑动合并（不消耗随机数、不修改输入矩阵，兼容矩形矩阵）。

    Returns:
        (moved, gained, out_grid)：是否可移动、本次合并得分、模拟后的 rows×cols 数值矩阵（空格为 0）。
    """
    rows = len(grid) if grid is not None else 0
    if rows == 0:
        return False, 0, []
    cols = max((len(r) for r in grid if r is not None), default=0)
    out = [[0 for _ in range(cols)] for _ in range(rows)]
    if cols == 0 or direction not in ("left", "right", "up", "down"):
        return False, 0, out

    def _val(r: int, c: int):
        row = grid[r]
        return row[c] if row is not None and c < len(row) else 0

    gained = 0
    line_count = rows if direction in ("left", "right") else cols
    for line_idx in range(line_count):
        if direction in ("left", "right"):
            coords = [(line_idx, c) for c in range(cols)]
            if direction == "right":
                coords.reverse()
        else:
            coords = [(r, line_idx) for r in range(rows)]
            if direction == "down":
                coords.reverse()

        vals = []
        for r, c in coords:
            v = _val(r, c)
            if v:
                vals.append(int(v))

        merged_line = []
        i = 0
        while i < len(vals):
            if i + 1 < len(vals) and vals[i] == vals[i + 1]:
                nv = vals[i] * 2
                merged_line.append(nv)
                gained += nv
                i += 2
            else:
                merged_line.append(vals[i])
                i += 1

        for pos_idx, (r, c) in enumerate(coords):
            out[r][c] = merged_line[pos_idx] if pos_idx < len(merged_line) else 0

    moved = False
    for r in range(rows):
        for c in range(cols):
            if (_val(r, c) or 0) != out[r][c]:
                moved = True
                break
        if moved:
            break
    return moved, gained, out


def best_hint_direction(grid) -> Optional[str]:
    """按空格、角落、平滑度与合并收益计算推荐方向；无合法方向返回 None。"""
    rows = len(grid) if grid is not None else 0
    cols = max((len(r) for r in grid if r is not None), default=0) if rows else 0
    if rows == 0 or cols == 0:
        return None

    best_dir = None
    best_score = None
    for direction in ("left", "down", "right", "up"):
        moved, gained, out_grid = simulate_move_values(grid, direction)
        if not moved:
            continue

        empties = 0
        max_val, max_r, max_c = 0, 0, 0
        smooth = 0
        pairs = 0
        mono = 0
        for r in range(rows):
            for c in range(cols):
                v = out_grid[r][c]
                if not v:
                    empties += 1
                    continue
                if v > max_val:
                    max_val, max_r, max_c = v, r, c
                if c + 1 < cols and out_grid[r][c + 1]:
                    nb = out_grid[r][c + 1]
                    smooth += abs(v - nb)
                    if v == nb:
                        pairs += 1
                    if v < nb:
                        mono += 1
                if r + 1 < rows and out_grid[r + 1][c]:
                    nb = out_grid[r + 1][c]
                    smooth += abs(v - nb)
                    if v == nb:
                        pairs += 1
                    if v < nb:
                        mono += 1

        corner = 1 if (max_r in (0, rows - 1) and max_c in (0, cols - 1)) else 0
        score = (
            empties * 26 + corner * 95 + pairs * 14 + gained * 0.32
            - smooth * 0.65 - mono * 1.6
        )
        if best_score is None or score > best_score:
            best_score = score
            best_dir = direction
    return best_dir


class GameBoard:
    """2048 棋盘核心模型 / 2048 Board core model"""

    def __init__(self, size: int = BOARD_SIZE) -> None:
        """初始化空棋盘 / Initialize empty board"""
        self.size: int = size
        self.grid: List[List[Optional[Tile]]] = [
            [None for _ in range(size)] for _ in range(size)
        ]
        self.score: int = 0
        self.best_score: int = 0
        self.move_count: int = 0
        self.max_tile: int = 0
        self.is_game_over: bool = False
        self.is_won: bool = False
        self.keep_playing: bool = False       # 获胜后继续游戏
        self.last_move_score: int = 0         # 上一步得分
        self.merged_positions: List[Tuple[int, int]] = []  # 本次合并位置
        self.moved_tiles: List[Tuple[int, int, int, int]] = []  # (from_r, from_c, to_r, to_c)

    def reset(self) -> None:
        """重置棋盘 / Reset board"""
        self.grid = [
            [None for _ in range(self.size)] for _ in range(self.size)
        ]
        self.score = 0
        self.move_count = 0
        self.max_tile = 0
        self.is_game_over = False
        self.is_won = False
        self.keep_playing = False
        self.last_move_score = 0
        self.merged_positions = []
        self.moved_tiles = []
        # 生成初始方块
        for _ in range(INITIAL_TILES):
            self._spawn_tile()

    def get_tile(self, row: int, col: int) -> Optional[Tile]:
        """获取指定位置的方块 / Get tile at specified position"""
        if 0 <= row < self.size and 0 <= col < self.size:
            return self.grid[row][col]
        return None

    def set_tile(self, row: int, col: int, tile: Optional[Tile]) -> None:
        """设置指定位置的方块 / Set tile at specified position"""
        if 0 <= row < self.size and 0 <= col < self.size:
            self.grid[row][col] = tile
            if tile:
                tile.row = row
                tile.col = col

    def get_empty_cells(self) -> List[Tuple[int, int]]:
        """获取所有空单元格 / Get all empty cells"""
        cells = []
        for r in range(self.size):
            for c in range(self.size):
                if self.grid[r][c] is None:
                    cells.append((r, c))
        return cells

    def current_max(self) -> int:
        """返回当前盘面真实最大非空值（撤销/清块后随之回落）/ Live maximum on grid"""
        max_val = 0
        for row in self.grid:
            for tile in row:
                if tile is not None and tile.value > max_val:
                    max_val = tile.value
        return max_val

    def values_grid(self) -> List[List[Optional[int]]]:
        """提取纯数值矩阵（空格为 None），供提示算法无副作用使用 / Numeric value matrix"""
        return [
            [self.grid[r][c].value if self.grid[r][c] is not None else None
             for c in range(self.size)]
            for r in range(self.size)
        ]

    def _spawn_tile(self) -> Optional[Tile]:
        """升档刷砖：按当前盘面最大方块实时决定新砖档位 / Tiered tile spawn"""
        empty_cells = self.get_empty_cells()
        if not empty_cells:
            return None
        row, col = random.choice(empty_cells)
        cur_max = self.current_max()
        if cur_max >= 1024:
            value = 64
        elif cur_max >= 512:
            value = 32
        elif cur_max >= 256:
            value = 16
        elif cur_max >= 128:
            value = 8
        elif cur_max >= 64:
            value = 4
        else:
            value = 2
        tile = Tile(value=value, row=row, col=col, is_new=True)
        self.grid[row][col] = tile
        if value > self.max_tile:
            self.max_tile = value
        return tile

    def move(self, direction: str) -> bool:
        """
        执行滑动操作 / Execute a slide operation

        Args:
            direction: 方向 "up", "down", "left", "right" / Direction

        Returns:
            是否发生了移动（棋盘状态改变） / Whether the board state changed
        """
        if self.is_game_over or direction not in ("up", "down", "left", "right"):
            return False

        # 重置动画状态
        self.merged_positions = []
        self.moved_tiles = []
        self.last_move_score = 0

        # 根据方向执行滑动
        if direction == "up":
            moved = self._slide_up()
        elif direction == "down":
            moved = self._slide_down()
        elif direction == "left":
            moved = self._slide_left()
        elif direction == "right":
            moved = self._slide_right()
        else:
            return False

        if moved:
            self.move_count += 1
            # 生成新方块
            self._spawn_tile()
            # 检查游戏状态
            self._check_game_state()
            return True

        # 无效滑动不残留 prev_row/moved_tiles 动画标记，并收敛满盘死局状态
        for row in self.grid:
            for tile in row:
                if tile is not None:
                    tile.prev_row = None
                    tile.prev_col = None
        self.moved_tiles = []
        self._check_game_state()
        return False

    def _slide_left(self) -> bool:
        """向左滑动 / Slide left"""
        moved = False
        for row in range(self.size):
            # 提取非空方块
            tiles = [t for t in self.grid[row] if t is not None]
            # 合并相同方块
            merged = self._merge_line(tiles)
            # 填充到一行
            for col in range(self.size):
                old_tile = self.grid[row][col]
                new_tile = merged[col] if col < len(merged) else None
                if old_tile != new_tile:
                    moved = True
                if new_tile:
                    old_pos = (new_tile.row, new_tile.col)
                    new_tile.set_position(row, col, save_prev=True)
                    self.moved_tiles.append((old_pos[0], old_pos[1], row, col))
                self.grid[row][col] = new_tile
        return moved

    def _slide_right(self) -> bool:
        """向右滑动 / Slide right"""
        moved = False
        for row in range(self.size):
            # 提取非空方块（反序）
            tiles = [t for t in reversed(self.grid[row]) if t is not None]
            # 合并相同方块
            merged = self._merge_line(tiles)
            # 填充到一行（反序）
            for col in range(self.size):
                old_tile = self.grid[row][col]
                new_tile = merged[self.size - 1 - col] if (self.size - 1 - col) < len(merged) else None
                if old_tile != new_tile:
                    moved = True
                if new_tile:
                    old_pos = (new_tile.row, new_tile.col)
                    new_tile.set_position(row, col, save_prev=True)
                    self.moved_tiles.append((old_pos[0], old_pos[1], row, col))
                self.grid[row][col] = new_tile
        return moved

    def _slide_up(self) -> bool:
        """向上滑动 / Slide up"""
        moved = False
        for col in range(self.size):
            # 提取列中的非空方块
            tiles = [self.grid[row][col] for row in range(self.size) if self.grid[row][col] is not None]
            # 合并相同方块
            merged = self._merge_line(tiles)
            # 填充到一列
            for row in range(self.size):
                old_tile = self.grid[row][col]
                new_tile = merged[row] if row < len(merged) else None
                if old_tile != new_tile:
                    moved = True
                if new_tile:
                    old_pos = (new_tile.row, new_tile.col)
                    new_tile.set_position(row, col, save_prev=True)
                    self.moved_tiles.append((old_pos[0], old_pos[1], row, col))
                self.grid[row][col] = new_tile
        return moved

    def _slide_down(self) -> bool:
        """向下滑动 / Slide down"""
        moved = False
        for col in range(self.size):
            # 提取列中的非空方块（反序）
            tiles = [self.grid[row][col] for row in range(self.size - 1, -1, -1) if self.grid[row][col] is not None]
            # 合并相同方块
            merged = self._merge_line(tiles)
            # 填充到一列（反序）
            for row in range(self.size):
                old_tile = self.grid[row][col]
                new_tile = merged[self.size - 1 - row] if (self.size - 1 - row) < len(merged) else None
                if old_tile != new_tile:
                    moved = True
                if new_tile:
                    old_pos = (new_tile.row, new_tile.col)
                    new_tile.set_position(row, col, save_prev=True)
                    self.moved_tiles.append((old_pos[0], old_pos[1], row, col))
                self.grid[row][col] = new_tile
        return moved

    def _merge_line(self, tiles: List[Tile]) -> List[Tile]:
        """
        合并一行/列中的相同方块 / Merge identical tiles in a line
        
        算法：从左到右扫描，相邻相同则合并为一个更大的方块 / Scan left-to-right, merge adjacent identical tiles
        每次移动每个位置最多合并一次 / Each position merges at most once per move
        """
        result = []
        skip = False
        for i, tile in enumerate(tiles):
            if skip:
                skip = False
                continue
            if i + 1 < len(tiles) and tile.value == tiles[i + 1].value:
                # 合并
                new_value = tile.value * 2
                merged_tile = Tile(
                    value=new_value,
                    row=tile.row,
                    col=tile.col,
                    merged_from=(tile.value, tiles[i + 1].value),
                )
                result.append(merged_tile)
                # 更新分数
                self.score += new_value
                self.last_move_score += new_value
                # 更新最大方块
                if new_value > self.max_tile:
                    self.max_tile = new_value
                # 检查是否获胜
                if new_value >= WIN_TILE and not self.keep_playing:
                    self.is_won = True
                skip = True
            else:
                result.append(tile)
        return result

    def _check_game_state(self) -> None:
        """检查游戏是否结束 / Check if the game is over"""
        # 如果棋盘未满，游戏继续
        if len(self.get_empty_cells()) > 0:
            return
        # 检查是否有可合并的相邻方块
        for row in range(self.size):
            for col in range(self.size):
                val = self.grid[row][col].value if self.grid[row][col] else 0
                # 检查右边
                if col + 1 < self.size and self.grid[row][col + 1]:
                    if self.grid[row][col + 1].value == val:
                        return
                # 检查下面
                if row + 1 < self.size and self.grid[row + 1][col]:
                    if self.grid[row + 1][col].value == val:
                        return
        # 没有空位且没有可合并的方块
        self.is_game_over = True

    def can_move(self) -> bool:
        """检查是否还能移动 / Check if any move is possible"""
        # 有空位就能移动
        if len(self.get_empty_cells()) > 0:
            return True
        # 检查是否有可合并的相邻方块
        for row in range(self.size):
            for col in range(self.size):
                val = self.grid[row][col].value if self.grid[row][col] else 0
                if col + 1 < self.size and self.grid[row][col + 1]:
                    if self.grid[row][col + 1].value == val:
                        return True
                if row + 1 < self.size and self.grid[row + 1][col]:
                    if self.grid[row + 1][col].value == val:
                        return True
        return False

    def continue_after_win(self) -> None:
        """获胜后继续游戏 / Continue playing after winning"""
        self.keep_playing = True
        self.is_won = False

    def _clone_grid(self) -> List[List[Optional[Tile]]]:
        """深拷贝棋盘 / Deep copy the grid"""
        return copy.deepcopy(self.grid)

    def undo(self, prev_grid: List[List[Optional[Tile]]], prev_score: int) -> bool:
        """
        撤销上一步操作 / Undo the last move
        
        Args:
            prev_grid: 移动前的棋盘状态 / Grid state before the move
            prev_score: 移动前的分数 / Score before the move
            
        Returns:
            是否撤销成功 / Whether undo was successful
        """
        new_grid: List[List[Optional[Tile]]] = [
            [None for _ in range(self.size)] for _ in range(self.size)
        ]
        for r in range(min(self.size, len(prev_grid))):
            row = prev_grid[r]
            if row is None:
                continue
            for c in range(min(self.size, len(row))):
                cell = row[c]
                if cell is None:
                    continue
                if isinstance(cell, Tile):
                    tile = copy.deepcopy(cell)
                elif cell:
                    tile = Tile(value=int(cell), row=r, col=c)
                else:
                    continue
                tile.row, tile.col = r, c
                tile.reset_animation()
                new_grid[r][c] = tile

        self.grid = new_grid
        self.score = prev_score
        self.is_game_over = False
        self.last_move_score = 0
        self.merged_positions = []
        self.moved_tiles = []
        self.max_tile = self.current_max()
        self._check_game_state()
        return True

    def clean_min_tile(self) -> Optional[Tuple[int, int]]:
        """
        清理最小的方块 / Clean the smallest tile
        
        Returns:
            被清理的方块位置 / Position of the cleaned tile
            如果没有可清理的方块则返回 None / None if no tile can be cleaned
        """
        min_val = float("inf")
        min_pos = None
        for row in range(self.size):
            for col in range(self.size):
                tile = self.grid[row][col]
                if tile and tile.value < min_val:
                    min_val = tile.value
                    min_pos = (row, col)
        if min_pos:
            self.grid[min_pos[0]][min_pos[1]] = None
        return min_pos

    def get_all_tiles(self) -> List[Tile]:
        """获取所有方块 / Get all tiles"""
        tiles = []
        for row in range(self.size):
            for col in range(self.size):
                if self.grid[row][col]:
                    tiles.append(self.grid[row][col])
        return tiles

    def to_dict(self) -> dict:
        """序列化棋盘状态 / Serialize board state"""
        tiles_data = []
        for row in range(self.size):
            for col in range(self.size):
                if self.grid[row][col]:
                    tiles_data.append(self.grid[row][col].to_dict())
        return {
            "size": self.size,
            "tiles": tiles_data,
            "score": self.score,
            "move_count": self.move_count,
            "max_tile": self.max_tile,
            "is_game_over": self.is_game_over,
            "is_won": self.is_won,
            "keep_playing": self.keep_playing,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GameBoard":
        """从字典恢复棋盘 / Restore board from dictionary"""
        board = cls(size=data.get("size", BOARD_SIZE))
        board.score = data.get("score", 0)
        board.move_count = data.get("move_count", 0)
        board.max_tile = data.get("max_tile", 0)
        board.is_game_over = data.get("is_game_over", False)
        board.is_won = data.get("is_won", False)
        board.keep_playing = data.get("keep_playing", False)
        for tile_data in data.get("tiles", []):
            if not isinstance(tile_data, dict):
                continue
            try:
                tile = Tile.from_dict(tile_data)
            except (KeyError, TypeError, ValueError):
                continue
            if 0 <= tile.row < board.size and 0 <= tile.col < board.size:
                board.grid[tile.row][tile.col] = tile
        return board

    simulate_move_values = staticmethod(simulate_move_values)
    best_hint_direction = staticmethod(best_hint_direction)

    def __repr__(self) -> str:
        """棋盘的字符串表示 / String representation of the board"""
        lines = []
        lines.append(f"GameBoard(score={self.score}, moves={self.move_count})")
        for row in range(self.size):
            row_vals = []
            for col in range(self.size):
                tile = self.grid[row][col]
                row_vals.append(f"{tile.value:4d}" if tile else "   .")
            lines.append(" ".join(row_vals))
        return "\n".join(lines)
