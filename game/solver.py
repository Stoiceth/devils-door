from dsa.bfs import bfs

MAX_JUMP_UP = 3        # physics allows ~3.5 tiles
SPRING_JUMP_UP = 8     # a trampoline launches ~9 tiles
MAX_JUMP_ACROSS = 4
MAX_DROP = 6


class Reachability:
    """Turns a level into a graph.
    Node = a cell the player can stand in. Edge = one walk, fall or jump.
    Worst case assumed: every trap fires. Timing hazards (saws, cannons,
    moving walls, the devil) are ignored: BFS checks the shape, not timing."""

    def __init__(self, data):
        tiles = data["tiles"]
        self.rows, self.cols = len(tiles), len(tiles[0])
        self.solid, self.deadly, self.springs = set(), set(), set()
        self.start = self.goal = None
        for r, row in enumerate(tiles):
            for c, ch in enumerate(row):
                if ch == "#":
                    self.solid.add((c, r))
                elif ch == "S":
                    self.start = (c, r)
                elif ch == "D":
                    self.goal = (c, r)

        for trap in data.get("traps", []):
            kind = trap["type"]
            if kind == "spike":
                self.deadly.add((trap["x"], trap["y"]))
            elif kind == "trampoline":
                self.springs.add((trap["x"], trap["y"]))
            elif kind == "floor_collapse":
                for i in range(trap.get("width", 1)):
                    for j in range(trap.get("height", 1)):
                        self.solid.discard((trap["x"] + i, trap["y"] + j))
            elif kind == "door_run" and self.goal:
                self.goal = (trap["to_x"], self.goal[1])

    def free(self, c, r):
        return 0 <= c < self.cols and r < self.rows and (c, r) not in self.solid

    def standable(self, c, r):
        return self.free(c, r) and (c, r) not in self.deadly and (c, r + 1) in self.solid

    def land(self, c, r):
        """Fall straight down from (c, r). Returns the landing cell, or None (pit or spike)."""
        while r < self.rows:
            if not self.free(c, r) or (c, r) in self.deadly:
                return None
            if (c, r + 1) in self.solid:
                return (c, r)
            r += 1
        return None

    def neighbors(self, node):
        c, r = node
        result = []
        for dc in (-1, 1):                       # walk (and fall off ledges)
            spot = self.land(c + dc, r)
            if spot:
                result.append(spot)

        max_up = SPRING_JUMP_UP if node in self.springs else MAX_JUMP_UP
        headroom = 0                             # can't jump through a ceiling
        while headroom < max_up and self.free(c, r - headroom - 1):
            headroom += 1

        for dy in range(-MAX_DROP, headroom + 1):          # dy > 0 = higher
            for dc in range(-MAX_JUMP_ACROSS, MAX_JUMP_ACROSS + 1):
                if dc != 0 and self.standable(c + dc, r - dy):
                    result.append((c + dc, r - dy))
        return result


def find_path(data):
    """BFS from spawn to door. Returns the list of cells, or None if not beatable."""
    try:
        graph = Reachability(data)
    except (KeyError, IndexError):
        return None
    if graph.start is None or graph.goal is None:
        return None
    if not graph.standable(*graph.start) or not graph.standable(*graph.goal):
        return None
    return bfs(graph.start, graph.goal, graph.neighbors)