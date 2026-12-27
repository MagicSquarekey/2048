# -*- coding: utf-8 -*-
# @Function: 游戏页面 - 计分、6x6棋盘、撤销/提示/复活、动效与音效 / 6x6 game page

import math
import pygame
from typing import Optional, Any, Tuple, Dict, List

from src.views.pages.base_page import Page
from src.views.ui_components import Button, ScoreBox
from src.views.board_view import BoardView, TileRenderer
from src.views.effects import ParticleSystem
from src.models.game_state import GameState
from src.models.board import best_hint_direction
from src.models.data_manager import DataManager
from src.models.achievements import check_achievements, ACHIEVEMENTS
from src.config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, COLOR_TEXT, COLOR_TEXT_SECONDARY,
    COLOR_TEXT_TERTIARY, ACCENT_BLUE, ACCENT_ORANGE, ACCENT_GREEN, ACCENT_GOLD,
    ACCENT_PINK, CARD_BG, SWIPE_THRESHOLD, UI_SUPERSAMPLE,
    INPUT_QUEUE_MAX, INPUT_APPLY_PROGRESS,
    PARTICLE_MERGE_COUNT, SHAKE_MIN_TILE, SHAKE_DURATION, SHAKE_AMPLITUDE,
    GAME_OVER_PAUSE,
    FONT_SIZE_SUBHEAD, FONT_SIZE_BODY, FONT_SIZE_FOOTNOTE, FONT_SIZE_LARGE_TITLE,
)
from src.utils import (
    blit_background, blit_overlay, draw_card, draw_glow, draw_text_centered,
    get_font_manager, format_time, ease_out_back, get_tile_color,
)
from src.i18n import t
from src.views.sound_manager import get_sound_manager

_FLOAT_LIFE = 0.8
_float_text_cache: dict = {}
_HINT_BASE_SIZE = 108
_HINT_BADGES: Dict[str, pygame.Surface] = {}
_HINT_SCALED: Dict[Tuple[str, int], pygame.Surface] = {}
_SS = max(1, int(UI_SUPERSAMPLE))


def _get_hint_badge(direction: str) -> pygame.Surface:
    """预渲染带柔光与多边形箭头的方向徽章（缓存复用）/ Cached supersampled arrow badge"""
    if not _HINT_BADGES:
        ss = _SS
        size = _HINT_BASE_SIZE * ss
        c = size // 2
        radius = 34 * ss
        hi = pygame.Surface((size, size), pygame.SRCALPHA)
        hi.fill((*ACCENT_GOLD, 0))

        glow_steps = 13 * ss
        for i in range(glow_steps, 0, -1):
            alpha = int(38 * (1 - i / (glow_steps + 1)) ** 1.5)
            pygame.draw.circle(hi, (*ACCENT_GOLD, alpha), (c, c), radius + i)

        pygame.draw.circle(hi, (18, 20, 44, 232), (c, c), radius)
        pygame.draw.circle(hi, (84, 108, 184, 110), (c, c), int(radius * 0.86), width=max(1, ss))
        pygame.draw.circle(hi, (*ACCENT_GOLD, 255), (c, c), radius, width=2 * ss)

        arrow_pts = [(-15, -5), (4, -5), (4, -13), (20, 0), (4, 13), (4, 5), (-15, 5)]
        layer = pygame.Surface((size, size), pygame.SRCALPHA)
        shadow = [(int(c + dx * ss), int(c + (dy + 2) * ss)) for dx, dy in arrow_pts]
        pygame.draw.polygon(layer, (0, 0, 0, 110), shadow)
        poly = [(int(c + dx * ss), int(c + dy * ss)) for dx, dy in arrow_pts]
        pygame.draw.polygon(layer, (*ACCENT_GOLD, 255), poly)
        hi.blit(layer, (0, 0))

        base = pygame.transform.smoothscale(hi, (_HINT_BASE_SIZE, _HINT_BASE_SIZE))
        _HINT_BADGES["right"] = base
        _HINT_BADGES["up"] = pygame.transform.rotate(base, 90)
        _HINT_BADGES["left"] = pygame.transform.rotate(base, 180)
        _HINT_BADGES["down"] = pygame.transform.rotate(base, -90)
    return _HINT_BADGES[direction]


