# -*- coding: utf-8 -*-
# @Function: 成就页面 / Achievements page - 9 项完整展示（深空霓虹主题）

import pygame
from typing import Optional, Any, List

from src.views.pages.base_page import Page
from src.views.ui_components import Button, Label
from src.models.achievements import get_all_achievements
from src.config import (
    WINDOW_WIDTH, COLOR_TEXT, COLOR_TEXT_SECONDARY, COLOR_TEXT_TERTIARY,
    ACCENT_GOLD, CARD_BG, CARD_BORDER, COLOR_TEXT_QUATERNARY,
    FONT_SIZE_TITLE1, FONT_SIZE_BODY,
)
from src.utils import (
    blit_background, draw_card, draw_glow, draw_text_centered, get_font_manager,
)
from src.i18n import t


class AchievementsPage(Page):
    """成就页面（完整展示全部 9 项成就）/ Achievements page"""

    def __init__(self) -> None:
        super().__init__("achievements")
        self._init_ui()

    def _init_ui(self) -> None:
        """初始化 UI / Initialize UI"""
        cx = WINDOW_WIDTH // 2

        self.title_label = Label(cx, 48, t("achievements_title"), font_size=FONT_SIZE_TITLE1,
                                 color=COLOR_TEXT, bold=True, centered=True)

        self.panel_rect = pygame.Rect(160, 82, 480, 448)

        self.btn_back = Button(
            cx - 90, 540, 180, 44,
            t("back_to_menu"), font_size=FONT_SIZE_BODY,
            color=CARD_BG, hover_color=(66, 70, 116),
            text_color=COLOR_TEXT_SECONDARY, style="ghost", shadow=False,
            callback=self._on_back,
        )

        self.buttons = [self.btn_back]
        self._target_page: Optional[str] = None
        self._achievements: List[dict] = []
        self._last_card_rects: List[pygame.Rect] = []

    def _on_back(self) -> None:
        """返回 / Go back"""
        self._target_page = "menu"

    def on_enter(self, **kwargs: Any) -> None:
        """进入页面 / Enter page"""
        super().on_enter(**kwargs)
        self._target_page = None
        self.title_label.set_text(t("achievements_title"))
        self.btn_back.text = t("back_to_menu")
        self._achievements = get_all_achievements()

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """处理事件 / Handle event"""
        for btn in self.buttons:
            btn.handle_event(event)
        return None

    def update(self, dt: float) -> Optional[str]:
        """更新 / Update"""
        for btn in self.buttons:
            btn.update(dt)
        if self._target_page:
            target = self._target_page
            self._target_page = None
            return target
        return None

    def draw(self, surface: pygame.Surface) -> None:
        """绘制成就页面（9 项卡片全部位于面板内）/ Draw all nine achievements"""
        blit_background(surface)

        self.title_label.draw(surface)
        draw_glow(surface, self.panel_rect, ACCENT_GOLD, alpha=20, blur=16, radius=20)
        draw_card(surface, self.panel_rect, 20)

        cx = WINDOW_WIDTH // 2
        start_y = self.panel_rect.y + 12
        item_h = 46
        font_name = get_font_manager().get_font(14, bold=True)
        font_desc = get_font_manager().get_font(11)
        font_status = get_font_manager().get_font(11, bold=True)
        font_icon = get_font_manager().get_font(14, bold=True)

        self._last_card_rects = []
        for i, ach in enumerate(self._achievements):
            y = start_y + i * item_h
            item_rect = pygame.Rect(cx - 216, y + 3, 432, 40)
            if item_rect.bottom > self.panel_rect.bottom - 8:
                break
            self._last_card_rects.append(item_rect)

            unlocked = ach["unlocked"]
            row_bg = (48, 50, 86) if unlocked else (34, 36, 64)
            border = ACCENT_GOLD if unlocked else (68, 72, 110)
            draw_card(surface, item_rect, 11, bg=row_bg, border=border)

            # 左侧 28px 圆形徽标
            icon_center = (item_rect.x + 26, item_rect.centery)
            pygame.draw.circle(surface, ACCENT_GOLD if unlocked else (64, 68, 102),
                               icon_center, 14)
            if unlocked:
                cx0, cy0 = icon_center
                pygame.draw.line(surface, (40, 34, 10), (cx0 - 5, cy0),
                                 (cx0 - 1, cy0 + 4), width=2)
                pygame.draw.line(surface, (40, 34, 10), (cx0 - 1, cy0 + 4),
                                 (cx0 + 6, cy0 - 4), width=2)
            else:
                draw_text_centered(surface, "?", font_icon, (150, 154, 188), icon_center)

            # 名称与描述上下两行，严格不重叠
            name_surf = font_name.render(ach["name"], True,
                                         COLOR_TEXT if unlocked else (168, 172, 202))
            surface.blit(name_surf, name_surf.get_rect(
                midleft=(item_rect.x + 50, item_rect.centery - 9)))
            desc_surf = font_desc.render(ach["description"], True,
                                         COLOR_TEXT_TERTIARY if unlocked else (118, 122, 154))
            surface.blit(desc_surf, desc_surf.get_rect(
                midleft=(item_rect.x + 50, item_rect.centery + 11)))

            status_text = t("achieved") if unlocked else t("locked")
            status_color = ACCENT_GOLD if unlocked else COLOR_TEXT_QUATERNARY
            draw_text_centered(surface, status_text, font_status, status_color,
                               (item_rect.right - 40, item_rect.centery))

        self.btn_back.draw(surface)
