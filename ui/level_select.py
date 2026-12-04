import pygame

from game import config
from game.play import PlayScene
from game.scene import Scene
from ui.widgets import draw_text
from ui.level_stats import LevelStatsScene


class LevelSelectScene(Scene):
    def __init__(self, manager):
        super().__init__(manager)
        self.levels = manager.db.list_levels()
        self.selected = 0

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self.manager.pop()
        elif not self.levels:
            return
        elif event.key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % len(self.levels)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(self.levels)
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            level_id = self.levels[self.selected]["id"]
            self.manager.push(PlayScene(self.manager, level_id))
        elif event.key == pygame.K_l:
            level_id = self.levels[self.selected]["id"]
            self.manager.push(LevelStatsScene(self.manager, level_id))

    def draw(self, surface):
        surface.fill(config.DARK)
        cx = config.WIDTH // 2
        draw_text(surface, "SELECT LEVEL", 56, config.YELLOW, (cx, 80))
        if not self.levels:
            draw_text(surface, "No levels in the database", 32, config.WHITE, (cx, 260))
        for i, level in enumerate(self.levels):
            color = config.YELLOW if i == self.selected else config.WHITE
            label = f"> {level['name']} <" if i == self.selected else level["name"]
            draw_text(surface, label, 34, color, (cx, 170 + i * 50))
        draw_text(surface, "ENTER play   |   L stats   |   ESC back", 24, config.WHITE,
                  (cx, config.HEIGHT - 40))