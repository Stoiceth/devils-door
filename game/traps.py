import math

import pygame

from dsa.linked_queue import Queue
from dsa.sorting import merge_sort
from game import config

T = config.TILE


# ---------- shared drawing helpers (the editor uses these too) ----------

def draw_spikes_up(surface, c, r, height, color):
    base = (r + 1) * T
    for i in range(3):
        left = c * T + i * T / 3
        pygame.draw.polygon(surface, color,
                            [(left, base), (left + T / 6, base - height), (left + T / 3, base)])


def draw_spikes_down(surface, x, top, color):
    """Spikes hanging from a ceiling. x = left edge, top = y of the spike base (pixels)."""
    for i in range(3):
        left = x + i * T / 3
        pygame.draw.polygon(surface, color,
                            [(left, top), (left + T / 6, top + T * 0.6), (left + T / 3, top)])


def draw_saw(surface, center, angle):
    cx, cy = center
    radius = T * 0.45
    points = []
    for i in range(16):                       # 8 teeth: alternate outer and inner points
        a = angle + i * math.pi / 8
        rr = radius if i % 2 == 0 else radius * 0.72
        points.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    pygame.draw.polygon(surface, (170, 170, 180), points)
    pygame.draw.circle(surface, config.DARK, (int(cx), int(cy)), int(radius * 0.25))


def circle_hits_rect(center, radius, rect):
    """True if a circle overlaps a rectangle (closest-point test)."""
    nearest_x = max(rect.left, min(center[0], rect.right))
    nearest_y = max(rect.top, min(center[1], rect.bottom))
    return (center[0] - nearest_x) ** 2 + (center[1] - nearest_y) ** 2 < radius ** 2


# ---------- traps ----------

class Trap:
    """Base trap. trigger_x = column the player must pass. None = active from the start."""

    def __init__(self, data):
        self.x = data.get("x", 0)
        self.y = data.get("y", 0)
        self.trigger_x = data.get("trigger_x")
        self.active = self.trigger_x is None

    def activate(self, level):
        self.active = True

    def update(self, dt, level, player_rect):
        pass

    def kills(self, rect):
        return False

    def draw(self, surface):
        pass


class Spike(Trap):
    """Visible spike, or a hidden one that pops up if it has a trigger_x."""
    RISE_TIME = 0.08

    def __init__(self, data):
        super().__init__(data)
        self.progress = 1.0 if self.active else 0.0

    def update(self, dt, level, player_rect):
        if self.active and self.progress < 1.0:
            self.progress = min(1.0, self.progress + dt / self.RISE_TIME)

    def hitbox(self):
        h = T * 0.6 * self.progress
        return pygame.FRect(self.x * T + 4, (self.y + 1) * T - h, T - 8, h)

    def kills(self, rect):
        return self.progress >= 0.5 and rect.colliderect(self.hitbox())

    def draw(self, surface):
        if self.progress > 0:
            draw_spikes_up(surface, self.x, self.y, T * 0.6 * self.progress, config.DARK)


