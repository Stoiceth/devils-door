import pygame
from dsa.stack import Stack
from game import config
from game.audio import audio
from game.player import Player
from game.demon_sprites import DemonSpriteSystem
from game.effects import DeathBurst


# ====================================================================
# Scenes - every screen of the game is a Scene
# The manager keeps them on a stack: push to open, pop to go back.
# ====================================================================
class Scene:
    """Base class for every screen. Subclasses override what they need."""

    # Every scene gets the manager: database, current user, navigation.
    def __init__(self, manager):
        self.manager = manager

    # Override in each screen to react to keys and mouse.
    def handle_event(self, event):
        pass

    # Override to advance animations or physics.
    def update(self, dt):
        pass

    def draw(self, surface):
        pass

    # Called when the scene is popped - save data or stop music here.
    def on_exit(self):
        """Called when this scene is removed from the stack."""
        pass

    # Called when the scene above is popped and this one is visible again.
    def on_resume(self):
        """Called when this scene becomes the top scene again."""
        pass


from pathlib import Path
import pygame as _pygame

_ROOT = Path(__file__).resolve().parent.parent
_MUSIC_OGG = _ROOT / "assets" / "audio" / "music" / "BG On Game.ogg"
_MUSIC_M4A = _ROOT / "assets" / "audio" / "music" / "BG On Game.m4a"
MUSIC_FILE = _MUSIC_OGG if _MUSIC_OGG.exists() else _MUSIC_M4A


# Helper that starts the story background music.
def play_story_music(fade_ms=0):
    """Start (or resume) the story level music at 80% volume."""
    if not MUSIC_FILE.exists():
        return
    try:
        current = _pygame.mixer.music.get_busy()
        if current:
            _pygame.mixer.music.stop()
        _pygame.mixer.music.load(str(MUSIC_FILE))
        _pygame.mixer.music.set_volume(0.8)
        _pygame.mixer.music.play(-1, fade_ms=fade_ms)
    except Exception:
        try:
            _pygame.mixer.music.load(str(MUSIC_FILE))
            _pygame.mixer.music.set_volume(0.8)
            _pygame.mixer.music.play(-1)
        except Exception:
            pass


