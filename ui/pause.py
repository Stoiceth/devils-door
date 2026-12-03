import pygame

from game import config
from game.scene import Scene
from ui.widgets import draw_text


class PauseScene(Scene):
    def __init__(self, manager, background):
        super().__init__(manager)
        self.background = background  # the frozen play scene underneath
        self.overlay = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
        self.overlay.fill((0, 0, 0, 150))

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self.manager.pop()          # resume
        elif event.key == pygame.K_q:
            self.manager.pop()          # remove pause
            self.manager.pop()          # remove play -> back to menu

    def draw(self, surface):
        self.background.draw(surface)
        surface.blit(self.overlay, (0, 0))
        cx, cy = config.WIDTH // 2, config.HEIGHT // 2
        draw_text(surface, "PAUSED", 64, config.WHITE, (cx, cy - 40))
        draw_text(surface, "ESC resume   |   Q quit to menu", 28, config.WHITE, (cx, cy + 20))