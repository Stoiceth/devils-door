import pygame

from game import config
from game.level import Level
from game.player import Player
from game.scene import Scene
from game.traps import TrapSystem
from ui.pause import PauseScene
from ui.widgets import draw_text

JUMP_KEYS = (pygame.K_SPACE, pygame.K_UP, pygame.K_w)


class PlayScene(Scene):
    def __init__(self, manager, level_id):
        super().__init__(manager)
        data = manager.db.get_level(level_id)     # loaded from SQLite
        self.level_id = level_id
        self.level = Level(data)
        self.traps = TrapSystem(self.level, data["traps"])
        self.deaths = 0
        self.won = False
        self.respawn()

    def respawn(self):
        self.traps.reset()
        self.player = Player(*self.level.spawn_pos())

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.won:
                    self.manager.pop()            # back to level select
                else:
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
        self.traps.update(dt, self.player.rect)
        self.player.update(dt, self.level, pygame.key.get_pressed())

        if self.player.rect.top > config.HEIGHT or self.traps.kills(self.player.rect):
            self.deaths += 1
            self.respawn()
        elif self.player.rect.colliderect(self.level.door_rect()):
            self.won = True

    def draw(self, surface):
        self.level.draw(surface)
        self.traps.draw(surface)
        self.player.draw(surface)
        draw_text(surface, self.level.name, 28, config.DARK, (config.WIDTH // 2, 24))
        draw_text(surface, f"Deaths: {self.deaths}", 28, config.DARK, (80, 24))
        if self.won:
            cx, cy = config.WIDTH // 2, config.HEIGHT // 2
            draw_text(surface, "LEVEL COMPLETE", 64, config.WHITE, (cx, cy - 30))
            draw_text(surface, "R restart   |   ESC levels", 28, config.WHITE, (cx, cy + 20))