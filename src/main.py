# -*- coding: utf-8 -*-
# @Function: 2048 游戏主入口 / 2048 Game main entry point

import sys
import os

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# 隐藏控制台窗口（Windows平台）
def hide_console_window():
    """隐藏控制台窗口 / Hide console window on Windows"""
    if sys.platform == 'win32':
        try:
            import ctypes
            console_window = ctypes.windll.kernel32.GetConsoleWindow()
            if console_window:
                # SW_HIDE = 0
                ctypes.windll.user32.ShowWindow(console_window, 0)
        except Exception:
            pass

# 启动时隐藏控制台
hide_console_window()

import pygame
from src.config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, FPS,
    KEY_REPEAT_DELAY_MS, KEY_REPEAT_INTERVAL_MS,
    TRANSITION_DURATION,
)
from src.utils import blit_background
from src.views.display_manager import DisplayManager
from src.views.pages import (
    PageManager, MenuPage, GamePage, ResultPage,
    SettingsPage, AchievementsPage, PausePage, LoginPage,
)


def init_pygame() -> DisplayManager:
    """初始化 Pygame 与显示管理器 / Initialize Pygame and the display manager"""
    pygame.init()
    pygame.display.set_caption("2048 - 休闲游戏")
    dm = DisplayManager()
    dm.init(pygame.RESIZABLE)
    # 方向键按住连发：配合游戏页输入队列实现按住连续滑动
    pygame.key.set_repeat(KEY_REPEAT_DELAY_MS, KEY_REPEAT_INTERVAL_MS)
    return dm


class FadeTransition:
    """页面切换淡入淡出过渡 / Fade transition between pages

    out 阶段渐暗（此期间屏蔽输入），切页后 in 阶段渐亮。
    """

    def __init__(self, duration: float = TRANSITION_DURATION) -> None:
        self.duration = duration
        self.phase: str = ""       # "" | "out" | "in"
        self.alpha: float = 0.0
        self._action = None
        self._fade_surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        self._fade_surf.fill((6, 6, 16))

    def start(self, action) -> None:
        """开始过渡，action 为切页闭包 / Begin transition with a page-switch closure"""
        if self.phase:
            return  # 过渡中忽略新请求
        self.phase = "out"
        self.alpha = 0.0
        self._action = action

    @property
    def blocking(self) -> bool:
        """out 阶段屏蔽输入 / Input blocked during fade-out"""
        return self.phase == "out"

    def update(self, dt: float) -> None:
        if not self.phase:
            return
        if self.phase == "out":
            self.alpha += dt / self.duration
            if self.alpha >= 1.0:
                self.alpha = 1.0
                if self._action:
                    self._action()
                    self._action = None
                self.phase = "in"
        else:
            self.alpha -= dt / self.duration
            if self.alpha <= 0.0:
                self.phase = ""
                self.alpha = 0.0

    def draw(self, surface: pygame.Surface) -> None:
        if not self.phase:
            return
        self._fade_surf.set_alpha(int(255 * self.alpha))
        surface.blit(self._fade_surf, (0, 0))


def register_pages() -> PageManager:
    """注册所有页面 / Register all pages"""
    pm = PageManager()
    pm.register_page(MenuPage())
    pm.register_page(GamePage())
    pm.register_page(ResultPage())
    pm.register_page(SettingsPage())
    pm.register_page(AchievementsPage())
    pm.register_page(PausePage())
    pm.register_page(LoginPage())
    return pm


