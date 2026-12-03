import pygame

from game import config
from game.level import TEST_LEVEL, Level
from game.player import Player
from game.scene import Scene
from ui.pause import PauseScene
from ui.widgets import draw_text

JUMP_KEYS = (pygame.K_SPACE, pygame.K_UP, pygame.K_w)


class PlayScene(Scene):
    def __init__(self, manager):
        super().__init__(manager)
        self.level = Level(TEST_LEVEL)
        self.deaths = 0
        self.won = False
        self.respawn()

    def respawn(self):
        self.player = Player(*self.level.spawn_pos())

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.push(PauseScene(self.manager, self))
            elif event.key in JUMP_KEYS:
                self.player.queue_jump()
            elif event.key == pygame.K_r and self.won:
                self.won = False
                self.deaths = 0
                self.respawn()
        elif event.type == pygame.KEYUP and event.key in JUMP_KEYS:
            self.player.release_jump()

    def update(self, dt):
        if self.won:
            return
        self.player.update(dt, self.level, pygame.key.get_pressed())
        if self.player.rect.top > config.HEIGHT:
            self.deaths += 1
            self.respawn()
        elif self.player.rect.colliderect(self.level.door_rect()):
            self.won = True

    def draw(self, surface):
        self.level.draw(surface)
        self.player.draw(surface)
        draw_text(surface, f"Deaths: {self.deaths}", 28, config.DARK, (80, 24))
        if self.won:
            cx, cy = config.WIDTH // 2, config.HEIGHT // 2
            draw_text(surface, "LEVEL COMPLETE", 64, config.WHITE, (cx, cy - 30))
            draw_text(surface, "R restart   |   ESC menu", 28, config.WHITE, (cx, cy + 20))