class _ScoreFloater:
    """合并得分漂浮文字（先弹出后上浮淡出）/ Floating '+N' score text"""

    def __init__(self, text: str, center: Tuple[int, int]) -> None:
        self.text = text
        self.x, self.y = center
        self.age = 0.0
        self.life = _FLOAT_LIFE

    @property
    def dead(self) -> bool:
        return self.life <= 0

    def update(self, dt: float) -> None:
        self.age += dt
        self.life -= dt
        self.y -= 38 * dt

    def draw(self, surface: pygame.Surface) -> None:
        # 前段满亮弹出，剩余 0.42s 平滑淡出，避免刚出生就半透明发暗
        alpha = max(0, min(255, int(255 * min(1.0, self.life / 0.42))))
        pop = max(0.0, 1.0 - self.age / 0.16)
        size = 19 + int(5 * pop)
        key = (self.text, size)
        entry = _float_text_cache.get(key)
        if entry is None:
            font = get_font_manager().get_font(size, bold=True)
            gold = font.render(self.text, True, (255, 244, 196))
            w, h = gold.get_size()
            composed = pygame.Surface((w + 8, h + 10), pygame.SRCALPHA)
            # 柔和下投影衬托高亮暖白数字，不包裹笔画以免细字显脏
            shadow = font.render(self.text, True, (10, 12, 28))
            shadow.set_alpha(200)
            composed.blit(shadow, (4, 6))
            composed.blit(shadow, (4, 5))
            composed.blit(gold, (4, 4))
            entry = composed
            if len(_float_text_cache) > 256:
                _float_text_cache.clear()
            _float_text_cache[key] = entry
        text = entry.copy()
        text.set_alpha(alpha)
        surface.blit(text, text.get_rect(center=(int(self.x), int(self.y))))


