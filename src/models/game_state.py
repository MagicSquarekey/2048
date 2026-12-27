# -*- coding: utf-8 -*-
# @Function: GameState - 游戏运行时状态管理（无限撤销、限时目标、无限复活）

import copy
import math
import time
from typing import Optional, Dict, Any, List

from src.config import UNDO_LIMIT_DEFAULT, CLEAN_LIMIT_DEFAULT
from src.models.board import GameBoard
from src.models.tile import Tile


class GameState:
    """游戏运行时状态 / Runtime game state"""

    STATE_IDLE = "idle"
    STATE_PLAYING = "playing"
    STATE_PAUSED = "paused"
    STATE_WIN = "win"
    STATE_GAME_OVER = "game_over"

    def __init__(self) -> None:
        """初始化游戏状态 / Initialize game state"""
        self.state: str = self.STATE_IDLE
        self.mode: str = "classic"
        self.board: Optional[GameBoard] = None
        self.start_time: float = 0
        self.pause_time: float = 0
        self.total_pause_duration: float = 0
        self.time_limit: int = 60
        self.time_remaining: int = 60
        self.move_limit: int = 0
        self.target_score: int = 0
        self.target_tile: int = 0
        self.is_ad_reward_used: bool = False
        # 兼容旧字段保留；新规则无限撤销/提示/复活，UI 不再读取次数
        self.undo_count: int = UNDO_LIMIT_DEFAULT
        self.clean_count: int = CLEAN_LIMIT_DEFAULT
        self.prev_board_state = None
        self.prev_score: int = 0
        self.prev_move_count: Optional[int] = None
        self.history: List[Dict[str, Any]] = []
        self.ended_at: Optional[float] = None

    def start_game(self, mode: str = "classic", config: Optional[Dict[str, Any]] = None) -> GameBoard:
        """开始新游戏：合并 MODE_CONFIG 默认配置并叠加显式 config 覆盖项 / Start a new game"""
        from src.config import MODE_CONFIG

        merged: Dict[str, Any] = dict(MODE_CONFIG.get(mode, {}))
        if config:
            merged.update(config)

        self.state = self.STATE_PLAYING
        self.mode = mode
        self.board = GameBoard()
        self.board.reset()
        self.start_time = time.time()
        self.pause_time = 0
        self.total_pause_duration = 0
        self.ended_at = None
        self.is_ad_reward_used = False
        self.undo_count = UNDO_LIMIT_DEFAULT
        self.clean_count = CLEAN_LIMIT_DEFAULT
        self.history = []
        self.prev_board_state = None
        self.prev_score = 0
        self.prev_move_count = None

        self.time_limit = merged.get("time_limit", 60)
        self.target_score = merged.get("target_score", 500)
        self.time_remaining = max(0, int(math.ceil(self.time_limit)))
        if mode == "challenge":
            self.move_limit = merged.get("move_limit", 100)
            self.target_tile = merged.get("target_tile", 128)
        else:
            self.move_limit = merged.get("move_limit", 0)
            self.target_tile = merged.get("target_tile", 0)

        return self.board

    def pause(self) -> None:
        """暂停游戏 / Pause the game"""
        if self.state == self.STATE_PLAYING:
            self.state = self.STATE_PAUSED
            self.pause_time = time.time()

    def resume(self) -> None:
        """恢复游戏 / Resume the game"""
        if self.state == self.STATE_PAUSED:
            self.state = self.STATE_PLAYING
            self.total_pause_duration += time.time() - self.pause_time
            self.pause_time = 0

    def update(self, dt: float = 0.0) -> None:
        """每帧更新胜负与计时判定（仅 PLAYING 状态生效）/ Update timers and win/loss state"""
        if self.state != self.STATE_PLAYING or not self.board:
            return

        if self.mode == "timed":
            rem = self.time_limit - self.get_elapsed_time()
            self.time_remaining = max(0, int(math.ceil(rem)))
            if rem <= 0 or self.board.is_game_over:
                won = self.board.score >= self.target_score
                self.state = self.STATE_WIN if won else self.STATE_GAME_OVER
                self.board.is_won = won
                self.ended_at = time.time()
                if rem <= 0:
                    self.time_remaining = 0
                return

        elif self.mode == "challenge":
            # 先判目标达成，再判步数耗尽：第 100 步恰好合成目标判胜
            if self.target_tile and self.board.max_tile >= self.target_tile \
                    and not self.board.keep_playing:
                self.state = self.STATE_WIN
                self.board.is_won = True
                self.ended_at = time.time()
                return
            if self.move_limit > 0 and self.board.move_count >= self.move_limit:
                self.state = self.STATE_GAME_OVER
                self.ended_at = time.time()
                return

        # 经典模式 2048 胜利（继续游戏后不重复触发）
        if self.mode not in ("timed", "challenge") and self.board.is_won \
                and not self.board.keep_playing:
            self.state = self.STATE_WIN
            self.ended_at = time.time()
            return

        if self.board.is_game_over:
            self.state = self.STATE_GAME_OVER
            self.ended_at = time.time()

    def get_elapsed_time(self) -> float:
        """获取已用游戏时间（扣除暂停与结束后的停留时间）/ Elapsed active game time"""
        if self.state == self.STATE_PAUSED:
            return max(0.0, self.pause_time - self.start_time - self.total_pause_duration)
        end = self.ended_at if self.ended_at is not None else time.time()
        return max(0.0, end - self.start_time - self.total_pause_duration)

    def save_for_undo(self) -> None:
        """压入完整快照用于无限多步撤销 / Push a full snapshot for unlimited undo"""
        if not self.board:
            return
        snapshot = {
            "grid": self.board._clone_grid(),
            "score": self.board.score,
            "max_tile": self.board.max_tile,
            "move_count": self.board.move_count,
            "is_won": self.board.is_won,
            "keep_playing": self.board.keep_playing,
        }
        self.history.append(snapshot)
        self.prev_board_state = copy.deepcopy(snapshot["grid"])
        self.prev_score = snapshot["score"]
        self.prev_move_count = snapshot["move_count"]

    def _sync_prev_from_history(self) -> None:
        """把兼容旧字段同步到剩余栈顶 / Sync legacy prev_* fields to stack top"""
        if self.history:
            top = self.history[-1]
            self.prev_board_state = copy.deepcopy(top["grid"])
            self.prev_score = top["score"]
            self.prev_move_count = top.get("move_count", self.prev_move_count)
        else:
            self.prev_board_state = None
            self.prev_score = 0
            self.prev_move_count = None

    def discard_last_undo(self) -> None:
        """丢弃刚压入的快照（移动未生效时调用）/ Discard snapshot pushed for a no-op move"""
        if not self.history:
            return
        self.history.pop()
        self._sync_prev_from_history()

    def undo(self) -> bool:
        """无限撤销上一步：仅 PLAYING 状态可撤，返还分数、步数与胜负标记 / Unlimited undo"""
        if not self.board or self.state != self.STATE_PLAYING:
            return False

        if self.history:
            snapshot = self.history.pop()
        elif self.prev_board_state is not None:
            legacy_grid = copy.deepcopy(self.prev_board_state)
            legacy_max = 0
            for row in legacy_grid:
                for cell in row:
                    val = cell.value if isinstance(cell, Tile) else cell
                    if val and val > legacy_max:
                        legacy_max = val
            prev_move_count = getattr(self, "prev_move_count", None)
            if prev_move_count is None:
                prev_move_count = max(0, self.board.move_count - 1)
            snapshot = {
                "grid": legacy_grid,
                "score": self.prev_score,
                "max_tile": legacy_max,
                "move_count": prev_move_count,
                "is_won": self.board.is_won,
                "keep_playing": self.board.keep_playing,
            }
        else:
            return False

        size = self.board.size
        new_grid: List[List[Optional[Tile]]] = [
            [None for _ in range(size)] for _ in range(size)
        ]
        raw_grid = snapshot["grid"]
        for r in range(min(size, len(raw_grid))):
            for c in range(min(size, len(raw_grid[r]))):
                cell = raw_grid[r][c]
                tile = copy.deepcopy(cell) if isinstance(cell, Tile) else (
                    Tile(value=cell, row=r, col=c) if cell else None
                )
                if tile is not None:
                    tile.row, tile.col = r, c
                    tile.reset_animation()
                new_grid[r][c] = tile

        self.board.grid = new_grid
        self.board.score = snapshot["score"]
        self.board.max_tile = snapshot["max_tile"]
        self.board.move_count = snapshot["move_count"]
        self.board.is_won = snapshot["is_won"]
        self.board.keep_playing = snapshot["keep_playing"]
        self.board.is_game_over = False
        self.board.last_move_score = 0
        self.board.merged_positions = []
        self.board.moved_tiles = []

        # is_game_over 已在上方重置为 False，此处按恢复后的网格重新收敛死局标记
        self.board._check_game_state()
        self.state = self.STATE_PLAYING
        self.ended_at = None
        self._sync_prev_from_history()
        if self.mode == "timed":
            rem = self.time_limit - self.get_elapsed_time()
            self.time_remaining = max(0, int(math.ceil(rem)))
        return True

    def use_clean(self) -> bool:
        """模型层兼容保留：清理一个最小方块 / Legacy clean powerup"""
        if not self.board:
            return False
        if self.clean_count <= 0:
            return False
        pos = self.board.clean_min_tile()
        if pos:
            self.clean_count -= 1
            return True
        return False

    def revive(self) -> bool:
        """失败复活清两最小块（稀疏盘兜底补砖）；仅经典可动胜利开放「继续游戏」且不删块"""
        if not self.board or self.state not in (self.STATE_GAME_OVER, self.STATE_WIN):
            return False

        was_win = self.state == self.STATE_WIN
        if was_win and (self.mode != "classic" or not self.board.can_move()):
            return False

        elapsed_frozen = self.get_elapsed_time()
        now = time.time()

        if was_win:
            self.board.continue_after_win()
            self.board.is_game_over = False
            if self.ended_at is not None:
                self.total_pause_duration += max(0.0, now - self.ended_at)
        else:
            self.board.clean_min_tile()
            self.board.clean_min_tile()
            if not self.board.get_all_tiles():
                # 稀疏盘（如仅两块 512）被两次清理删空时兜底补两块，保证复活后可动
                self.board._spawn_tile()
                self.board._spawn_tile()
            self.board.max_tile = self.board.current_max()
            self.board.is_game_over = False
            if self.mode == "timed":
                if self.time_remaining <= 0 or self.time_limit - elapsed_frozen <= 0:
                    target_elapsed = max(0.0, self.time_limit - 10.0)
                else:
                    target_elapsed = elapsed_frozen
                # 以当前真实时钟反推累计免计时长：结算页停留时长被完全扣除，
                # 超时复活后精确剩余 10 秒，提前死局复活保留原剩余时间。
                self.total_pause_duration = max(
                    0.0, now - self.start_time - target_elapsed
                )
            else:
                if self.mode == "challenge":
                    self.board.move_count = min(
                        self.board.move_count, max(0, self.move_limit - 10)
                    )
                if self.ended_at is not None:
                    self.total_pause_duration += max(0.0, now - self.ended_at)

        self.history = []
        self.prev_board_state = None
        self.prev_score = 0
        self.prev_move_count = None
        self.ended_at = None
        self.pause_time = 0
        self.state = self.STATE_PLAYING
        self.board.is_won = False
        self.is_ad_reward_used = True

        rem = self.time_limit - self.get_elapsed_time()
        self.time_remaining = max(0, int(math.ceil(rem)))
        return True

    def add_undo_count(self, count: int = 1) -> None:
        """增加撤销次数（兼容旧接口，新规则不消耗）/ Legacy counter compatibility"""
        self.undo_count += count

    def add_clean_count(self, count: int = 1) -> None:
        """增加清理次数（兼容旧接口）/ Legacy counter compatibility"""
        self.clean_count += count

    def get_result(self) -> Dict[str, Any]:
        """获取游戏结果 / Get game result"""
        if not self.board:
            return {}
        return {
            "mode": self.mode,
            "score": self.board.score,
            "max_tile": self.board.max_tile,
            "move_count": self.board.move_count,
            "elapsed_time": self.get_elapsed_time(),
            "is_win": self.state == self.STATE_WIN,
            "is_game_over": self.state == self.STATE_GAME_OVER,
            "can_continue": bool(self.mode == "classic" and self.board.can_move()),
        }

    def _get_mode_config(self) -> Dict[str, Any]:
        """获取当前模式配置 / Get current mode configuration"""
        from src.config import MODE_CONFIG
        return MODE_CONFIG.get(self.mode, {})
