import pygame

from game import config
from game.audio import audio
from game.scene import Scene
from ui.widgets import ButtonList, draw_text


# Pause overlay - drawn on top of the frozen gameplay scene.
class PauseScene(Scene):
    OPTIONS = ["Resume", "Quit to levels"]

    def __init__(self, manager, background):
        super().__init__(manager)
        self.background = background  # the frozen play scene underneath
        self.overlay = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
        self.overlay.fill((0, 0, 0, 150))
        self.menu = ButtonList(self.OPTIONS, top=config.HEIGHT // 2 + 10)

        # Pause music while the level is paused
        audio.pause_music()

    def _resume(self):
        audio.unpause_music()  # resume music when gameplay continues
        self.manager.pop()

    def _quit(self):
        audio.stop_music()  # stop music when leaving the level
        self.manager.pop()   # remove pause
        self.manager.pop()   # remove play -> back to level select

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._resume()
                return
            if event.key == pygame.K_q:
                self._quit()
                return
        choice = self.menu.handle_event(event)
        if choice == 0:
            self._resume()
        elif choice == 1:
            self._quit()

    def draw(self, surface):
        self.background.draw(surface)
        surface.blit(self.overlay, (0, 0))
        draw_text(surface, "PAUSED", 64, config.WHITE, (config.WIDTH // 2, config.HEIGHT // 2 - 60))
        self.menu.draw(surface)
