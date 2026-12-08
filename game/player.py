import pygame

from game import config

T = config.TILE


class Player:
    def __init__(self, x, y):
        # FRect = float rect (pygame-ce). Normal Rect rounds to ints and makes movement jittery.
        self.rect = pygame.FRect(x, y, config.PLAYER_W, config.PLAYER_H)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.launched = False      # flying from a trampoline: releasing jump won't cut it short
        self.spawn_timer = 0.5  # Spawn animation timer

    def queue_jump(self):
        self.jump_buffer = config.JUMP_BUFFER

    def release_jump(self):
        if self.vy < 0 and not self.launched:   # let go early = shorter jump
            self.vy *= 0.5

    def launch(self, speed):
        """Trampoline bounce."""
        self.vy = -speed
        self.on_ground = False
        self.coyote = 0.0
        self.launched = True

    def update(self, dt, level, keys, inverted=False):
        if self.spawn_timer > 0:
            self.spawn_timer -= dt
            return

        right = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        left = keys[pygame.K_LEFT] or keys[pygame.K_a]
        if inverted:
            left, right = right, left
        self.vx = (right - left) * config.MOVE_SPEED

        self.vy = min(self.vy + config.GRAVITY * dt, config.MAX_FALL)

        self.coyote = config.COYOTE_TIME if self.on_ground else max(0.0, self.coyote - dt)
        self.jump_buffer = max(0.0, self.jump_buffer - dt)
        if self.jump_buffer > 0 and self.coyote > 0:
            self.vy = -config.JUMP_SPEED
            self.jump_buffer = 0.0
            self.coyote = 0.0
            self.launched = False

        self._move_x(self.vx * dt, level)
        self._move_y(self.vy * dt, level)

        self.rect.left = max(self.rect.left, 0)
        self.rect.right = min(self.rect.right, config.WIDTH)

    def _move_x(self, dx, level):
        self.rect.x += dx
        for c, r in level.cells_touching(self.rect):
            if level.is_solid(c, r):
                if dx > 0:
                    self.rect.right = c * T
                elif dx < 0:
                    self.rect.left = (c + 1) * T
                self.vx = 0
        for block in level.blockers:             # moving walls are solid too
            if self.rect.colliderect(block):
                if dx > 0:
                    self.rect.right = block.left
                elif dx < 0:
                    self.rect.left = block.right
                self.vx = 0

    def _land(self):
        self.on_ground = True
        self.launched = False

    def _move_y(self, dy, level):
        self.rect.y += dy
        self.on_ground = False
        for c, r in level.cells_touching(self.rect):
            if level.is_solid(c, r):
                if dy > 0:               # landed
                    self.rect.bottom = r * T
                    self._land()
                elif dy < 0:             # hit ceiling
                    self.rect.top = (r + 1) * T
                self.vy = 0
        for block in level.blockers:
            if self.rect.colliderect(block):
                if dy > 0:
                    self.rect.bottom = block.top
                    self._land()
                elif dy < 0:
                    self.rect.top = block.bottom
                self.vy = 0

    def draw(self, surface):
        if self.spawn_timer > 0:
            scale = 1 - (self.spawn_timer * 2)
            w = config.PLAYER_W * scale
            h = config.PLAYER_H * scale
            scaled_rect = pygame.FRect(
                self.rect.centerx - w / 2,
                self.rect.centery - h / 2,
                w, h
            )
            pygame.draw.rect(surface, config.DARK, scaled_rect)
        else:
            pygame.draw.rect(surface, config.DARK, self.rect)