class FallingSpike(Trap):
    """Hangs from a ceiling. Drops when the player reaches trigger_x
    (default: one column before the spike)."""
    START_SPEED = 300
    GRAVITY = 2500

    def __init__(self, data):
        super().__init__(data)
        if self.trigger_x is None:
            self.trigger_x = max(0, self.x - 1)
        self.active = False
        self.top = self.y * T          # y of the spike base, in pixels
        self.vy = 0.0
        self.gone = False

    def activate(self, level):
        super().activate(level)
        self.vy = self.START_SPEED

    def update(self, dt, level, player_rect):
        if not self.active or self.gone:
            return
        self.vy += self.GRAVITY * dt
        self.top += self.vy * dt
        tip_row = int((self.top + T * 0.6) // T)
        if level.is_solid(self.x, tip_row) or self.top > config.HEIGHT:
            self.gone = True             # shatters on the floor

    def hitbox(self):
        return pygame.FRect(self.x * T + 4, self.top, T - 8, T * 0.6)

    def kills(self, rect):
        return not self.gone and rect.colliderect(self.hitbox())

    def draw(self, surface):
        if not self.gone:
            draw_spikes_down(surface, self.x * T, self.top, config.DARK)


class Saw(Trap):
    """Spinning blade patrolling back and forth. axis 'x' or 'y', range in tiles."""
    RADIUS = T * 0.45

    def __init__(self, data):
        super().__init__(data)
        self.range = data.get("range", 4) * T
        self.speed = data.get("speed", 120)
        self.axis = data.get("axis", "x")
        self.travel = 0.0
        self.angle = 0.0

    def update(self, dt, level, player_rect):
        self.angle += dt * 12
        if self.active:
            self.travel += self.speed * dt

    def center(self):
        offset = 0.0
        if self.range:
            offset = self.travel % (2 * self.range)     # go out, then come back
            if offset > self.range:
                offset = 2 * self.range - offset
        x = self.x * T + T / 2
        y = self.y * T + T / 2
        return (x + offset, y) if self.axis == "x" else (x, y + offset)

    def kills(self, rect):
        return circle_hits_rect(self.center(), self.RADIUS * 0.85, rect)

    def draw(self, surface):
        draw_saw(surface, self.center(), self.angle)


class InvertControls(Trap):
    """Invisible. Passing its column swaps left and right. Two of them swap back."""

    def __init__(self, data):
        super().__init__(data)
        if self.trigger_x is None:
            self.trigger_x = self.x
        self.active = False


class Devil(Trap):
    """Follows the player's exact trail, `delay` seconds behind.
    Every frame the player's position is enqueued; the devil dequeues the positions
    older than the delay. It walks where you walked, so it can never get stuck."""
    SIZE = 26

    def __init__(self, data):
        super().__init__(data)
        self.delay = data.get("delay", 1.2)
        self.clock = 0.0
        self.trail = Queue()
        self.pos = None

    def update(self, dt, level, player_rect):
        self.clock += dt
        self.trail.enqueue((self.clock, player_rect.centerx, player_rect.centery))
        while not self.trail.is_empty() and self.trail.peek()[0] <= self.clock - self.delay:
            _, x, y = self.trail.dequeue()
            self.pos = (x, y)

    def hitbox(self):
        x, y = self.pos
        s = self.SIZE * 0.8
        return pygame.FRect(x - s / 2, y - s / 2, s, s)

    def kills(self, rect):
        return self.pos is not None and rect.colliderect(self.hitbox())

    def draw(self, surface):
        if self.pos is None:
            return
        red = (200, 20, 20)
        body = pygame.Rect(0, 0, self.SIZE, self.SIZE)
        body.center = (int(self.pos[0]), int(self.pos[1]))
        pygame.draw.rect(surface, red, body, border_radius=6)
        pygame.draw.polygon(surface, red, [(body.left, body.top + 4), (body.left - 4, body.top - 10),
                                           (body.left + 8, body.top)])
        pygame.draw.polygon(surface, red, [(body.right, body.top + 4), (body.right + 4, body.top - 10),
                                           (body.right - 8, body.top)])
        for dx in (-6, 6):
            pygame.draw.circle(surface, config.WHITE, (body.centerx + dx, body.centery - 3), 4)
            pygame.draw.circle(surface, config.DARK, (body.centerx + dx, body.centery - 3), 2)


class FloorCollapse(Trap):
    FALL_SPEED = 600

    def __init__(self, data):
        super().__init__(data)
        width = data.get("width", 1)
        height = data.get("height", 1)
        self.cells = [(self.x + i, self.y + j) for i in range(width) for j in range(height)]
        self.offset = 0.0

    def activate(self, level):
        super().activate(level)
        for cell in self.cells:
            level.solid.discard(cell)

    def update(self, dt, level, player_rect):
        if self.active and self.offset < config.HEIGHT:
            self.offset += self.FALL_SPEED * dt

    def draw(self, surface):
        if not self.active or self.offset >= config.HEIGHT:
            return
        for c, r in self.cells:
            pygame.draw.rect(surface, config.YELLOW, (c * T, r * T + self.offset, T, T))


class DoorRun(Trap):
    SPEED = 900

    def __init__(self, data):
        super().__init__(data)
        self.target_x = data["to_x"] * T + 5

    def update(self, dt, level, player_rect):
        if not self.active:
            return
        step = self.SPEED * dt
        if level.door_x < self.target_x:
            level.door_x = min(self.target_x, level.door_x + step)
        else:
            level.door_x = max(self.target_x, level.door_x - step)


TRAP_TYPES = {
    "spike": Spike,
    "falling_spike": FallingSpike,
    "saw": Saw,
    "invert": InvertControls,
    "devil": Devil,
    "floor_collapse": FloorCollapse,
    "door_run": DoorRun,
}


def make_trap(data):
    cls = TRAP_TYPES.get(data["type"])
    if cls is None:
        raise ValueError(f"Unknown trap type: {data['type']}")
    return cls(data)


class TrapSystem:
    def __init__(self, level, trap_data):
        self.level = level
        self.trap_data = trap_data
        self.reset()

    def reset(self):
        """Fresh traps and an untouched level. Called on every death."""
        self.level.reset()
        self.traps = [make_trap(d) for d in self.trap_data]
        waiting = [t for t in self.traps if not t.active]
        self.pending = Queue(merge_sort(waiting, key=lambda t: t.trigger_x))

    def update(self, dt, player_rect):
        # Only the front of the queue can be next, so this is O(1) per frame
        while not self.pending.is_empty() and player_rect.centerx >= self.pending.peek().trigger_x * T:
            self.pending.dequeue().activate(self.level)
        for trap in self.traps:
            trap.update(dt, self.level, player_rect)

    @property
    def inverted(self):
        """An odd number of triggered invert zones means left and right are swapped."""
        flips = sum(1 for t in self.traps if isinstance(t, InvertControls) and t.active)
        return flips % 2 == 1

    def kills(self, rect):
        return any(trap.kills(rect) for trap in self.traps)

    def killer(self, rect):
        """Name of the trap touching the player, or None. Saved as the death cause."""
        for trap in self.traps:
            if trap.kills(rect):
                return type(trap).__name__.lower()
        return None

    def draw(self, surface):
        for trap in self.traps:
            trap.draw(surface)