# -*- coding: utf-8 -*-
# @Function: 完整用户流程验证脚本（独立运行：python tests/test_full_flow.py）

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

# 必须在导入任何 src 页面与 DataManager 之前隔离存档目录
from src.data_paths import redirect_data_dir
redirect_data_dir(tempfile.mkdtemp(prefix="2048_fullflow_"))

import pygame
pygame.init()
screen = pygame.display.set_mode((1, 1))

from src.views.pages.base_page import Page, PageManager
from src.views.pages import (
    MenuPage, GamePage, ResultPage, SettingsPage,
    AchievementsPage, PausePage, LoginPage,
)
from src.models.game_state import GameState
from src.models.board import GameBoard, best_hint_direction
from src.models.tile import Tile
from src.models.data_manager import DataManager
from src.config import BOARD_SIZE, UNDO_LIMIT_DEFAULT
from src.views.sound_manager import SoundManager
from src.i18n import t, set_language, get_language

passed = 0
failed = 0


def check(name, condition):
    global passed, failed
    if condition:
        passed += 1
        print(f"  [PASS] {name}")
    else:
        failed += 1
        print(f"  [FAIL] {name}")


def fill_board(board, pattern):
    board.grid = [[None] * board.size for _ in range(board.size)]
    for r in range(board.size):
        for c in range(board.size):
            v = pattern[r][c] if r < len(pattern) and c < len(pattern[r]) else 0
            if v:
                board.set_tile(r, c, Tile(v, r, c))


def deadlock_pattern(n):
    return [[2 if (r + c) % 2 == 0 else 4 for c in range(n)] for r in range(n)]


print("=" * 60)
print("  2048 Game - User Flow Validation (6x6)")
print("=" * 60)

print("\n[1] App Startup")
PageManager._instance = None
pm = PageManager()
pm.register_page(MenuPage())
pm.register_page(GamePage())
pm.register_page(ResultPage())
pm.register_page(SettingsPage())
pm.register_page(AchievementsPage())
pm.register_page(PausePage())
pm.register_page(LoginPage())
check("Pages registered (7)", len(pm._pages) == 7)
pm.switch_to("menu")
check("Starts on menu", pm.current_page.name == "menu")

print("\n[2] Page Navigation")
pm.switch_to("game")
check("Navigate to game", pm.current_page.name == "game")
pm.switch_to("settings")
check("Navigate to settings", pm.current_page.name == "settings")
pm.switch_to("achievements")
check("Navigate to achievements", pm.current_page.name == "achievements")
pm.switch_to("menu")
check("Navigate back to menu", pm.current_page.name == "menu")

print("\n[3] Start Classic Game")
gs = GameState()
gs.start_game("classic")
check("State is PLAYING", gs.state == GameState.STATE_PLAYING)
check("Mode is classic", gs.mode == "classic")
check("Board is 6x6", gs.board is not None and gs.board.size == BOARD_SIZE == 6)
check("Initial tiles == 2", len(gs.board.get_all_tiles()) == 2)
check("Legacy undo field initialized", gs.undo_count == UNDO_LIMIT_DEFAULT)
check("Score is 0", gs.board.score == 0)

print("\n[4] Gameplay - Move Left")
fill_board(gs.board, [[2, 2, 4, 4]])
gs.board.score = 0
gs.save_for_undo()
moved = gs.board.move("left")
check("Move succeeded", moved)
check("2+2=4 at [0,0]", gs.board.grid[0][0].value == 4)
check("4+4=8 at [0,1]", gs.board.grid[0][1].value == 8)
check("Score is 12", gs.board.score == 12)

print("\n[5] Undo (unlimited)")
result = gs.undo()
check("Undo succeeded", result)
check("Score restored to 0", gs.board.score == 0)
check("Undo count not consumed", gs.undo_count == UNDO_LIMIT_DEFAULT)

print("\n[6] Move Right")
fill_board(gs.board, [[2, 2]])
gs.board.score = 0
moved = gs.board.move("right")
check("Move right succeeded", moved)
check("Merged at rightmost col", gs.board.grid[0][gs.board.size - 1].value == 4)

print("\n[7] Move Up")
fill_board(gs.board, [[2], [2]])
moved = gs.board.move("up")
check("Move up succeeded", moved)
check("Merged at [0,0]", gs.board.grid[0][0].value == 4)

print("\n[8] Move Down")
fill_board(gs.board, [
    [0], [0], [2], [2],
])
moved = gs.board.move("down")
check("Move down succeeded", moved)
check("Merged at bottom row", gs.board.grid[gs.board.size - 1][0].value == 4)

print("\n[9] No Move Possible")
fill_board(gs.board, deadlock_pattern(gs.board.size))
moved = gs.board.move("left")
check("No move on full alternating pattern", not moved)
check("Game over flagged after blocked move", gs.board.is_game_over)