def main() -> None:
    """主函数 / Main entry point"""
    dm = init_pygame()
    canvas = dm.canvas
    clock = pygame.time.Clock()
    pm = register_pages()
    transition = FadeTransition()

    # 设置页面路由
    def handle_page_switch(page_name: str, **kwargs) -> None:
        """处理页面切换 / Handle page switch"""
        if page_name == "game" or page_name == "classic":
            # 结算页"再来一局"沿用上一局模式
            game_page = pm.get_page("game")
            mode = "classic"
            if game_page and game_page._game_state:
                mode = game_page._game_state.mode
            pm.switch_to("game", mode=mode)
        elif page_name == "timed":
            pm.switch_to("game", mode="timed")
        elif page_name == "challenge":
            pm.switch_to("game", mode="challenge")
        elif page_name == "restart":
            # 从暂停页重开：先弹出暂停页（清理压栈），再按原模式重进
            game_page = pm.get_page("game")
            mode = "classic"
            if game_page and game_page._game_state:
                mode = game_page._game_state.mode
            pm.pop_page()
            pm.switch_to("game", mode=mode)
        elif page_name == "result":
            game_page = pm.get_page("game")
            result = game_page.get_game_result() if game_page else None
            pm.switch_to("result", result=result or {})
        elif page_name == "revive_game":
            game_page = pm.get_page("game")
            if game_page and game_page.perform_revive():
                pm.switch_to("game", resume_existing=True)
            else:
                # 复活/继续失败时留在原结算页，不踢回主菜单
                pass
        elif page_name == "pause":
            # 暂停时同步暂停游戏计时，并清空缓存输入与手势起点
            game_page = pm.get_page("game")
            if game_page:
                if game_page._game_state:
                    game_page._game_state.pause()
                game_page._input_queue.clear()
                game_page._swipe_start = None
            pm.push_page("pause")
        elif page_name == "resume":
            # 从暂停恢复，pop 暂停页并恢复计时
            game_page = pm.get_page("game")
            if game_page and game_page._game_state:
                game_page._game_state.resume()
            pm.pop_page()
        elif page_name in ("menu", "settings", "achievements", "login"):
            # 若从暂停页离开，先弹出压栈的游戏页，避免残留脏栈
            if pm.current_page and pm.current_page.name == "pause":
                pm.pop_page()
            pm.switch_to(page_name)
        else:
            pm.switch_to(page_name)

    def request_page_switch(page_name: str, **kwargs) -> None:
        """经淡入淡出过渡切换页面 / Switch page via fade transition"""
        if transition.phase:
            return
        transition.start(lambda: handle_page_switch(page_name, **kwargs))

    # 启动时进入主菜单
    pm.switch_to("menu")

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0  # 转换为秒

        # 事件处理
        for event in pygame.event.get():
            # 窗口缩放：先调整视口，再补发一次鼠标移动以刷新 hover 状态
            # Window resize: update the viewport, then replay a motion to refresh hover.
            if event.type == pygame.VIDEORESIZE:
                dm.resize(event.w, event.h)
                try:
                    win_pos = pygame.mouse.get_pos()
                    motion_pos = (
                        dm.map_pos(win_pos)
                        if dm.is_inside_viewport(win_pos)
                        else (-1, -1)
                    )
                    motion = pygame.event.Event(
                        pygame.MOUSEMOTION,
                        {"pos": motion_pos, "rel": (0, 0), "buttons": pygame.mouse.get_pressed()},
                    )
                    if pm.current_page:
                        pm.current_page.handle_event(motion)
                except pygame.error:
                    pass
                continue

            if event.type == pygame.QUIT:
                running = False
                break

            # 过渡 out 阶段屏蔽输入，防止点到旧页面
            if transition.blocking:
                continue

            # 鼠标事件先从窗口坐标换算到 800x600 逻辑坐标。
            # 留边区域不参与交互：按下被吞掉，悬停坐标清除；抬起仍正常分发。
            # Convert mouse events to logical coordinates first. Letterbox presses are
            # swallowed and letterbox hover is cleared; button-up still dispatches.
            if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                inside = dm.is_inside_viewport(event.pos)
                event.outside_viewport = not inside
                dm.translate_event(event)
                if not inside:
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        continue
                    if event.type == pygame.MOUSEMOTION:
                        event.pos = (-1, -1)

            # 全局快捷键
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    current = pm.current_page
                    if current and current.name == "game":
                        # 游戏中按 ESC -> 暂停
                        request_page_switch("pause")
                        continue
                    elif current and current.name == "pause":
                        # 暂停中按 ESC -> 继续
                        request_page_switch("resume")
                        continue
                    elif current and current.name != "menu":
                        # 其他非菜单页面返回菜单
                        request_page_switch("menu")
                        continue
                    else:
                        # 菜单页面退出游戏
                        running = False
                        break

            # 分发到当前页面
            if pm.current_page:
                target = pm.current_page.handle_event(event)
                if target:
                    request_page_switch(target)

        # 更新
        if pm.current_page:
            target = pm.current_page.update(dt)
            if target:
                request_page_switch(target)
        transition.update(dt)

        # 绘制
        blit_background(canvas)
        pm.draw(canvas)
        transition.draw(canvas)
        dm.present()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