class GamePage(Page):
    """游戏页面（6×6 爽快版：无限撤销、智能提示、免广告复活）/ Game page"""

    def __init__(self) -> None:
        super().__init__("game")
        self._init_ui()

    def _init_ui(self) -> None:
        """初始化 UI / Initialize UI"""
        cx = WINDOW_WIDTH // 2

        self.btn_back = Button(
            20, 20, 88, 40, t("back"), font_size=15,
            color=CARD_BG, hover_color=(66, 70, 116),
            text_color=COLOR_TEXT_SECONDARY, style="ghost", shadow=False,
            callback=self._on_back,
        )

        box_w, box_h = 132, 60
        gap = 16
        total_w = box_w * 2 + gap
        start_x = cx - total_w // 2

        self.score_box = ScoreBox(start_x, 14, box_w, box_h, t("current_score"), 0,
                                  title_color=COLOR_TEXT_TERTIARY, value_color=ACCENT_BLUE)
        self.best_box = ScoreBox(start_x + box_w + gap, 14, box_w, box_h, t("best_score"), 0,
                                 title_color=COLOR_TEXT_TERTIARY, value_color=ACCENT_ORANGE)

        self._chip_rect = pygame.Rect(0, 82, 240, 26)
        self._chip_rect.centerx = cx
        self._chip_text = ""

        self.board_view = BoardView()
        self.particles = ParticleSystem()

        # 道具栏：撤销 / 提示 / 复活，全部无限次
        props_y = 552
        btn_w, btn_h = 124, 40
        btn_gap = 14
        props_start_x = cx - (btn_w * 3 + btn_gap * 2) // 2

        self.btn_undo = Button(
            props_start_x, props_y, btn_w, btn_h,
            f"{t('undo')} ×∞", font_size=16,
            color=CARD_BG, hover_color=(62, 68, 112),
            text_color=COLOR_TEXT, style="ghost", shadow=False,
            callback=self._on_undo,
        )
        self.btn_hint = Button(
            props_start_x + btn_w + btn_gap, props_y, btn_w, btn_h,
            f"{t('hint')} ×∞", font_size=16,
            color=CARD_BG, hover_color=(48, 76, 132),
            text_color=COLOR_TEXT, style="ghost", shadow=False,
            callback=self._on_hint,
        )
        self.btn_revive = Button(
            props_start_x + (btn_w + btn_gap) * 2, props_y, btn_w, btn_h,
            f"{t('revive')} ×∞", font_size=16,
            color=ACCENT_GREEN, hover_color=(96, 236, 190),
            text_color=(14, 44, 34),
            style="primary", shadow=True,
            callback=self._on_revive,
        )
        # 兼容外部对旧属性的只读引用；行为与文本完全指向提示
        self.btn_clean = self.btn_hint

        self.buttons = [self.btn_back, self.btn_undo, self.btn_hint, self.btn_revive]

        self._swipe_start: Optional[Tuple[int, int]] = None
        self._game_state: Optional[GameState] = None
        self._target_page: Optional[str] = None
        self._game_result: Optional[dict] = None

        self._input_queue: List[str] = []
        self._floaters: List[_ScoreFloater] = []
        self._toasts: List[dict] = []
        self._ending = False
        self._end_timer = 0.0
        self._ending_is_win = False
        self._stats_recorded = False

        self._hint_dir: Optional[str] = None
        self._hint_elapsed = 0.0
        self._hint_life = 2.2
        self._update_props_ui()

    # ---------- 回调与道具动作 ----------

    def _on_back(self) -> None:
        """返回菜单按钮 / Back button"""
        if self._game_state and self._game_state.state == GameState.STATE_PLAYING:
            self._game_state.pause()
        self._target_page = "menu"

    def _on_undo(self) -> bool:
        """无限多步撤销 / Unlimited undo"""
        gs = self._game_state
        if self._ending or not gs or gs.state != GameState.STATE_PLAYING:
            return False
        if not gs.undo():
            return False

        self.board_view.finish()
        self.board_view.clear()
        for tile in gs.board.get_all_tiles():
            tile.reset_animation()
        self._input_queue.clear()
        self._floaters.clear()
        self._swipe_start = None
        self._clear_hint(clear_toast=True)
        self.score_box.value = gs.board.score
        self.score_box.set_value(gs.board.score)
        dm = DataManager()
        self.best_box.set_value(max(dm.get("high_score", 0), gs.board.score))
        self._update_props_ui()
        self._update_mode_chip()
        get_sound_manager().play_sfx("prop")
        return True

    def _on_hint(self) -> bool:
        """计算最佳方向并显示徽章与 Toast / Smart hint"""
        gs = self._game_state
        if self._ending or not gs or not gs.board \
                or gs.state != GameState.STATE_PLAYING:
            return False

        direction = best_hint_direction(gs.board.values_grid())
        if direction is None:
            self._clear_hint(clear_toast=True)
            self._push_toast(t("toast_no_hint"), color=ACCENT_ORANGE,
                             life=1.8, kind="hint", replace_kind="hint")
            get_sound_manager().play_sfx("click")
            return False

        self._hint_dir = direction
        self._hint_elapsed = 0.0
        self._hint_life = 2.2
        self._push_toast(
            t("hint_move", dir=t("dir_" + direction)),
            color=ACCENT_GOLD, life=2.2, kind="hint", replace_kind="hint",
        )
        get_sound_manager().play_sfx("prop")
        return True

    def _on_clean(self) -> bool:
        """旧方法名兼容包装：现在执行提示，绝不清理方块 / Legacy alias -> hint"""
        return self._on_hint()

    def _on_revive(self) -> bool:
        """复活入口（非结束态给出友好提示）/ Revive callback"""
        gs = self._game_state
        if gs and gs.state == GameState.STATE_PLAYING and not self._ending:
            self._push_toast(t("toast_revive_only_end"), color=ACCENT_BLUE,
                             life=2.0, kind="info")
            return False
        return self.perform_revive()

    def perform_revive(self) -> bool:
        """执行模型复活并恢复本页对局 UI（游戏页/过渡/结算页共用）/ Perform revive"""
        gs = self._game_state
        if not gs or not gs.board:
            return False
        if not gs.revive():
            return False

        self._ending = False
        self._end_timer = 0.0
        self._ending_is_win = False
        self._game_result = None
        self._target_page = None
        self._input_queue.clear()
        self._floaters.clear()
        self._swipe_start = None
        self._toasts.clear()
        self._clear_hint(clear_toast=False)

        self.board_view.finish()
        self.board_view.clear()
        self.board_view.shake._elapsed = self.board_view.shake._duration = 0.0
        for tile in gs.board.get_all_tiles():
            tile.reset_animation()

        dm = DataManager()
        self.score_box.value = gs.board.score
        self.score_box.set_value(gs.board.score)
        self.best_box.set_value(max(dm.get("high_score", 0), gs.board.score))
        self._update_mode_chip()
        self._update_props_ui()

        # 复活庆祝粒子（薄荷绿 + 霓虹蓝）
        board_rect = self.board_view.board_rect
        center = (board_rect.centerx, board_rect.centery)
        self.particles.clear()
        self.particles.burst(center, ACCENT_GREEN, count=30,
                             speed_range=(70, 230), size_range=(4, 8),
                             life_range=(0.45, 0.85), gravity=220)
        self.particles.burst(center, ACCENT_BLUE, count=24,
                             speed_range=(50, 190), size_range=(3, 7),
                             life_range=(0.4, 0.8), gravity=180)
        self._push_toast(t("toast_revived"), color=ACCENT_GREEN,
                         life=2.4, kind="revive")
        get_sound_manager().play_sfx("prop")
        return True

    def _update_props_ui(self) -> None:
        """刷新无限道具文字与可用状态 / Refresh unlimited prop labels & enabled flags"""
        self.btn_undo.text = f"{t('undo')} ×∞"
        self.btn_hint.text = f"{t('hint')} ×∞"
        self.btn_revive.text = f"{t('revive')} ×∞"

        gs = self._game_state
        playing = bool(gs and gs.state == GameState.STATE_PLAYING)
        has_history = bool(gs and (gs.history or gs.prev_board_state is not None))
        self.btn_undo.enabled = bool(playing and not self._ending and has_history)
        self.btn_hint.enabled = bool(playing and not self._ending)
        if gs is None or gs.board is None:
            self.btn_revive.enabled = False
        elif gs.state == GameState.STATE_WIN:
            self.btn_revive.enabled = bool(
                gs.mode == "classic" and gs.board.can_move()
            )
        else:
            self.btn_revive.enabled = bool(
                self._ending or gs.state == GameState.STATE_GAME_OVER
            )

    # ---------- 页面生命周期 ----------

    def _reset_transient_ui(self, clear_stats_flag: bool = False,
                            preserve_feedback: bool = False) -> None:
        self._target_page = None
        self._game_result = None
        self._input_queue.clear()
        self._floaters = []
        if not preserve_feedback:
            self._toasts = []
        self._ending = False
        self._end_timer = 0.0
        self._ending_is_win = False
        self._swipe_start = None
        self._clear_hint(clear_toast=False)
        if not preserve_feedback:
            self.particles.clear()
        self.board_view.finish()
        self.board_view.clear()
        if clear_stats_flag:
            self._stats_recorded = False

    def on_enter(self, **kwargs: Any) -> None:
        """进入游戏页面；resume_existing=True 时延续当前对局 / Enter or resume game"""
        super().on_enter(**kwargs)
        self.btn_back.text = t("back")
        self.score_box.title = t("current_score")
        self.best_box.title = t("best_score")

        gs = self._game_state
        if kwargs.get("resume_existing") and gs is not None \
                and gs.state == GameState.STATE_PLAYING:
            # 保留 perform_revive 刚生成的庆祝粒子与复活 Toast，不被切页重置清掉
            self._reset_transient_ui(clear_stats_flag=False, preserve_feedback=True)
            self.score_box.value = gs.board.score
            self.score_box.set_value(gs.board.score)
            dm = DataManager()
            self.best_box.value = max(dm.get("high_score", 0), gs.board.score)
            self.best_box.set_value(self.best_box.value)
            self._update_mode_chip()
            self._update_props_ui()
            return

        self._reset_transient_ui(clear_stats_flag=True)
        mode = kwargs.get("mode", "classic")
        self._game_state = GameState()
        self._game_state.start_game(mode=mode, config=kwargs.get("config"))

        dm = DataManager()
        self.best_box.set_value(dm.get("high_score", 0))
        self.best_box.value = dm.get("high_score", 0)
        self.score_box.value = 0
        self.score_box.set_value(0)
        self._update_mode_chip()
        self._update_props_ui()

    def on_leave(self) -> None:
        """离开页面时清理手势、输入队列与提示状态 / Cleanup transient input on leave"""
        self._swipe_start = None
        self._input_queue = []
        self._clear_hint(clear_toast=False)
        if self.board_view.is_animating:
            self.board_view.finish()
        self.board_view.clear()

    def on_exit(self) -> None:
        self.on_leave()
        super().on_exit()

    def _update_mode_chip(self) -> None:
        """更新模式信息胶囊文字 / Update mode chip text"""
        gs = self._game_state
        if not gs:
            self._chip_text = ""
            return
        if gs.mode == "timed":
            self._chip_text = t("mode_chip_timed", time=format_time(int(gs.time_remaining)))
        elif gs.mode == "challenge":
            remain = max(0, gs.move_limit - (gs.board.move_count if gs.board else 0))
            self._chip_text = t("mode_chip_challenge", moves=remain, target=gs.target_tile)
        else:
            self._chip_text = t("mode_chip_classic")

    # ---------- 事件与移动 ----------

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """处理事件（按钮防穿透 + 快捷键 + 滑动）/ Handle events"""
        handled = False
        for btn in self.buttons:
            if btn.handle_event(event):
                handled = True

        if event.type == pygame.KEYDOWN and self._game_state and self._game_state.board:
            gs = self._game_state
            if event.key == pygame.K_h:
                self._on_hint()
            elif event.key in (pygame.K_z, pygame.K_u):
                self._on_undo()
            elif event.key == pygame.K_r:
                self._on_revive()
            elif gs.state == GameState.STATE_PLAYING and not self._ending:
                direction_map = {
                    pygame.K_UP: "up", pygame.K_DOWN: "down",
                    pygame.K_LEFT: "left", pygame.K_RIGHT: "right",
                    pygame.K_w: "up", pygame.K_s: "down",
                    pygame.K_a: "left", pygame.K_d: "right",
                }
                if event.key in direction_map:
                    self._do_move(direction_map[event.key])
            return None

        if not self._game_state or not self._game_state.board:
            return None

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                on_button = any(
                    b.visible and b.rect.collidepoint(event.pos) for b in self.buttons
                )
                if not getattr(event, "outside_viewport", False) and not on_button and not handled:
                    self._swipe_start = event.pos
                else:
                    self._swipe_start = None
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                if getattr(event, "outside_viewport", False):
                    self._swipe_start = None
                else:
                    on_button = any(
                        b.visible and b.rect.collidepoint(event.pos) for b in self.buttons
                    )
                    if self._swipe_start and not on_button and not handled:
                        self._handle_swipe(event.pos)
                    self._swipe_start = None

        return None

    def _handle_swipe(self, end_pos: tuple) -> None:
        """处理滑动手势 / Handle swipe gesture"""
        if not self._swipe_start:
            return
        dx = end_pos[0] - self._swipe_start[0]
        dy = end_pos[1] - self._swipe_start[1]
        if abs(dx) < SWIPE_THRESHOLD and abs(dy) < SWIPE_THRESHOLD:
            return
        if abs(dx) > abs(dy):
            direction = "right" if dx > 0 else "left"
        else:
            direction = "down" if dy > 0 else "up"
        self._do_move(direction)

    def _do_move(self, direction: str) -> bool:
        """输入队列入口 / Request a move (with animation input queue)"""
        if not self._game_state or self._game_state.state != GameState.STATE_PLAYING:
            return False
        if self._ending:
            return False

        bv = self.board_view
        if bv.is_animating and bv.animation_progress() < INPUT_APPLY_PROGRESS:
            if len(self._input_queue) < INPUT_QUEUE_MAX and \
                    (not self._input_queue or self._input_queue[-1] != direction):
                self._input_queue.append(direction)
            return True

        return self._execute_move(direction)

    def _execute_move(self, direction: str) -> bool:
        """立即执行移动并处理动画、粒子、音效、成就与结束判定 / Execute move now"""
        gs = self._game_state
        if not gs or gs.state != GameState.STATE_PLAYING or self._ending:
            return False

        self.board_view.finish()
        gs.save_for_undo()
        moved = gs.board.move(direction)
        if not moved:
            gs.discard_last_undo()
            self._update_props_ui()
            return False

        # 仅在确认有效移动后清除提示箭头与提示 Toast（撞墙等无效移动保留提示）
        self._clear_hint(clear_toast=True)
        self.board_view.start_move_animation(gs.board)
        self.score_box.set_value(gs.board.score)
        dm = DataManager()
        self.best_box.set_value(max(dm.get("high_score", 0), gs.board.score))
        self._update_props_ui()

        merged_tiles = [tile for tile in gs.board.get_all_tiles() if tile.merged_from]
        get_sound_manager().play_sfx("merge" if merged_tiles else "move")

        for tile in merged_tiles:
            cell = TileRenderer.get_tile_rect(tile.row, tile.col)
            center = (cell.centerx, cell.centery)
            tile_color, _ = get_tile_color(tile.value)
            self.particles.burst(center, tile_color, count=PARTICLE_MERGE_COUNT,
                                 size_range=(3, 7), life_range=(0.32, 0.55))
            self._floaters.append(
                _ScoreFloater(f"+{tile.value}", (cell.centerx, cell.y - 2))
            )
            if tile.value >= 128:
                # 高档合并追加暖白与金色双层星光，在金色砖面上也清晰醒目
                self.particles.burst(
                    center, ACCENT_GOLD, count=12, speed_range=(120, 280),
                    size_range=(4, 7), life_range=(0.45, 0.75), gravity=230,
                )
                self.particles.burst(
                    center, (255, 248, 224), count=12, speed_range=(140, 310),
                    size_range=(3, 6), life_range=(0.4, 0.7), gravity=200,
                )
            if tile.value >= SHAKE_MIN_TILE:
                self.board_view.shake.kick(
                    SHAKE_AMPLITUDE + min(4, tile.value // 256), SHAKE_DURATION,
                )
        if len(self._floaters) > 24:
            self._floaters = self._floaters[-24:]

        # 第三参数为「单局得分」（score_10000 成就要求单局得分达标），不可传历史最高分
        new_ach = check_achievements(
            gs.board.max_tile,
            dm.get("total_games", 0),
            gs.board.score,
        )
        if new_ach:
            get_sound_manager().play_sfx("achievement")
            for ach_id in new_ach[:3]:
                info = ACHIEVEMENTS.get(ach_id, {})
                name = info.get("name", ach_id)
                self._push_toast(t("ach_unlocked", name=name), color=ACCENT_GOLD,
                                 life=2.8, kind="achievement")

        gs.update()
        if gs.state in (GameState.STATE_GAME_OVER, GameState.STATE_WIN):
            self._begin_ending(is_win=gs.state == GameState.STATE_WIN)
        return True

    def _begin_ending(self, is_win: bool) -> None:
        """进入结束过渡：停留展示盘面后再跳结算 / Begin game-over transition"""
        if self._ending:
            return
        get_sound_manager().play_sfx("win" if is_win else "game_over")
        self._ending = True
        self._ending_is_win = is_win
        self._end_timer = GAME_OVER_PAUSE
        self._input_queue = []
        self._swipe_start = None
        self._clear_hint(clear_toast=True)
        self._update_props_ui()
        if is_win:
            for color in (ACCENT_GOLD, ACCENT_BLUE, ACCENT_PINK, ACCENT_GREEN):
                self.particles.burst(
                    (WINDOW_WIDTH // 2, 120), color,
                    count=14, speed_range=(40, 160), life_range=(0.6, 1.1),
                    gravity=150,
                )

    def _save_game_result(self) -> None:
        """保存结算结果：复活后二次结束不重复累计总局数 / Save result without double-counting"""
        if not self._game_state:
            return
        result = self._game_state.get_result()
        result.setdefault(
            "can_continue",
            bool(self._game_state.mode == "classic" and self._game_state.board
                 and self._game_state.board.can_move()),
        )
        dm = DataManager()
        count_game = not self._stats_recorded
        result["is_new_record"] = dm.record_game_result(
            result["mode"], result["score"], count_game=count_game
        )
        dm.update_max_tile(result["max_tile"])
        self._stats_recorded = True
        self._game_result = result
        self._target_page = "result"

    # ---------- Toast 与提示绘制 ----------

    def _push_toast(
        self, text: str, color: Tuple[int, int, int] = ACCENT_BLUE,
        life: float = 2.0, kind: str = "info", replace_kind: Optional[str] = None,
    ) -> None:
        """创建预渲染胶囊 Toast（每帧只 blit，零字体渲染开销）/ Pre-rendered toast"""
        if replace_kind is not None:
            self._toasts = [item for item in self._toasts if item["kind"] != replace_kind]

        font_size = 14
        font = get_font_manager().get_font(font_size, bold=True)
        tw = font.size(text)[0]
        if tw + 50 > 396:
            font_size = 12
            font = get_font_manager().get_font(font_size, bold=True)
            tw = font.size(text)[0]
        pill_w = min(396, max(120, tw + 50))
        pill_h = 32

        ss = _SS
        hi = pygame.Surface((pill_w * ss, pill_h * ss), pygame.SRCALPHA)
        hi.fill((22, 24, 50, 0))
        pygame.draw.rect(hi, (22, 24, 50, 242), (0, 0, pill_w * ss, pill_h * ss),
                         border_radius=(pill_h // 2) * ss)
        pygame.draw.rect(hi, (*color, 220), (ss, ss, pill_w * ss - 2 * ss, pill_h * ss - 2 * ss),
                         width=max(1, ss), border_radius=(pill_h // 2 - 1) * ss)
        pygame.draw.circle(hi, (*color, 255), (15 * ss, (pill_h // 2) * ss), 4 * ss)
        pill = pygame.transform.smoothscale(hi, (pill_w, pill_h)) if ss > 1 else hi

        text_surf = font.render(text, True, (242, 244, 252))
        self._toasts.append({
            "text": text, "color": color, "age": 0.0, "life": life,
            "surface": text_surf, "pill": pill, "kind": kind,
            "w": pill_w, "h": pill_h,
        })
        if len(self._toasts) > 5:
            self._toasts = self._toasts[-5:]

    def _clear_hint(self, clear_toast: bool = False) -> None:
        self._hint_dir = None
        self._hint_elapsed = 0.0
        if clear_toast:
            self._toasts = [item for item in self._toasts if item["kind"] != "hint"]

    def _draw_hint_arrow(self, surface: pygame.Surface) -> None:
        if not self._hint_dir or self._hint_elapsed >= self._hint_life:
            return
        age = self._hint_elapsed
        life = self._hint_life

        if age < 0.16:
            scale = 0.4 + 0.6 * ease_out_back(age / 0.16)
        else:
            scale = 1.0 + 0.04 * math.sin((age - 0.16) * math.tau * 1.4)

        alpha = min(1.0, age / 0.08)
        remain = life - age
        if remain < 0.45:
            alpha = min(alpha, max(0.0, remain / 0.45))
        alpha_i = int(255 * max(0.0, min(1.0, alpha)))
        if alpha_i <= 0:
            return

        badge = _get_hint_badge(self._hint_dir)
        qscale = max(20, int(round(scale * 100)))
        key = (self._hint_dir, qscale)
        scaled = _HINT_SCALED.get(key)
        if scaled is None:
            side = max(1, int(round(_HINT_BASE_SIZE * qscale / 100)))
            scaled = pygame.transform.smoothscale(badge, (side, side))
            if len(_HINT_SCALED) > 160:
                _HINT_SCALED.clear()
            _HINT_SCALED[key] = scaled

        rect = self.board_view.board_rect
        center = (rect.centerx, rect.centery)
        if alpha_i >= 255:
            surface.blit(scaled, scaled.get_rect(center=center))
        else:
            tmp = scaled.copy()
            tmp.set_alpha(alpha_i)
            surface.blit(tmp, tmp.get_rect(center=center))

    def _draw_toasts(self, surface: pygame.Surface) -> None:
        if not self._toasts:
            return
        visible = self._toasts[-3:]
        rect = self.board_view.board_rect
        for stack_idx, item in enumerate(reversed(visible)):
            age, life = item["age"], item["life"]
            alpha = 1.0
            dy = 0.0
            if age < 0.15:
                p = max(0.0, age / 0.15)
                alpha = p
                dy = 8.0 * (1.0 - p)
            remain = life - age
            if remain < 0.35:
                a_out = max(0.0, remain / 0.35)
                alpha = min(alpha, a_out)
                dy = -6.0 * (1.0 - a_out)
            alpha_i = int(255 * max(0.0, min(1.0, alpha)))
            if alpha_i <= 0:
                continue

            item["pill"].set_alpha(alpha_i)
            item["surface"].set_alpha(alpha_i)
            cy = rect.bottom - 26 - stack_idx * 40 + int(round(dy))
            pill_pos = (rect.centerx - item["w"] // 2, int(cy - item["h"] // 2))
            surface.blit(item["pill"], pill_pos)
            text_rect = item["surface"].get_rect(
                center=(rect.centerx + 6, int(cy) - 1)
            )
            surface.blit(item["surface"], text_rect)

    # ---------- 帧更新与绘制 ----------

    def update(self, dt: float) -> Optional[str]:
        """更新 / Update"""
        if self._game_state:
            self._game_state.update(dt)
        self.board_view.update(dt)
        self.score_box.update(dt)
        self.best_box.update(dt)
        self.particles.update(dt)

        for btn in self.buttons:
            btn.update(dt)

        for f in self._floaters:
            f.update(dt)
        self._floaters = [f for f in self._floaters if not f.dead]

        for item in self._toasts:
            item["age"] += dt
        self._toasts = [item for item in self._toasts if item["age"] < item["life"]]

        if self._hint_dir:
            self._hint_elapsed += dt
            if self._hint_elapsed >= self._hint_life:
                self._hint_dir = None
                self._hint_elapsed = 0.0

        gs = self._game_state
        if gs and gs.state == GameState.STATE_PLAYING and not self._ending:
            bv = self.board_view
            if self._input_queue and (
                    not bv.is_animating or bv.animation_progress() >= INPUT_APPLY_PROGRESS):
                direction = self._input_queue.pop(0)
                self._execute_move(direction)
        elif self._input_queue:
            self._input_queue.clear()

        if gs and gs.state in (GameState.STATE_GAME_OVER, GameState.STATE_WIN) \
                and not self._ending and self._game_result is None:
            self._begin_ending(is_win=gs.state == GameState.STATE_WIN)

        if self._ending:
            self._end_timer -= dt
            if self._end_timer <= 0:
                self._ending = False
                self._save_game_result()

        self._update_mode_chip()
        self._update_props_ui()

        if self._target_page:
            target = self._target_page
            self._target_page = None
            return target
        return None

    def _draw_ending_overlay(self, surface: pygame.Surface) -> None:
        """结束过渡遮罩：淡入 + 标题弹出 + 卡片承载 / Animated game-over overlay"""
        gs = self._game_state
        if not gs or not gs.board:
            return
        progress = 1.0 - max(0.0, self._end_timer) / GAME_OVER_PAUSE
        fade = min(1.0, progress / 0.30)
        blit_overlay(surface, int(150 * fade))
        if fade <= 0.05:
            return

        card_w, card_h = 360, 140
        card = pygame.Rect(0, 0, card_w, card_h)
        card.center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
        card_alpha = min(255, int(255 * max(0.0, (progress - 0.08) / 0.3)))
        if card_alpha <= 0:
            return

        card_surf = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
        pygame.draw.rect(card_surf, (24, 26, 52, card_alpha), (0, 0, card_w, card_h),
                         border_radius=20)
        border_rgb = ACCENT_GOLD if self._ending_is_win else (110, 114, 170)
        pygame.draw.rect(card_surf, (*border_rgb, min(220, card_alpha)),
                         (0, 0, card_w, card_h), width=2, border_radius=20)
        surface.blit(card_surf, card.topleft)

        is_win = self._ending_is_win
        title = t("you_win") if is_win else t("game_over")
        pop = min(1.0, max(0.0, progress / 0.45))
        scale = 0.82 + 0.18 * (1 - (1 - pop) ** 3)
        font_size = max(12, int(FONT_SIZE_LARGE_TITLE * scale))
        font_big = get_font_manager().get_font(font_size, bold=True)
        title_color = ACCENT_GOLD if is_win else COLOR_TEXT
        title_surf = font_big.render(title, True, title_color)
        title_surf.set_alpha(int(255 * fade))
        surface.blit(title_surf, title_surf.get_rect(
            center=(WINDOW_WIDTH // 2, card.y + 38)))

        font_sm = get_font_manager().get_font(FONT_SIZE_SUBHEAD, bold=True)
        score_surf = font_sm.render(
            t("final_score_short", score=gs.board.score), True,
            ACCENT_GOLD if is_win else ACCENT_BLUE)
        score_surf.set_alpha(int(255 * fade))
        surface.blit(score_surf, score_surf.get_rect(
            center=(WINDOW_WIDTH // 2, card.y + 78)))

        font_hint = get_font_manager().get_font(FONT_SIZE_FOOTNOTE)
        hint_surf = font_hint.render(t("revive_unlimited_hint"), True, COLOR_TEXT_SECONDARY)
        hint_surf.set_alpha(int(235 * fade))
        surface.blit(hint_surf, hint_surf.get_rect(
            center=(WINDOW_WIDTH // 2, card.y + 112)))

    def draw(self, surface: pygame.Surface) -> None:
        """绘制游戏页面 / Draw game page"""
        blit_background(surface)

        self.btn_back.draw(surface)
        self.score_box.draw(surface)
        self.best_box.draw(surface)

        if self._chip_text:
            font = get_font_manager().get_font(FONT_SIZE_FOOTNOTE)
            text_w = font.size(self._chip_text)[0]
            chip = self._chip_rect.copy()
            chip.width = max(120, text_w + 28)
            chip.centerx = self._chip_rect.centerx
            draw_card(surface, chip, chip.height // 2, bg=CARD_BG)
            draw_text_centered(surface, self._chip_text, font,
                               COLOR_TEXT_SECONDARY, chip.center)

        if self._game_state and self._game_state.board:
            self.board_view.draw(surface, self._game_state.board)
            self._draw_hint_arrow(surface)

        self.particles.draw(surface)

        for f in self._floaters:
            f.draw(surface)

        self._draw_toasts(surface)

        gs = self._game_state
        if gs and self._game_result is None and (
                self._ending or gs.state in (GameState.STATE_GAME_OVER, GameState.STATE_WIN)):
            self._draw_ending_overlay(surface)

        # 道具栏置于过渡遮罩之上：过渡 1.1 秒内「复活 ×∞」亮起且可直接点击
        for btn in (self.btn_undo, self.btn_hint, self.btn_revive):
            btn.draw(surface)

    def get_game_result(self) -> Optional[dict]:
        """获取游戏结果（供结算页面使用）/ Get game result (for result page)"""
        return self._game_result
