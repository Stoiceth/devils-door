import pygame

from game import config
from game.scene import Scene
from game.solver import find_path
from ui.widgets import TextInput, draw_text

T = config.TILE
COLS, ROWS = config.WIDTH // T, config.HEIGHT // T

TOOLS = {
    pygame.K_1: "Ground",
    pygame.K_2: "Spawn",
    pygame.K_3: "Door",
    pygame.K_4: "Spike",
    pygame.K_5: "Pop-up spike",
    pygame.K_6: "Collapse floor",
}


def blank_grid():
    grid = [["."] * COLS for _ in range(ROWS)]
    grid[ROWS - 2] = ["#"] * COLS
    grid[ROWS - 1] = ["#"] * COLS
    grid[ROWS - 3][2] = "S"
    grid[ROWS - 3][COLS - 3] = "D"
    return grid


def draw_spikes(surface, c, r, color):
    base = (r + 1) * T
    for i in range(3):
        left = c * T + i * T / 3
        pygame.draw.polygon(surface, color,
                            [(left, base), (left + T / 6, base - T * 0.6), (left + T / 3, base)])


class EditorScene(Scene):
    def __init__(self, manager, level_id=None):
        super().__init__(manager)
        self.level_id = level_id
        self.cell_traps = {}      # {(col, row): trap}  one-tile traps the editor paints
        self.other_traps = []     # traps kept as-is (door_run)
        if level_id is None:
            self.name = ""
            self.grid = blank_grid()
        else:
            data = manager.db.get_level(level_id)
            self.name = data["name"]
            self.grid = [list(row) for row in data["tiles"]]
            self._load_traps(data["traps"])

        self.tool = "Ground"
        self.state = "edit"       # "edit" | "name"
        self.path = None
        self.message = ""
        self.message_color = config.WHITE
        self.name_input = TextInput("Level name", (config.WIDTH // 2 - 160, 250, 320, 42), max_len=30)

    # ---------- data ----------

    def _load_traps(self, traps):
        for t in traps:
            if t["type"] == "spike":
                self.cell_traps[(t["x"], t["y"])] = dict(t)
            elif t["type"] == "floor_collapse":
                trigger = t.get("trigger_x", t["x"])
                for i in range(t.get("width", 1)):
                    for j in range(t.get("height", 1)):
                        x, y = t["x"] + i, t["y"] + j
                        self.cell_traps[(x, y)] = {"type": "floor_collapse", "x": x, "y": y,
                                                   "trigger_x": trigger}
            else:
                self.other_traps.append(dict(t))

    def to_data(self):
        return {
            "name": self.name,
            "tiles": ["".join(row) for row in self.grid],
            "traps": list(self.cell_traps.values()) + self.other_traps,
        }

    def _clear_char(self, ch):
        for row in self.grid:
            for c, value in enumerate(row):
                if value == ch:
                    row[c] = "."

    def _apply(self, c, r, erase=False):
        before = (self.grid[r][c], self.cell_traps.get((c, r)))
        self.cell_traps.pop((c, r), None)
        if erase:
            self.grid[r][c] = "."
        elif self.tool == "Ground":
            self.grid[r][c] = "#"
        elif self.tool in ("Spawn", "Door"):
            ch = "S" if self.tool == "Spawn" else "D"
            self._clear_char(ch)              # only one spawn and one door
            self.grid[r][c] = ch
        elif self.tool == "Spike":
            self.grid[r][c] = "."
            self.cell_traps[(c, r)] = {"type": "spike", "x": c, "y": r}
        elif self.tool == "Pop-up spike":
            self.grid[r][c] = "."
            self.cell_traps[(c, r)] = {"type": "spike", "x": c, "y": r, "trigger_x": max(0, c - 2)}
        elif self.tool == "Collapse floor":
            self.grid[r][c] = "#"
            self.cell_traps[(c, r)] = {"type": "floor_collapse", "x": c, "y": r, "trigger_x": c}
        if (self.grid[r][c], self.cell_traps.get((c, r))) != before:
            self.path = None                  # level changed, old path is invalid

    # ---------- actions ----------

    def _check(self):
        self.path = find_path(self.to_data())
        if self.path:
            self.message = f"Beatable: BFS found a path in {len(self.path) - 1} moves"
            self.message_color = config.GREEN
        else:
            self.message = "Not beatable, or Spawn / Door is not standing on ground"
            self.message_color = config.RED
        return self.path is not None

    def _request_save(self):
        if not self._check():
            return
        if self.level_id is None:
            self.state = "name"
            self.name_input.text = self.name
            self.name_input.active = True
        else:
            self._save()

    def _save(self):
        db = self.manager.db
        try:
            if self.level_id is None:
                self.level_id = db.save_level(self.to_data(), author_id=self.manager.user["id"])
            else:
                db.update_level(self.level_id, self.to_data())
        except ValueError as e:
            self.message, self.message_color = str(e), config.RED
            return
        self.message, self.message_color = f"Saved '{self.name}'", config.GREEN

    # ---------- scene ----------

    def handle_event(self, event):
        if self.state == "name":
            self.name_input.handle_event(event)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    self.name = self.name_input.text.strip()
                    self.state = "edit"
                    self.name_input.active = False
                    self._save()
                elif event.key == pygame.K_ESCAPE:
                    self.state = "edit"
                    self.name_input.active = False
            return

        if event.type != pygame.KEYDOWN:
            return
        if event.key in TOOLS:
            self.tool = TOOLS[event.key]
        elif event.key == pygame.K_v:
            self._check()
        elif event.key == pygame.K_s and event.mod & pygame.KMOD_CTRL:
            self._request_save()
        elif event.key == pygame.K_ESCAPE:
            self.manager.pop()

    def update(self, dt):
        if self.state != "edit":
            return
        left, _, right = pygame.mouse.get_pressed()
        if not (left or right):
            return
        mx, my = pygame.mouse.get_pos()
        c, r = mx // T, my // T
        if 0 <= c < COLS and 0 <= r < ROWS:
            self._apply(c, r, erase=right)

    def draw(self, surface):
        surface.fill(config.BG)
        for r, row in enumerate(self.grid):
            for c, ch in enumerate(row):
                if ch == "#":
                    pygame.draw.rect(surface, config.YELLOW, (c * T, r * T, T, T))
                elif ch == "S":
                    pygame.draw.rect(surface, config.DARK, (c * T + 5, r * T + 4, T - 10, T - 4))
                elif ch == "D":
                    pygame.draw.rect(surface, config.WHITE, (c * T + 5, r * T, T - 10, T), border_radius=4)

        for (c, r), trap in self.cell_traps.items():
            if trap["type"] == "floor_collapse":
                pygame.draw.rect(surface, (190, 130, 30), (c * T, r * T, T, T))
                pygame.draw.line(surface, config.DARK, (c * T + 6, r * T + 6), (c * T + T - 6, r * T + T - 6), 2)
                pygame.draw.line(surface, config.DARK, (c * T + T - 6, r * T + 6), (c * T + 6, r * T + T - 6), 2)
            else:
                color = config.RED if "trigger_x" in trap else config.DARK
                draw_spikes(surface, c, r, color)

        grid_color = (200, 80, 45)
        for c in range(COLS + 1):
            pygame.draw.line(surface, grid_color, (c * T, 0), (c * T, config.HEIGHT))
        for r in range(ROWS + 1):
            pygame.draw.line(surface, grid_color, (0, r * T), (config.WIDTH, r * T))

        if self.path:
            points = [(c * T + T // 2, r * T + T // 2) for c, r in self.path]
            if len(points) > 1:
                pygame.draw.lines(surface, config.WHITE, False, points, 2)
            for p in points:
                pygame.draw.circle(surface, config.WHITE, p, 4)

        cx = config.WIDTH // 2
        pygame.draw.rect(surface, config.DARK, (0, 0, config.WIDTH, 58))
        draw_text(surface, f"EDITOR - {self.name or 'New level'} - Tool: {self.tool}", 26, config.WHITE, (cx, 16))
        if self.message:
            draw_text(surface, self.message, 24, self.message_color, (cx, 42))
        pygame.draw.rect(surface, config.DARK, (0, config.HEIGHT - 24, config.WIDTH, 24))
        draw_text(surface, "1 Ground 2 Spawn 3 Door 4 Spike 5 Pop-up 6 Collapse | Right-click erase | V check | Ctrl+S save | ESC",
                  20, config.WHITE, (cx, config.HEIGHT - 12))

        if self.state == "name":
            shade = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 170))
            surface.blit(shade, (0, 0))
            self.name_input.draw(surface)
            draw_text(surface, "ENTER save   |   ESC cancel", 24, config.WHITE, (cx, 320))