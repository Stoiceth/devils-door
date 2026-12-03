import pygame

from game import config
from game.scene import Scene
from ui.pause import PauseScene
from ui.widgets import draw_text


class PlayScene(Scene):
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.manager.push(PauseScene(self.manager, self))

    def update(self, dt):
        pass  # Phase 2: player physics goes here

    def draw(self, surface):
        surface.fill(config.BG)
        draw_text(surface, "PLAY SCENE - Phase 2 goes here", 32, config.WHITE,
                  (config.WIDTH // 2, config.HEIGHT // 2))
        draw_text(surface, "ESC to pause", 24, config.YELLOW,
                  (config.WIDTH // 2, config.HEIGHT // 2 + 40))