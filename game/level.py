import pygame

from game import config

T = config.TILE


class Level:
    """Turns level data (tile strings) into something the game can use."""

    def __init__(self, data):
        self.name = data["name"]
        self.tiles = data["tiles"]
        self.rows = len(self.tiles)
        self.cols = len(self.tiles[0])
        self.solid = set()          # {(col, row)} -> O(1) collision lookup
        self.spawn = None
        self.door = None

        for r, row in enumerate(self.tiles):
            if len(row) != self.cols:
                raise ValueError(f"Row {r} has {len(row)} tiles, expected {self.cols}")
            for c, ch in enumerate(row):
                if ch == "#":
                    self.solid.add((c, r))
                elif ch == "S":
                    self.spawn = (c, r)
                elif ch == "D":
                    self.door = (c, r)

        if self.spawn is None or self.door is None:
            raise ValueError(f"Level '{self.name}' needs one S and one D")

    def is_solid(self, c, r):
        return (c, r) in self.solid

    def cells_touching(self, rect):
        """Grid cells the rect overlaps. Usually 2 to 6 cells."""
        eps = 1e-6
        left = int(rect.left // T)
        right = int((rect.right - eps) // T)
        top = int(rect.top // T)
        bottom = int((rect.bottom - eps) // T)
        return [(c, r) for r in range(top, bottom + 1) for c in range(left, right + 1)]

    def spawn_pos(self):
        c, r = self.spawn
        x = c * T + (T - config.PLAYER_W) / 2
        y = (r + 1) * T - config.PLAYER_H
        return x, y

    def door_rect(self):
        c, r = self.door
        return pygame.FRect(c * T + 5, r * T, T - 10, T)

    def draw(self, surface):
        surface.fill(config.BG)
        for c, r in self.solid:
            pygame.draw.rect(surface, config.YELLOW, (c * T, r * T, T, T))
        pygame.draw.rect(surface, config.WHITE, self.door_rect(), border_radius=4)


# Temporary test level. In Phase 5 this comes from the database.
EMPTY = "." * 32
TEST_LEVEL = {
    "name": "Test",
    "tiles": [EMPTY] * 13 + [
        "........................###.....",
        EMPTY,
        "..S..........................D..",
        "############...#################",
        "############...#################",
    ],
}