# Runs a task (like syncing levels), then opens the next scene.
# Also plays the little demon-chase animation while loading.
class LoadingScene(Scene):
    def __init__(self, manager, task_fn, next_scene_factory, style="startup", music="default"):
        super().__init__(manager)
        self.task_fn = task_fn
        self.next_scene_factory = next_scene_factory
        self.style = style
        self.music_type = music
        self.task_done = False
        self.elapsed = 0
        # 2s chase + 1s caught + 0.5s zoom = 3.5s total
        self.min_time = 3.0 if style == "startup" else 1.0  # 2.0s chase + 0.5s caught + 0.5s zoom
        try:
            self.font_title = pygame.font.SysFont("Arial", 64, bold=True)
            self.font_loading = pygame.font.SysFont("Arial", 32, bold=True)
        except Exception:
            self.font_title = pygame.font.Font(None, 64)
            self.font_loading = pygame.font.Font(None, 32)
        self.dots = ""
        self.dot_timer = 0
        self.cx = config.WIDTH // 2
        self.cy = config.HEIGHT // 2

        self.player_rect = pygame.FRect(self.cx - 200, 400, 30, 30)
        self.demon_rect = pygame.FRect(self.cx - 260, 390, 40, 40)
        self.phase = "chase" # "chase", "caught", "zoom"
        self.zoom_scale = 1.0

        # Load sprites for loading screen player
        self.player_sprites = Player.load_sprites()
        self.demon_sprites = DemonSpriteSystem.load()
        self.anim_frame = 0.0
        self.demon_anim_frame = 0.0
        self.death_burst = None

        # Play level-specific music on loading screen
        audio.play_music(self.music_type)

    def update(self, dt):
        self.elapsed += dt
        if not self.task_done:
            self.task_fn()
            self.task_done = True

        self.dot_timer += dt
        if self.dot_timer > 0.2:
            self.dot_timer = 0
            self.dots = "." * ((len(self.dots) + 1) % 4)

        if self.style == "startup":
            frames = self.player_sprites["walk"]
            if frames:
                self.anim_frame = (self.anim_frame + 8.0 * dt) % len(frames)

            demon_frames = self.demon_sprites.get("chase", [])
            if demon_frames:
                self.demon_anim_frame = (self.demon_anim_frame + 8.0 * dt) % len(demon_frames)

            if self.elapsed < 2.0:
                self.phase = "chase"
                self.player_rect.x += 150 * dt
                self.demon_rect.x += 155 * dt
            elif self.elapsed < 2.5:
                self.phase = "caught"
                # Demon catches player - demon moves to center of player
                self.demon_rect.center = self.player_rect.center
                if self.death_burst is None:
                    self.death_burst = DeathBurst(self.player_rect.centerx, self.player_rect.centery)
                    audio.play_music("demon")
                    audio.play_sfx("attack")
            elif self.elapsed < 3.0:
                self.phase = "zoom"
                zoom_progress = min(1.0, (self.elapsed - 2.5) / 0.5)
                self.zoom_scale = 1.0 + zoom_progress * 40.0

            if self.death_burst is not None and not self.death_burst.done:
                self.death_burst.update(dt)

        if self.task_done and self.elapsed >= self.min_time:
            self.manager.replace(self.next_scene_factory(self.manager))

    def draw(self, surface):
        if self.style == "startup":
            surface.fill(config.BG)
            draw_text_centered(surface, "DEVIL'S DOOR", self.font_title, config.WHITE, (self.cx, 140))

            if self.phase == "chase":
                # Chase: player flees left to right, demon chases behind
                player_frames = self.player_sprites.get("walk", [])
                if player_frames:
                    frame = player_frames[int(self.anim_frame) % len(player_frames)]
                    target_h = int(config.PLAYER_H * 1.6)
                    aspect = frame.get_width() / frame.get_height()
                    target_w = int(target_h * aspect)
                    scaled = pygame.transform.scale(frame, (target_w, target_h))
                    draw_rect = scaled.get_rect(midbottom=self.player_rect.midbottom)
                    surface.blit(scaled, draw_rect)

                demon_frames = self.demon_sprites.get("chase", [])
                if demon_frames:
                    frame = demon_frames[int(self.demon_anim_frame) % len(demon_frames)]
                    target_h = int(config.TILE * 1.4)
                    aspect = frame.get_width() / frame.get_height()
                    target_w = int(target_h * aspect)
                    scaled = pygame.transform.scale(frame, (target_w, target_h))
                    red_tint = scaled.copy()
                    red_tint.fill((255, 80, 80), special_flags=pygame.BLEND_MULT)
                    # Demon moves right, so it faces right (no flip)
                    draw_rect = red_tint.get_rect(midbottom=self.demon_rect.midbottom)
                    surface.blit(red_tint, draw_rect)

            elif self.phase == "caught":
                # Demon catches player: demon stands over player at center
                # Player is dead; DeathBurst shatters them instead of drawing the sprite

                demon_frames = self.demon_sprites.get("attack", [])
                if demon_frames:
                    frame = demon_frames[int(self.demon_anim_frame) % len(demon_frames)]
                    target_h = int(config.TILE * 1.6)
                    aspect = frame.get_width() / frame.get_height()
                    target_w = int(target_h * aspect)
                    scaled = pygame.transform.scale(frame, (target_w, target_h))
                    red_tint = scaled.copy()
                    red_tint.fill((255, 80, 80), special_flags=pygame.BLEND_MULT)
                    # Demon faces player (looks left since player is in front of it)
                    draw_rect = red_tint.get_rect(midbottom=self.demon_rect.midbottom)
                    surface.blit(red_tint, draw_rect)

                if self.death_burst is not None:
                    self.death_burst.draw(surface)

            # Progress bar below characters
            bar_w = 400
            bar_h = 10
            bar_y = 470
            pygame.draw.rect(surface, config.DARK, (self.cx - bar_w//2, bar_y, bar_w, bar_h))
            fill_w = min(bar_w, (self.elapsed / self.min_time) * bar_w)
            pygame.draw.rect(surface, config.YELLOW, (self.cx - bar_w//2, bar_y, fill_w, bar_h))

            if self.phase == "zoom":
                # Zoom: demon mouth opens and eats the entire screen as transition
                mouth_scale = min(1.0, (self.elapsed - 2.5) / 0.5)
                if mouth_scale > 0:
                    mouth_rect = pygame.Rect(0, 0, config.HEIGHT * mouth_scale * 2, config.HEIGHT * mouth_scale * 2)
                    mouth_rect.center = (self.cx, self.cy)
                    surface.fill((255, 0, 0), mouth_rect)
                    # Draw fangs on top - sharp, aggressive teeth filling the screen
                    fang_size = int(80 * mouth_scale)
                    if fang_size > 0:
                        left_fang = pygame.Rect(0, 0, fang_size * 2, fang_size * 2)
                        left_fang.center = (self.cx - mouth_rect.width * 0.4, self.cy)
                        right_fang = pygame.Rect(0, 0, fang_size * 2, fang_size * 2)
                        right_fang.center = (self.cx + mouth_rect.width * 0.4, self.cy)
                        pygame.draw.rect(surface, (255, 255, 255), left_fang)
                        pygame.draw.rect(surface, (255, 255, 255), right_fang)

        else: # in-game
            surface.fill(config.DARK)
            draw_text_centered(surface, f"LOADING{self.dots}", self.font_loading, config.WHITE, (self.cx, 250))
            # Progress bar
            pygame.draw.rect(surface, config.YELLOW, (self.cx - 280, 300, 560, 30), 2)
            fill = min(556, (self.elapsed / 1.0) * 556)
            pygame.draw.rect(surface, config.YELLOW, (self.cx - 278, 302, fill, 26))

def draw_text_centered(surface, text, font, color, center):
    text_surf = font.render(text, True, color)
    rect = text_surf.get_rect(center=center)
    surface.blit(text_surf, rect)



# ====================================================================
# SceneManager - owns the scene stack and shared state
# push opens a screen, pop goes back, replace swaps the top one.
# ====================================================================
class SceneManager:
    """Keeps screens on a stack. The top screen is the active one."""

    def __init__(self, db):
        self.db = db
        self.user = None          # {"id": ..., "username": ...} after login
        self._stack = Stack()

    @property
    def current(self):
        return None if self._stack.is_empty() else self._stack.peek()

    # Open a new screen on top; the old one keeps its state.
    def push(self, scene):
        self._stack.push(scene)

    # Close the top screen and resume the one below it.
    def pop(self):
        if not self._stack.is_empty():
            self._stack.pop().on_exit()
            if not self._stack.is_empty():
                self._stack.peek().on_resume()

    # Swap the top screen (used when moving to the next level).
    def replace(self, scene):
        # Replace the top scene without resuming the one underneath -- the
        # incoming scene is responsible for its own music/state. Calling
        # on_resume() here would blast the underlying scene's menu music over
        # the level music the new scene just started.
        if not self._stack.is_empty():
            self._stack.pop().on_exit()
        self.push(scene)

    # Close everything - called on exit.
    def clear(self):
        while not self._stack.is_empty():
            self.pop()

    # The main loop runs until the stack is empty.
    def is_empty(self):
        return self._stack.is_empty()
