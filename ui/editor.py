import pygame

from game import config
from game.scene import Scene
from game.solver import find_path
from game.traps import draw_saw, draw_spikes_down, draw_spikes_up
from ui.widgets import Button, TextInput, button_row, draw_text

T = config.TILE
COLS, ROWS = config.WIDTH // T, config.HEIGHT // T
TOOLBAR_H = 60          # the top two rows are the toolbar

TOOL_KEYS = {
    pygame.K_1: "Ground",
    pygame.K_2: "Spawn",
    pygame.K_3: "Door",
    pygame.K_4: "Spike",
    pygame.K_5: "Pop-up",
    pygame.K_6: "Collapse",
    pygame.K_7: "Falling spike",
    pygame.K_8: "Saw",
    pygame.K_9: "Invert",
    pygame.K_0: "Erase",
}
BASIC_TOOLS = ["Ground", "Spawn", "Door", "Erase"]
OBSTACLES = ["Spike", "Pop-up", "Collapse", "Falling spike", "Saw", "Invert"]
CELL_TRAPS = ("spike", "falling_spike", "saw", "invert")
DEVIL = {"type": "devil", "delay": 1.2}


def blank_grid():
    grid = [["."] * COLS for _ in range(ROWS)]
    grid[ROWS - 2] = ["#"] * COLS
    grid[ROWS - 1] = ["#"] * COLS
    grid[ROWS - 3][2] = "S"
    grid[ROWS - 3][COLS - 3] = "D"
    return grid


