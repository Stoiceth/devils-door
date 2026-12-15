from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parent.parent

from game import config
from game.audio import audio
from game.effects import DeathBurst, ConfettiBurst
from game.level import Level
from game.player import Player
from game.scene import Scene
from game.traps import TrapSystem
from ui.pause import PauseScene
from ui.widgets import Button, button_row, draw_text

JUMP_KEYS = (pygame.K_SPACE, pygame.K_UP, pygame.K_w)
CONTINUE_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_n)
WIN_LOCK = 0.4      # seconds before the win screen accepts input (stops accidental skips)

# Story Mode background music plays only while inside an official level
MUSIC_M4A = ROOT / "assets" / "audio" / "music" / "BG On Game.m4a"
MUSIC_OGG = ROOT / "assets" / "audio" / "music" / "BG On Game.ogg"
STORY_MUSIC = MUSIC_OGG if MUSIC_OGG.exists() else MUSIC_M4A


# ====================================================================
# PlayScene - the actual gameplay screen
# Owns the level, traps, player, run record and the HUD.
# ====================================================================
class PlayScene(Scene):
    # Load the level from the database and start a run.
    def __init__(self, manager, level_id):
        super().__init__(manager)
        data = manager.db.get_level(level_id)     # loaded from SQLite
        self.level_id = level_id
        self.level = Level(data)
        self.traps = TrapSystem(self.level, data["traps"])
        self.is_story = data["official"]
        self.next_id = manager.db.next_official_level_id(level_id) if self.is_story else None
        self.level_name = data["name"]

        labels = (["Next Level"] if self.next_id else []) + ["Retry", "Levels"]
        self.win_buttons = button_row(labels, config.HEIGHT // 2 + 85, width=170)
        self.pause_button = Button("Pause", (config.WIDTH - 55, 24), size=(90, 32), font_size=22)
        self.shade = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
        self.shade.fill((0, 0, 0, 140))
        self.flash = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)

        self.run_id = None
        self._next_level = False   # set True when continuing to the next level
        self._start_run()

        # Wire music based on level category
        if audio.is_demon_level(self.level_name):
            audio.play_music("demon")
        elif not self.is_story:
            audio.play_music("custom")
        else:
            audio.play_music("story")

    # ---------- run tracking ----------

    # Begin tracking a fresh attempt: deaths, elapsed time and run id.
    def _start_run(self):
        self.deaths = 0
        self.elapsed = 0.0
        self.won = False
        self.win_time = 0.0
        self.burst = None
        self.confetti = None
        self.run_id = self.manager.db.start_run(self.manager.user["id"], self.level_id)
        self.respawn()

    # Save the run's totals exactly once (on a win or when leaving).
    def _finish_run(self, completed):
        if self.run_id is None:       # already saved
            return
        self.manager.db.finish_run(self.run_id, self.deaths, int(self.elapsed * 1000), completed)
        self.run_id = None

    # Leaving without winning still saves the attempt.
    def on_exit(self):
        self._finish_run(completed=False)   # left without winning
        if self.is_story and not self._next_level:
            pygame.mixer.music.fadeout(300)

    # Record where and why the player died, then play the death effect.
    def _die(self, cause):
        x = self.player.rect.centerx
        y = min(self.player.rect.centery, config.HEIGHT - 1)   # falls are drawn on the bottom row
        self.manager.db.record_death(self.run_id, x, y, cause)
        self.deaths += 1
        self.burst = DeathBurst(x, min(y, config.HEIGHT - 10))  # respawn when the effect ends
        audio.play_sfx("death")

    # Reset the level and traps, then create a fresh player.
    def respawn(self):
        self.traps.reset()
        self.player = Player(*self.level.spawn_pos())

    # ---------- actions ----------

    # Win-screen buttons: next level, retry, or back to the level list.
    def _win_action(self, action):
        if action == "Next Level" and self.next_id:
            self._next_level = True   # don't fade music on exit
            self.manager.replace(PlayScene(self.manager, self.next_id))   # load the next level
        elif action == "Retry":
            self._start_run()
        elif action == "Levels":
            self._next_level = False  # fade music on exit
            self.manager.pop()

    # ---------- scene ----------

    # Input: pause, jump, or the win-screen buttons.
    def handle_event(self, event):
        key = event.key if event.type == pygame.KEYDOWN else None

        if self.won:
            if self.win_time < WIN_LOCK:
                return
            for label, button in self.win_buttons.items():
                if button.handle_event(event):
                    self._win_action(label)
                    return
            if key in CONTINUE_KEYS:
                audio.play_sfx("click")
                self._win_action("Next Level" if self.next_id else "Levels")
            elif key == pygame.K_r:
                audio.play_sfx("click")
                self._win_action("Retry")
            elif key == pygame.K_ESCAPE:
                audio.play_sfx("click")
                self._win_action("Levels")
            return

        if self.pause_button.handle_event(event) or key == pygame.K_ESCAPE:
            self.manager.push(PauseScene(self.manager, self))
        elif self.burst:
            return                                  # no control while dying
        elif key in JUMP_KEYS:
            self.player.queue_jump()
        elif event.type == pygame.KEYUP and event.key in JUMP_KEYS:
            self.player.release_jump()

    # One frame: move the player and traps, then check falling, death, door.
    def update(self, dt):
        if self.won:
            self.win_time += dt
            if self.confetti:
                self.confetti.update(dt)
            return
        self.elapsed += dt
        if self.burst:
            self.burst.update(dt)
            if self.burst.done:
                self.burst = None
                self.respawn()
            return

        self.traps.update(dt, self.player.rect)
        self.player.update(dt, self.level, pygame.key.get_pressed(), inverted=self.traps.inverted)
        self.traps.bounce(self.player)

        if self.player.rect.top > config.HEIGHT:
            self._die("fall")
            return
        cause = self.traps.killer(self.player.rect)
        if cause:
            self._die(cause)
        elif self.player.rect.colliderect(self.level.door_rect()):
            self.won = True
            self._finish_run(completed=True)
            audio.play_sfx("win")
            self.confetti = ConfettiBurst(config.WIDTH // 2, 100)

    # Draw the level, traps, player and the HUD on top.
    def draw(self, surface):
        self.level.draw(surface)
        self.traps.draw(surface)
        if self.burst:
            self.burst.draw(surface)
            alpha = int(110 * self.burst.flash())
            if alpha:
                self.flash.fill((200, 0, 0, alpha))
                surface.blit(self.flash, (0, 0))
        elif self.won and self.confetti:
            self.confetti.draw(surface)
            self.player.draw(surface)
        else:
            self.player.draw(surface)

        draw_text(surface, f"Deaths: {self.deaths}", 28, config.DARK, (80, 24))
        draw_text(surface, self.level.name, 28, config.DARK, (config.WIDTH // 2, 24))
        draw_text(surface, f"{self.elapsed:.2f}s", 28, config.DARK, (config.WIDTH - 170, 24))
        if self.traps.inverted and not self.won and not self.burst:
            draw_text(surface, "CONTROLS INVERTED!", 26, config.PURPLE, (config.WIDTH // 2, 54))

        if not self.won:
            self.pause_button.draw(surface)
            return

        surface.blit(self.shade, (0, 0))
        if self.confetti:
            self.confetti.draw(surface)
        cx, cy = config.WIDTH // 2, config.HEIGHT // 2
        draw_text(surface, "LEVEL COMPLETE", 64, config.WHITE, (cx, cy - 60))
        draw_text(surface, f"{self.elapsed:.2f}s   |   {self.deaths} deaths", 32, config.WHITE, (cx, cy - 10))
        for label, button in self.win_buttons.items():
            button.draw(surface, highlight=True if label == "Next Level" else None)
