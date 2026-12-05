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

    def queue_jump(self):
        self.jump_buffer = config.JUMP_BUFFER

    def release_jump(self):
        if self.vy < 0:          # let go early = shorter jump
            self.vy *= 0.5

    def update(self, dt, level, keys, inverted=False):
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

    def _move_y(self, dy, level):
        self.rect.y += dy
        self.on_ground = False
        for c, r in level.cells_touching(self.rect):
            if level.is_solid(c, r):
                if dy > 0:               # landed
                    self.rect.bottom = r * T
                    self.on_ground = True
                elif dy < 0:             # hit ceiling
                    self.rect.top = (r + 1) * T
                self.vy = 0

    def draw(self, surface):
        pygame.draw.rect(surface, config.DARK, self.rect)