class EditorScene(Scene):
    def __init__(self, manager, level_id=None):
        super().__init__(manager)
        self.level_id = level_id
        self.cell_traps = {}      # {(col, row): trap}  one-tile traps the editor paints
        self.other_traps = []     # level-wide traps kept as-is (door_run, devil)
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
        self.menu_open = False
        self.paint_button = None  # 1 = painting, 3 = erasing, None = mouse up
        self.path = None
        self.message = ""
        self.message_color = config.WHITE

        self.toolbar = button_row(BASIC_TOOLS + ["Obstacles", "Check", "Save", "Back"], 20,
                                  width=108, height=32, gap=8, font_size=22)
        menu_x = self.toolbar["Obstacles"].rect.centerx
        self.menu_buttons = {
            label: Button(label, (menu_x, 84 + i * 40), size=(180, 36), font_size=22)
            for i, label in enumerate(OBSTACLES + ["Devil"])
        }
        self.menu_panel = pygame.Rect(menu_x - 100, 58, 200, 292)

        cx = config.WIDTH // 2
        self.name_input = TextInput("Level name", (cx - 160, 230, 320, 42), max_len=30)
        self.name_save = Button("Save", (cx - 90, 320), size=(160, 44))
        self.name_cancel = Button("Cancel", (cx + 90, 320), size=(160, 44))

    # ---------- data ----------

    def _load_traps(self, traps):
        for t in traps:
            kind = t["type"]
            if kind == "floor_collapse":
                trigger = t.get("trigger_x", t["x"])
                for i in range(t.get("width", 1)):
                    for j in range(t.get("height", 1)):
                        x, y = t["x"] + i, t["y"] + j
                        self.cell_traps[(x, y)] = {"type": "floor_collapse", "x": x, "y": y,
                                                   "trigger_x": trigger}
            elif kind in CELL_TRAPS:
                self.cell_traps[(t["x"], t["y"])] = dict(t)
            else:
                self.other_traps.append(dict(t))

    def to_data(self):
        return {
            "name": self.name,
            "tiles": ["".join(row) for row in self.grid],
            "traps": list(self.cell_traps.values()) + self.other_traps,
        }

    def _has_devil(self):
        return any(t["type"] == "devil" for t in self.other_traps)

    def _toggle_devil(self):
        if self._has_devil():
            self.other_traps = [t for t in self.other_traps if t["type"] != "devil"]
        else:
            self.other_traps.append(dict(DEVIL))

    def _clear_char(self, ch):
        for row in self.grid:
            for c, value in enumerate(row):
                if value == ch:
                    row[c] = "."

    def _apply(self, c, r, erase=False):
        erase = erase or self.tool == "Erase"
        before = (self.grid[r][c], self.cell_traps.get((c, r)))
        self.cell_traps.pop((c, r), None)
        tool = self.tool

        if erase:
            self.grid[r][c] = "."
        elif tool == "Ground":
            self.grid[r][c] = "#"
        elif tool in ("Spawn", "Door"):
            ch = "S" if tool == "Spawn" else "D"
            self._clear_char(ch)              # only one spawn and one door
            self.grid[r][c] = ch
        elif tool == "Collapse":
            self.grid[r][c] = "#"
            self.cell_traps[(c, r)] = {"type": "floor_collapse", "x": c, "y": r, "trigger_x": c}
        else:
            self.grid[r][c] = "."             # every other obstacle sits in empty air
            if tool == "Spike":
                trap = {"type": "spike", "x": c, "y": r}
            elif tool == "Pop-up":
                trap = {"type": "spike", "x": c, "y": r, "trigger_x": max(0, c - 2)}
            elif tool == "Falling spike":
                trap = {"type": "falling_spike", "x": c, "y": r}
            elif tool == "Saw":
                trap = {"type": "saw", "x": c, "y": r, "range": 4, "speed": 120}
            else:
                trap = {"type": "invert", "x": c, "y": r}
            self.cell_traps[(c, r)] = trap

        if (self.grid[r][c], self.cell_traps.get((c, r))) != before:
            self.path = None                  # level changed, old path is invalid

    def _paint_at(self, pos):
        c, r = pos[0] // T, pos[1] // T
        if 0 <= c < COLS and TOOLBAR_H // T <= r < ROWS:
            self._apply(c, r, erase=(self.paint_button == 3))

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
            self.paint_button = None
            self.name_input.text = self.name
            self.name_input.active = True
        else:
            self._save()

    def _close_name(self):
        self.state = "edit"
        self.name_input.active = False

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

    def _toolbar_action(self, label):
        if label == "Obstacles":
            self.menu_open = not self.menu_open
            return
        self.menu_open = False
        if label in BASIC_TOOLS:
            self.tool = label
        elif label == "Check":
            self._check()
        elif label == "Save":
            self._request_save()
        elif label == "Back":
            self.manager.pop()

    # ---------- scene ----------

    def handle_event(self, event):
        key = event.key if event.type == pygame.KEYDOWN else None

        if self.state == "name":
            if self.name_save.handle_event(event) or key == pygame.K_RETURN:
                self.name = self.name_input.text.strip()
                self._close_name()
                self._save()
            elif self.name_cancel.handle_event(event) or key == pygame.K_ESCAPE:
                self._close_name()
            else:
                self.name_input.handle_event(event)
            return

        if self.menu_open:
            if key == pygame.K_ESCAPE:
                self.menu_open = False
                return
            for label, button in self.menu_buttons.items():
                if button.handle_event(event):
                    if label == "Devil":
                        self._toggle_devil()
                    else:
                        self.tool = label
                    self.menu_open = False
                    return

        for label, button in self.toolbar.items():
            if button.handle_event(event):
                self._toolbar_action(label)
                return

        if self.menu_open and event.type == pygame.MOUSEBUTTONDOWN:
            self.menu_open = False             # click outside closes the menu, paints nothing
            return

        if (event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3)
                and event.pos[1] >= TOOLBAR_H):
            self.paint_button = event.button     # painting starts only from a click inside the grid
            self._paint_at(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == self.paint_button:
            self.paint_button = None
        elif key in TOOL_KEYS:
            self.tool = TOOL_KEYS[key]
        elif key == pygame.K_v:
            self._check()
        elif key == pygame.K_s and event.mod & pygame.KMOD_CTRL:
            self._request_save()
        elif key == pygame.K_ESCAPE:
            self.manager.pop()

    def update(self, dt):
        if self.state == "edit" and self.paint_button and not self.menu_open:
            self._paint_at(pygame.mouse.get_pos())   # drag to paint

    def _draw_cell_trap(self, surface, c, r, trap):
        kind = trap["type"]
        if kind == "floor_collapse":
            pygame.draw.rect(surface, (190, 130, 30), (c * T, r * T, T, T))
            pygame.draw.line(surface, config.DARK, (c * T + 6, r * T + 6), (c * T + T - 6, r * T + T - 6), 2)
            pygame.draw.line(surface, config.DARK, (c * T + T - 6, r * T + 6), (c * T + 6, r * T + T - 6), 2)
        elif kind == "spike":
            color = config.RED if "trigger_x" in trap else config.DARK
            draw_spikes_up(surface, c, r, T * 0.6, color)
        elif kind == "falling_spike":
            draw_spikes_down(surface, c * T, r * T, config.DARK)
        elif kind == "saw":
            center = (c * T + T / 2, r * T + T / 2)
            reach = trap.get("range", 4) * T
            end = (center[0], center[1] + reach) if trap.get("axis") == "y" else (center[0] + reach, center[1])
            pygame.draw.line(surface, config.GREY, center, end, 2)
            draw_saw(surface, center, 0)
        elif kind == "invert":
            pygame.draw.rect(surface, config.PURPLE, (c * T + 3, r * T + 3, T - 6, T - 6), border_radius=4)
            draw_text(surface, "<>", 20, config.WHITE, (c * T + T // 2, r * T + T // 2))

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
            self._draw_cell_trap(surface, c, r, trap)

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

        # toolbar
        pygame.draw.rect(surface, config.DARK, (0, 0, config.WIDTH, TOOLBAR_H))
        for label, button in self.toolbar.items():
            if label in BASIC_TOOLS:
                button.draw(surface, highlight=(label == self.tool))
            elif label == "Obstacles":
                button.draw(surface, highlight=(self.menu_open or self.tool in OBSTACLES))
            else:
                button.draw(surface)

        cx = config.WIDTH // 2
        if self.message:
            draw_text(surface, self.message, 20, self.message_color, (cx, 48))
        else:
            devil = "  -  Devil ON" if self._has_devil() else ""
            draw_text(surface, f"{self.name or 'New level'}  -  Tool: {self.tool}{devil}  -  right-click erases",
                      20, config.WHITE, (cx, 48))

        # obstacle menu
        if self.menu_open:
            pygame.draw.rect(surface, config.DARK, self.menu_panel, border_radius=8)
            pygame.draw.rect(surface, config.YELLOW, self.menu_panel, width=2, border_radius=8)
            for label, button in self.menu_buttons.items():
                if label == "Devil":
                    button.label = f"Devil: {'ON' if self._has_devil() else 'OFF'}"
                    button.draw(surface)
                else:
                    button.draw(surface, highlight=True if label == self.tool else None)

        if self.state == "name":
            shade = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 170))
            surface.blit(shade, (0, 0))
            self.name_input.draw(surface)
            self.name_save.draw(surface)
            self.name_cancel.draw(surface) 