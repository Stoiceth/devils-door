import pygame
from dsa.stack import Stack
from game import config


class Scene:
    """Base class for every screen. Subclasses override what they need."""

    def __init__(self, manager):
        self.manager = manager

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surface):
        pass

    def on_exit(self):
        """Called when this scene is removed from the stack."""
        pass

    def on_resume(self):
        """Called when this scene becomes the top scene again."""
        pass


class LoadingScene(Scene):
    def __init__(self, manager, task_fn, next_scene_factory, style="startup"):
        super().__init__(manager)
        self.task_fn = task_fn
        self.next_scene_factory = next_scene_factory
        self.style = style
        self.task_done = False
        self.elapsed = 0
        # 2s chase + 1s caught + 0.5s zoom = 3.5s total
        self.min_time = 3.5 if style == "startup" else 1.0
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

        self.player_rect = pygame.FRect(self.cx - 200, 450, 30, 30)
        self.demon_rect = pygame.FRect(self.cx - 300, 440, 40, 40)
        self.phase = "chase" # "chase", "caught", "zoom"
        self.zoom_scale = 1.0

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
            if self.elapsed < 2.0:
                self.phase = "chase"
                self.player_rect.x += 150 * dt
                self.demon_rect.x += 155 * dt
            elif self.elapsed < 3.0:
                self.phase = "caught"
                self.demon_rect.center = self.player_rect.center
            else:
                self.phase = "zoom"
                # Zoom-in: 3.0s to 3.5s (0.5s)
                zoom_progress = min(1.0, (self.elapsed - 3.0) / 0.5)
                self.zoom_scale = 1.0 + zoom_progress * 40.0

        if self.task_done and self.elapsed >= self.min_time:
            self.manager.replace(self.next_scene_factory(self.manager))

    def draw(self, surface):
        if self.style == "startup":
            surface.fill(config.BG)
            if self.phase == "chase" or self.phase == "caught":
                draw_text_centered(surface, "DEVIL'S DOOR", self.font_title, config.WHITE, (self.cx, 150))
                pygame.draw.rect(surface, config.YELLOW, self.player_rect)
                pygame.draw.rect(surface, config.DARK, self.demon_rect)
                if self.phase == "caught":
                    draw_text_centered(surface, "CAUGHT!", self.font_loading, config.RED, (self.cx, 250))
                # Progress Bar
                pygame.draw.rect(surface, config.DARK, (self.cx - 280, 480, 560, 20))
                pygame.draw.rect(surface, config.YELLOW, (self.cx - 280, 480, min(560, (self.elapsed / 2.0) * 560), 20))
            else: # Zoom phase
                z_w = int(60 * self.zoom_scale)
                z_h = int(60 * self.zoom_scale)
                zoom_rect = pygame.Rect(0, 0, z_w, z_h)
                zoom_rect.center = (self.cx, self.cy)
                pygame.draw.rect(surface, config.DARK, zoom_rect)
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



class SceneManager:
    """Keeps screens on a stack. The top screen is the active one."""

    def __init__(self, db):
        self.db = db
        self.user = None          # {"id": ..., "username": ...} after login
        self._stack = Stack()

    @property
    def current(self):
        return None if self._stack.is_empty() else self._stack.peek()

    def push(self, scene):
        self._stack.push(scene)

    def pop(self):
        if not self._stack.is_empty():
            self._stack.pop().on_exit()
            if not self._stack.is_empty():
                self._stack.peek().on_resume()

    def replace(self, scene):
        self.pop()
        self.push(scene)

    def clear(self):
        while not self._stack.is_empty():
            self.pop()

    def is_empty(self):
        return self._stack.is_empty()
