# -*- coding: utf-8 -*-
# @Function: 结算页面 / Result page - 游戏结束/获胜展示（无限复活与继续挑战）

import pygame
from typing import Optional, Any

from src.views.pages.base_page import Page
from src.views.ui_components import Button, Label
from src.config import (
    WINDOW_WIDTH, COLOR_TEXT, COLOR_TEXT_SECONDARY,
    COLOR_TEXT_TERTIARY, ACCENT_BLUE, ACCENT_GREEN, ACCENT_GOLD, CARD_BG,
    FONT_SIZE_TITLE1, FONT_SIZE_SUBHEAD, FONT_SIZE_BODY, FONT_SIZE_FOOTNOTE,
)
from src.utils import (
    blit_background, draw_card, draw_glow, draw_text_centered, get_font_manager,
)
from src.i18n import t

_SCORE_ROLL = 0.7


class ResultPage(Page):
    """结算页面 / Result page"""

    def __init__(self) -> None:
        super().__init__("result")
        self._init_ui()

    def _init_ui(self) -> None:
        """初始化 UI / Initialize UI"""
        cx = WINDOW_WIDTH // 2
        panel_y = 52
        self.panel_rect = pygame.Rect(180, panel_y, 440, 440)

        self.title_label = Label(cx, panel_y + 44, "", font_size=FONT_SIZE_TITLE1,
                                 color=COLOR_TEXT, bold=True, centered=True)
        self.score_title = Label(cx, panel_y + 84, t("final_score"),
                                 font_size=FONT_SIZE_SUBHEAD, color=COLOR_TEXT_TERTIARY,
                                 centered=True)
        self.score_label = Label(cx, panel_y + 124, "0", font_size=44,
                                 color=ACCENT_GOLD, bold=True, centered=True)

        self.stats_y = panel_y + 166
        self.stat_labels = []
        self._is_new_record = False

        self.revive_hint_label = Label(cx, 342, t("revive_unlimited_hint"),
                                       font_size=FONT_SIZE_FOOTNOTE,
                                       color=COLOR_TEXT_TERTIARY, centered=True)

        self.btn_revive = Button(
            222, 358, 356, 44, f"{t('revive')} ×∞", font_size=FONT_SIZE_BODY,
            color=ACCENT_GREEN, hover_color=(96, 236, 190),
            text_color=(14, 44, 34),
            style="primary", shadow=True, callback=self._on_revive,
        )
        self.btn_retry = Button(
            222, 414, 172, 44, t("play_again"), font_size=FONT_SIZE_BODY,
            callback=self._on_retry,
        )
        self.btn_menu = Button(
            406, 414, 172, 44, t("back_to_menu"), font_size=FONT_SIZE_BODY,
            color=CARD_BG, hover_color=(66, 70, 116),
            text_color=COLOR_TEXT_SECONDARY, style="ghost", shadow=False,
            callback=self._on_menu,
        )

        self.buttons = [self.btn_revive, self.btn_retry, self.btn_menu]
        self._target_page: Optional[str] = None
        self._result_data: dict = {}
        self._is_win = False
        self._can_revive = True
        self._score_target = 0
        self._score_display = 0
        self._score_timer = 0.0

    def _on_retry(self) -> None:
        """点击重试 / Click retry"""
        self._target_page = "game"

    def _on_menu(self) -> None:
        """点击菜单 / Click menu"""
        self._target_page = "menu"

    def _on_revive(self) -> None:
        """点击复活或胜利后继续游戏 / Revive or keep playing"""
        if not self.btn_revive.visible or not self._can_revive:
            return
        self._target_page = "revive_game"

    def on_enter(self, **kwargs: Any) -> None:
        """进入结算页面 / Enter result page"""
        super().on_enter(**kwargs)
        self._target_page = None
        for btn in self.buttons:
            btn.is_hovered = False
            btn.is_pressed = False
        self._result_data = kwargs.get("result", {}) or {}
        self._update_display()

    def _update_display(self) -> None:
        """更新显示内容并同步当前语言按钮文本与按钮排布 / Update display and layout"""
        data = self._result_data
        is_win = bool(data.get("is_win", False))
        # 继续游戏只对经典可动胜利开放；缺省 can_continue 时胜利页默认不开放
        can_revive = (not is_win) or bool(data.get("can_continue", False))
        self._is_win = is_win
        self._can_revive = can_revive
        self._is_new_record = bool(data.get("is_new_record", False))

        self.title_label.set_text(t("you_win") if is_win else t("game_over"))
        self.score_title.set_text(t("final_score"))
        self.btn_revive.text = t("keep_going") if is_win else f"{t('revive')} ×∞"
        self.btn_revive.visible = can_revive
        self.btn_retry.text = t("play_again")
        self.btn_menu.text = t("back_to_menu")
        self.revive_hint_label.visible = can_revive
        self.revive_hint_label.set_text(
            (t("keep_playing_hint") if is_win else t("revive_unlimited_hint"))
            if can_revive else ""
        )

        # 三按钮保持原位；两按钮（无复活/继续）下移居中偏下，避免卡片下方留白
        self.btn_revive.rect.y = 358
        btn_y = 414 if can_revive else 382
        self.btn_retry.rect.y = btn_y
        self.btn_menu.rect.y = btn_y

        self._score_target = int(data.get("score", 0) or 0)
        self._score_display = 0
        self._score_timer = 0.0
        self.score_label.set_text("0")

        mode_names = {"classic": t("mode_classic"), "timed": t("mode_timed"),
                      "challenge": t("mode_challenge")}
        mode = mode_names.get(data.get("mode", "classic"), t("mode_classic"))
        self.stat_labels = [
            (t("max_tile"), str(data.get("max_tile", 0))),
            (t("move_count"), str(data.get("move_count", 0))),
            (t("mode_label"), mode),
            (t("elapsed_time"), self._fmt_time(data.get("elapsed_time", 0) or 0)),
        ]

    @staticmethod
    def _fmt_time(seconds: float) -> str:
        minutes = int(seconds) // 60
        secs = int(seconds) % 60
        return f"{minutes:02d}:{secs:02d}"

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """处理事件（含 R 快捷键复活）/ Handle events"""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            if self.btn_revive.visible and self._can_revive:
                self._on_revive()
            return None
        for btn in self.buttons:
            btn.handle_event(event)
        return None

    def update(self, dt: float) -> Optional[str]:
        """更新 / Update"""
        for btn in self.buttons:
            btn.update(dt)

        if self._score_display < self._score_target:
            self._score_timer += dt
            progress = min(1.0, self._score_timer / _SCORE_ROLL)
            eased = 1 - (1 - progress) ** 3
            value = int(round(self._score_target * eased))
            if value != self._score_display:
                self._score_display = value
                self.score_label.set_text(str(value))
        elif self._score_display != self._score_target:
            self._score_display = self._score_target
            self.score_label.set_text(str(self._score_target))

        if self._target_page:
            target = self._target_page
            self._target_page = None
            return target
        return None

    def draw(self, surface: pygame.Surface) -> None:
        """绘制结算页面 / Draw result page"""
        blit_background(surface)

        rect = self.panel_rect
        cx = WINDOW_WIDTH // 2

        draw_glow(surface, rect, ACCENT_GOLD if self._is_win else ACCENT_BLUE,
                  alpha=34, blur=18, radius=20)
        draw_card(surface, rect, 20)

        self.title_label.draw(surface)
        self.score_title.draw(surface)
        self.score_label.draw(surface)

        if self._is_new_record:
            font_badge = get_font_manager().get_font(13, bold=True)
            text = t("new_record")
            tw = font_badge.size(text)[0]
            badge = pygame.Rect(0, 0, tw + 22, 24)
            badge.centery = rect.y + 84
            badge.left = cx + 62
            draw_glow(surface, badge, ACCENT_GOLD, alpha=36, blur=8, radius=12)
            draw_card(surface, badge, 12, bg=(64, 52, 16))
            draw_text_centered(surface, text, font_badge, ACCENT_GOLD, badge.center)

        grid_w, grid_h = 184, 48
        grid_gap = 10
        start_x = cx - (grid_w * 2 + grid_gap) // 2
        for i, (title, value) in enumerate(self.stat_labels):
            row, col = divmod(i, 2)
            cell = pygame.Rect(start_x + col * (grid_w + grid_gap),
                               self.stats_y + row * (grid_h + grid_gap),
                               grid_w, grid_h)
            draw_card(surface, cell, 12, bg=(32, 34, 62))
            font_t = get_font_manager().get_font(12)
            font_v = get_font_manager().get_font(17, bold=True)
            draw_text_centered(surface, title, font_t, COLOR_TEXT_TERTIARY,
                               (cell.centerx, cell.y + 12))
            draw_text_centered(surface, value, font_v, COLOR_TEXT_SECONDARY,
                               (cell.centerx, cell.y + 33))

        self.revive_hint_label.draw(surface)

        for btn in self.buttons:
            btn.draw(surface)