print("\n[10] Win Detection")
gs2 = GameState()
gs2.start_game("classic")
fill_board(gs2.board, [[1024, 1024]])
gs2.board.move("left")
check("Win detected after 1024+1024", gs2.board.is_won)
check("Value is 2048", gs2.board.grid[0][0].value == 2048)

print("\n[11] Continue After Win")
gs2.board.continue_after_win()
check("is_won reset", not gs2.board.is_won)
check("keep_playing set", gs2.board.keep_playing)

print("\n[12] Game over detection & revive")
gs3 = GameState()
gs3.start_game("classic")
fill_board(gs3.board, deadlock_pattern(gs3.board.size))
gs3.board._check_game_state()
check("Game over detected", gs3.board.is_game_over)
gs3.update()
check("GameState enters GAME_OVER", gs3.state == GameState.STATE_GAME_OVER)
check("Model revive succeeds", gs3.revive())
check("Revive restores PLAYING", gs3.state == GameState.STATE_PLAYING)
check("Revive clears two min tiles (34 left)", len(gs3.board.get_all_tiles()) == 34)

print("\n[13] Legacy Clean Power-up (model compatibility)")
gs4 = GameState()
gs4.start_game("classic")
gs4.clean_count = 1
fill_board(gs4.board, [
    [2, 0, 0, 0],
    [0, 4, 0, 0],
    [0, 0, 8, 0],
])
result = gs4.use_clean()
check("Clean succeeded", result)
check("Tile 2 removed", gs4.board.get_tile(0, 0) is None)
check("Tile 4 still there", gs4.board.get_tile(1, 1) is not None)
check("Tile 8 still there", gs4.board.get_tile(2, 2) is not None)

print("\n[14] Timed Mode")
gs5 = GameState()
gs5.start_game("timed")
check("Mode is timed", gs5.mode == "timed")
check("Time remaining 60", gs5.time_remaining == 60)
gs5.board.score = 500
gs5.start_time -= 61
gs5.update(0.016)
check("Timed 500 points at timeout wins", gs5.state == GameState.STATE_WIN)
check("Result is_win True / is_game_over False",
      gs5.get_result()["is_win"] is True and gs5.get_result()["is_game_over"] is False)

print("\n[15] Challenge Mode")
gs6 = GameState()
gs6.start_game("challenge")
check("Default move limit 100", gs6.move_limit == 100)
check("Default target tile 128", gs6.target_tile == 128)
gs6b = GameState()
gs6b.start_game("challenge", {"move_limit": 50, "target_tile": 128})
check("Explicit move_limit=50 override respected", gs6b.move_limit == 50)
check("Target tile 128", gs6b.target_tile == 128)

print("\n[16] Pause / Resume")
gs7 = GameState()
gs7.start_game("classic")
gs7.pause()
check("State is PAUSED", gs7.state == GameState.STATE_PAUSED)
gs7.resume()
check("State is PLAYING again", gs7.state == GameState.STATE_PLAYING)

print("\n[17] Data persistence")
DataManager._instance = None
dm = DataManager()
dm.reset_data()
dm.update_high_score(9999)
check("High score saved", dm.get("high_score") == 9999)
dm.update_high_score(1000)
check("Lower score not saved", dm.get("high_score") == 9999)
initial_games = dm.get("total_games")
dm.increment_games()
check("Total games incremented", dm.get("total_games") == initial_games + 1)
dm.add_achievement("first_128")
check("Achievement unlocked", dm.has_achievement("first_128"))
dm.add_achievement("first_128")
check("Achievement not duplicated", dm.get("achievements").count("first_128") == 1)

print("\n[18] Internationalization")
check("Default lang is zh", get_language() == "zh")
check("Chinese mode_classic", t("mode_classic") == "经典模式")
set_language("en")
check("English mode_classic", t("mode_classic") == "Classic")
set_language("zh")
check("Language restored to zh", get_language() == "zh")

print("\n[19] Serialization with bounds guard")
board_a = GameBoard()
fill_board(board_a, [[2], [0, 128]])
board_a.score = 500
data = board_a.to_dict()
data["tiles"].append({"value": 64, "row": 99, "col": -1})
board_b = GameBoard.from_dict(data)
check("Serialized score", board_b.score == 500)
check("Tile [0,0] = 2", board_b.grid[0][0].value == 2)
check("Tile [1,1] = 128", board_b.grid[1][1].value == 128)

print("\n[20] Chain Merge & pure hint")
board_c = GameBoard()
fill_board(board_c, [[2, 2, 2, 2]])
board_c.move("left")
check("Chain: [0,0]=4", board_c.grid[0][0].value == 4)
check("Chain: [0,1]=4", board_c.grid[0][1].value == 4)
check("Chain score=8", board_c.score == 8)
check("Hint returns a valid direction",
      best_hint_direction([[2, 2], [0, 0]]) in ("left", "right", "up", "down"))

print("\n" + "=" * 60)
total = passed + failed
print(f"  Results: {passed}/{total} passed, {failed} failed")
print("=" * 60)

pygame.quit()
sys.exit(0 if failed == 0 else 1)
