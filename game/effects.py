import math
import random

import pygame

from game import config


# Short red particle burst at the death position; the level respawns
# when the effect finishes.
class DeathBurst:
    """Death effect: the player shatters into falling particles, with a red flash."""
    DURATION = 0.7
    FLASH = 0.25
    GRAVITY = 1400
    COLORS = (config.DARK, config.DARK, (200, 20, 20))

    def __init__(self, x, y, count=40):
        self.time = 0.0
        self.particles = []
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(120, 480)
            self.particles.append([x, y, math.cos(angle) * speed, math.sin(angle) * speed - 200,
                                   random.randint(3, 7), random.choice(self.COLORS)])

    @property
    def done(self):
        return self.time >= self.DURATION

    def flash(self):
        """1.0 right after death, fading to 0."""
        return max(0.0, 1 - self.time / self.FLASH)

    def update(self, dt):
        self.time += dt
        for p in self.particles:
            p[3] += self.GRAVITY * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt

    def draw(self, surface):
        shrink = max(0.0, 1 - self.time / self.DURATION)
        for x, y, _, _, size, color in self.particles:
            s = max(1, round(size * shrink))
            pygame.draw.rect(surface, color, (x - s / 2, y - s / 2, s, s))


# Celebration particles shown when a level is cleared.
class ConfettiBurst:
    DURATION = 2.0
    COLORS = (config.YELLOW, config.RED, (100, 200, 255), (100, 255, 100))

    def __init__(self, x, y, count=100):
        self.time = 0.0
        self.particles = []
        for _ in range(count):
            angle = random.uniform(-math.pi / 2 - 0.5, -math.pi / 2 + 0.5)
            speed = random.uniform(200, 600)
            self.particles.append([x, y, math.cos(angle) * speed, math.sin(angle) * speed,
                                   random.randint(4, 8), random.choice(self.COLORS)])

    @property
    def done(self):
        return self.time >= self.DURATION

    def update(self, dt):
        self.time += dt
        for p in self.particles:
            p[3] += 800 * dt  # gravity
            p[0] += p[2] * dt
            p[1] += p[3] * dt

    def draw(self, surface):
        for x, y, _, _, size, color in self.particles:
            pygame.draw.rect(surface, color, (x, y, size, size))
