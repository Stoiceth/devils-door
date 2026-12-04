import pygame

from game import config
from ui.level_select import LevelSelectScene
from game.scene import Scene
from ui.widgets import draw_text


class MenuScene(Scene):
    OPTIONS = ["Play", "Quit"]

    def __init__(self, manager):
        super().__init__(manager)
        self.selected = 0

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % len(self.OPTIONS)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(self.OPTIONS)
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            choice = self.OPTIONS[self.selected]
            if choice == "Play":
                self.manager.push(LevelSelectScene(self.manager))
            elif choice == "Quit":
                self.manager.pop()  # empty stack = game closes

    def draw(self, surface):
        surface.fill(config.DARK)
        cx = config.WIDTH // 2
        draw_text(surface, config.TITLE.upper(), 72, config.YELLOW, (cx, 150))
        for i, option in enumerate(self.OPTIONS):
            color = config.YELLOW if i == self.selected else config.WHITE
            label = f"> {option} <" if i == self.selected else option
            draw_text(surface, label, 40, color, (cx, 300 + i * 60))