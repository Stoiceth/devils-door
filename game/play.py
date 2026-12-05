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
        self.next_id = manager.db.next_official_level_id(level_id) if data["official"] else None
        self.is_story = data["official"]
        self.run_id = None
        self._start_run()

    # ---------- run tracking ----------

    def _start_run(self):
        self.deaths = 0
        self.elapsed = 0.0
        self.won = False
        self.run_id = self.manager.db.start_run(self.manager.user["id"], self.level_id)
        self.respawn()

    def _finish_run(self, completed):
        if self.run_id is None:       # already saved
            return
        self.manager.db.finish_run(self.run_id, self.deaths, int(self.elapsed * 1000), completed)
        self.run_id = None

    def on_exit(self):
        self._finish_run(completed=False)   # left without winning

    def _die(self, cause):
        x = self.player.rect.centerx
        y = min(self.player.rect.centery, config.HEIGHT - 1)   # falls are drawn on the bottom row
        self.manager.db.record_death(self.run_id, x, y, cause)
        self.deaths += 1
        self.respawn()

    def respawn(self):
        self.traps.reset()
        self.player = Player(*self.level.spawn_pos())

    # ---------- scene ----------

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
                self._start_run()
            elif event.key == pygame.K_n and self.won and self.next_id:
                self.manager.replace(PlayScene(self.manager, self.next_id))
        elif event.type == pygame.KEYUP and event.key in JUMP_KEYS:
            self.player.release_jump()

    def update(self, dt):
        if self.won:
            return
        self.elapsed += dt
        self.traps.update(dt, self.player.rect)
        self.player.update(dt, self.level, pygame.key.get_pressed())

        if self.player.rect.top > config.HEIGHT:
            self._die("fall")
            return
        cause = self.traps.killer(self.player.rect)
        if cause:
            self._die(cause)
        elif self.player.rect.colliderect(self.level.door_rect()):
            self.won = True
            self._finish_run(completed=True)

    def draw(self, surface):
        self.level.draw(surface)
        self.traps.draw(surface)
        self.player.draw(surface)
        draw_text(surface, f"Deaths: {self.deaths}", 28, config.DARK, (80, 24))
        draw_text(surface, self.level.name, 28, config.DARK, (config.WIDTH // 2, 24))
        draw_text(surface, f"{self.elapsed:.2f}s", 28, config.DARK, (config.WIDTH - 70, 24))
        if self.won:
            cx, cy = config.WIDTH // 2, config.HEIGHT // 2
            draw_text(surface, "LEVEL COMPLETE", 64, config.WHITE, (cx, cy - 50))
            draw_text(surface, f"{self.elapsed:.2f}s   |   {self.deaths} deaths", 32, config.WHITE, (cx, cy))
            if self.next_id:
                hint = "R retry   |   N next level   |   ESC levels"
            elif self.is_story:
                hint = "You beat the final level!   R retry   |   ESC levels"
            else:
                hint = "R retry   |   ESC levels"
            draw_text(surface, hint, 28, config.WHITE, (cx, cy + 45))