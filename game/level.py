import pygame

from game import config

T = config.TILE


# ====================================================================
# Level - the playable grid built from stored tile strings
# Knows solid cells, the spawn, the door, and how to draw itself.
# ====================================================================
class Level:
    """Turns level data (tile strings) into something the game can use."""

    # Read the tile rows once: '#' ground, 'S' spawn, 'D' exit door.
    def __init__(self, data):
        self.name = data["name"]
        self.tiles = data["tiles"]
        self.rows = len(self.tiles)
        self.cols = len(self.tiles[0])
        self.base_solid = set()     # original tiles, never changed
        self.spawn = None
        self.door = None

        for r, row in enumerate(self.tiles):
            if len(row) != self.cols:
                raise ValueError(f"Row {r} has {len(row)} tiles, expected {self.cols}")
            for c, ch in enumerate(row):
                # Solid tile - kept in base_solid, which traps never modify.
                if ch == "#":
                    self.base_solid.add((c, r))
                # Remember where the player starts.
                elif ch == "S":
                    self.spawn = (c, r)
                # Remember where the exit door is.
                elif ch == "D":
                    self.door = (c, r)

        # A level without a spawn or a door can never be played.
        if self.spawn is None or self.door is None:
            raise ValueError(f"Level '{self.name}' needs one S and one D")
        self.reset()
        self.blockers = []                  # moving walls add their rects here

    # Called on every death: undo whatever traps changed during that life.
    def reset(self):
        # Work on a copy, because collapsing floors really delete cells.
        self.solid = set(self.base_solid)   # working copy: traps can remove tiles
        # Door x is stored separately because a door-run trap can slide it.
        self.door_x = self.door[0] * T + 5  # traps can move the door

    # True if the cell blocks movement - every collision check asks this.
    def is_solid(self, c, r):
        return (c, r) in self.solid

    # Which grid cells a rectangle overlaps - corners included, not just
    # the center point.
    def cells_touching(self, rect):
        """Grid cells the rect overlaps. Usually 2 to 6 cells."""
        eps = 1e-6
        left = int(rect.left // T)
        right = int((rect.right - eps) // T)
        top = int(rect.top // T)
        bottom = int((rect.bottom - eps) // T)
        return [(c, r) for r in range(top, bottom + 1) for c in range(left, right + 1)]

    # Pixel position for a new player: centered in the spawn cell,
    # standing on the floor of that cell.
    def spawn_pos(self):
        c, r = self.spawn
        x = c * T + (T - config.PLAYER_W) / 2
        y = (r + 1) * T - config.PLAYER_H
        return x, y

    # Collision rectangle of the exit door.
    def door_rect(self):
        return pygame.FRect(self.door_x, self.door[1] * T, T - 10, T)

    # Draw the ground tiles and the door.
    def draw(self, surface):
        surface.fill(config.BG)
        for c, r in self.solid:
            pygame.draw.rect(surface, config.YELLOW, (c * T, r * T, T, T))
        pygame.draw.rect(surface, config.WHITE, self.door_rect(), border_radius=4)
