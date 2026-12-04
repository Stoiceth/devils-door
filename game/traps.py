import pygame

from dsa.linked_queue import Queue
from dsa.sorting import merge_sort
from game import config

T = config.TILE


class Trap:
    """Base trap. trigger_x = column the player must pass. None = active from the start."""

    def __init__(self, data):
        self.x = data.get("x", 0)
        self.y = data.get("y", 0)
        self.trigger_x = data.get("trigger_x")
        self.active = self.trigger_x is None

    def activate(self, level):
        self.active = True

    def update(self, dt, level):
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

    def update(self, dt, level):
        if self.active and self.progress < 1.0:
            self.progress = min(1.0, self.progress + dt / self.RISE_TIME)

    def hitbox(self):
        h = T * 0.6 * self.progress
        return pygame.FRect(self.x * T + 4, (self.y + 1) * T - h, T - 8, h)

    def kills(self, rect):
        return self.progress >= 0.5 and rect.colliderect(self.hitbox())

    def draw(self, surface):
        if self.progress <= 0:
            return
        base = (self.y + 1) * T
        h = T * 0.6 * self.progress
        for i in range(3):
            left = self.x * T + i * T / 3
            pygame.draw.polygon(surface, config.DARK,
                                [(left, base), (left + T / 6, base - h), (left + T / 3, base)])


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

    def update(self, dt, level):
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

    def update(self, dt, level):
        if not self.active:
            return
        step = self.SPEED * dt
        if level.door_x < self.target_x:
            level.door_x = min(self.target_x, level.door_x + step)
        else:
            level.door_x = max(self.target_x, level.door_x - step)


TRAP_TYPES = {
    "spike": Spike,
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
            trap.update(dt, self.level)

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