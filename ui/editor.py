import os
import pygame

from game import config
from game.scene import Scene
from game.demon_sprites import DemonSpriteSystem
from game.solver import find_path
from game.traps import (Pusher, draw_cannon, draw_crumble, draw_saw, draw_spikes_down,
                        draw_spikes_up, draw_trampoline, trigger_center)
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
BASIC_TOOLS = ["Select", "Ground", "Spawn", "Door", "Erase"]
OBSTACLES = ["Spike", "Pop-up", "Collapse", "Falling spike", "Saw", "Invert",
             "Cannon L", "Cannon R", "Bomber", "Crumble",
             "Push wall R", "Push wall L", "Crusher", "Trampoline"]
CELL_TRAPS = ("spike", "falling_spike", "saw", "invert", "cannon", "crumble", "pusher", "trampoline")
DEVIL = {"type": "devil", "delay": 1.2}

# Values the game uses when a trap doesn't store a setting
DEFAULTS = {
    "pusher": {"w": 2, "h": 3, "dist": 8, "speed": 260, "dir": "right", "hidden": True},
    "saw": {"range": 4, "axis": "x", "speed": 120},
    "cannon": {"dir": "left", "interval": 1.6, "angle": 0},
}

# Settings panel. Numbers: (label, key, step, min, max). Choices: (label, key, options)
RADIUS = ("Radius", "radius", 0.5, 0.5, 15)
TRIGGER = ("Trigger col", "trigger_x", 1, 0, COLS - 1)
TRIGGER_DIR = ("Trigger dir", "trigger_dir", ("both", "left_to_right", "right_to_left"))
ANGLE = ("Angle", "angle", 90, 0, 270)  # degrees: 0, 90, 180, 270
FIELDS = {
    "pusher": [("Width", "w", 1, 1, 12), ("Height", "h", 1, 1, 12), ("Distance", "dist", 1, 1, 30),
               ("Speed", "speed", 40, 40, 900), ("Direction", "dir", ("right", "left", "down", "up")),
               ("Hidden", "hidden", (True, False)), TRIGGER, TRIGGER_DIR, RADIUS],
    "spike": [TRIGGER, TRIGGER_DIR, RADIUS, ANGLE],
    "falling_spike": [TRIGGER, TRIGGER_DIR, RADIUS, ANGLE],
    "floor_collapse": [TRIGGER, TRIGGER_DIR, RADIUS],
    "invert": [TRIGGER, TRIGGER_DIR, RADIUS],
    "saw": [("Range", "range", 1, 0, 15), ("Axis", "axis", ("x", "y")), ("Speed", "speed", 30, 30, 450), ANGLE],
    "cannon": [("Direction", "dir", ("left", "right", "down", "up")), ("Interval", "interval", 0.2, 0.4, 5.0), ANGLE],
}


# Settings helpers: read a trap value with a default fallback.
def get_setting(trap, key):
    return trap.get(key, DEFAULTS.get(trap["type"], {}).get(key))


# Which parameters the settings panel offers for this trap type.
def fields_for(trap):
    if trap["type"] == "spike" and "trigger_x" not in trap:
        return []                     # a plain spike has nothing to adjust
    return FIELDS.get(trap["type"], [])


# Format a value for the settings panel.
def show_value(value):
    if isinstance(value, bool):
        return "yes" if value else "no"
    if value is None:
        return "off"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


# Keep a pusher's trigger position aligned after it moves.
def layout_pusher(t):
    """Keep a moving block attached to the cell that was clicked when its size changes."""
    ax, ay = t["ax"], t["ay"]
    w, h = get_setting(t, "w"), get_setting(t, "h")
    if get_setting(t, "dir") == "down":
        t["x"], t["y"] = max(0, ax - w // 2), ay            # hangs from the clicked cell
    else:
        t["x"], t["y"] = ax, max(0, ay - h + 1)             # stands on the clicked cell


def _wall(c, r, direction, trigger, radius):
    t = {"type": "pusher", "w": 2, "h": 3, "dist": 8, "speed": 260, "dir": direction,
         "hidden": True, "trigger_x": max(0, trigger), "radius": radius, "ax": c, "ay": r}
    layout_pusher(t)
    return t


def _crusher(c, r):
    t = {"type": "pusher", "w": 3, "h": 2, "dist": 14, "speed": 500, "dir": "down",
         "hidden": False, "trigger_x": max(0, c - 2), "radius": 5, "ax": c, "ay": r}
    layout_pusher(t)
    return t


PUSHERS = {
    "Push wall R": lambda c, r: _wall(c, r, "right", c + 3, 6),   # appears behind you, chases you
    "Push wall L": lambda c, r: _wall(c, r, "left", c - 5, 7),    # appears ahead, slides at you
    "Crusher": _crusher,
}


# A new level: empty cells with a border of ground.
def blank_grid():
    grid = [["."] * COLS for _ in range(ROWS)]
    grid[ROWS - 2] = ["#"] * COLS
    grid[ROWS - 1] = ["#"] * COLS
    grid[ROWS - 3][2] = "S"
    grid[ROWS - 3][COLS - 3] = "D"
    return grid
# Copy a trap with a new position (used while dragging).
def moved_copy(trap, key, c, r):
    """A copy of the trap relocated to cell (c, r). The trigger column keeps its distance."""
    t = dict(trap)
    if t.get("trigger_x") is not None:
        t["trigger_x"] = max(0, min(COLS - 1, t["trigger_x"] + (c - key[0])))
    t["x"], t["y"] = c, r
    if t["type"] == "pusher":
        t["ax"], t["ay"] = c, r
        layout_pusher(t)
    return t


SOLID_TRAPS = ("floor_collapse", "crumble")      # these are ground tiles, so they carry their tile with them

# ====================================================================
# Editor - build and edit custom levels
# Paint the grid, place traps and the Devil, tune settings, check, then save.
# ====================================================================
class EditorScene(Scene):
    # Start a new level, or load an existing one by id.
    def __init__(self, manager, level_id=None):
        super().__init__(manager)
        self.level_id = level_id
        self.cell_traps = {}      # {(col, row): trap}  traps placed by clicking a cell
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
        self.dragging_devil = False
        self.path = None
        self.message = ""
        self.message_color = config.WHITE
        self.selected = None      # cell key of the trap being customized
        self.carry = None         # the block currently picked up by a double-click
        self._last_click = (0, None)
        # undo/redo
        self._history = []        # snapshots of (grid, cell_traps, other_traps)
        self._hist_idx = -1
        self._hist_max = 50
        self.panel_fields = []
        self.panel_buttons = []
        self.close_button = Button("X", (config.WIDTH - 22, TOOLBAR_H + 22), size=(30, 26), font_size=22)

        self.toolbar = button_row(BASIC_TOOLS + ["Undo", "Redo", "Obstacles", "Check", "Save", "Back"], 20,
                                  width=80, height=32, gap=6, font_size=18)
        self._push_history()   # seed the initial state so undo/redo work from the first edit
        menu_x = self.toolbar["Obstacles"].rect.centerx
        labels = OBSTACLES + ["Devil"]
        half = (len(labels) + 1) // 2           # two columns
        self.menu_buttons = {
            label: Button(label, (menu_x - 95 + (i // half) * 190, 84 + (i % half) * 40),
                          size=(180, 36), font_size=22)
            for i, label in enumerate(labels)
        }
        self.menu_panel = pygame.Rect(menu_x - 195, 58, 390, half * 40 + 12)

        cx = config.WIDTH // 2
        self.name_input = TextInput("Level name", (cx - 160, 230, 320, 42), max_len=30)
        self.name_save = Button("Save", (cx - 90, 320), size=(160, 44))
        self.name_cancel = Button("Cancel", (cx + 90, 320), size=(160, 44))

    # ---------- data ----------

    # Split stored traps into per-cell traps and level-wide ones (door_run, devil).
    def _load_traps(self, traps):
        for t in traps:
            kind = t["type"]
            if kind == "floor_collapse":
                for i in range(t.get("width", 1)):
                    for j in range(t.get("height", 1)):
                        x, y = t["x"] + i, t["y"] + j
                        cell = {"type": "floor_collapse", "x": x, "y": y,
                                "trigger_x": t.get("trigger_x", t["x"])}
                        if "radius" in t:
                            cell["radius"] = t["radius"]
                        self.cell_traps[(x, y)] = cell
            elif kind in CELL_TRAPS:
                anchor = (t.get("ax", t["x"]), t.get("ay", t["y"]))   # the cell that was clicked
                self.cell_traps[anchor] = dict(t)
            else:
                self.other_traps.append(dict(t))

    # Package the editor content into the level format the database saves.
    def to_data(self):
        return {
            "name": self.name,
            "tiles": ["".join(row) for row in self.grid],
            "traps": list(self.cell_traps.values()) + self.other_traps,
        }

    # Devil helpers: find, toggle, place and draw the demon spawn.
    def _devil(self):
        return next((t for t in self.other_traps if t["type"] == "devil"), None)

    def _has_devil(self):
        return self._devil() is not None

    def _toggle_devil(self):
        if self._has_devil():
            self.other_traps = [t for t in self.other_traps if t["type"] != "devil"]
        else:
            devil = dict(DEVIL)
            devil["x"], devil["y"] = COLS // 2, ROWS // 2   # visible spot; drag it to move
            self.other_traps.append(devil)
        self.path = None
        self._push_history()

    def _devil_rect(self):
        """Cell rect the devil is drawn at, clamped so it is always on the canvas."""
        t = self._devil()
        if t is None:
            return None
        c = max(0, min(COLS - 1, t["x"]))
        r = max(TOOLBAR_H // T, min(ROWS - 1, t["y"]))
        return pygame.Rect(c * T, r * T, T, T)

    def _move_devil(self, pos):
        t = self._devil()
        if t is None:
            return
        t["x"] = max(0, min(COLS - 1, pos[0] // T))
        t["y"] = max(TOOLBAR_H // T, min(ROWS - 1, pos[1] // T))
        self.path = None

    def _draw_devil(self, surface):
        box = self._devil_rect()
        try:
            frames = DemonSpriteSystem.load().get("chase", [])
        except Exception:
            frames = []
        if frames:
            frame = frames[0]
            target_h = int(T * 1.4)
            aspect = frame.get_width() / frame.get_height()
            scaled = pygame.transform.scale(frame, (int(target_h * aspect), target_h))
            surface.blit(scaled, scaled.get_rect(center=box.center))
        else:
            draw_text(surface, "DEV", 16, config.RED, box.center)
        pygame.draw.rect(surface, config.YELLOW if self.dragging_devil else config.WHITE,
                         box, width=2)

    # Undo history: a snapshot of the grid, cell traps and level-wide traps.
    def _snapshot(self):
        return (
            [list(row) for row in self.grid],
            {k: dict(t) for k, t in self.cell_traps.items()},
            [dict(t) for t in self.other_traps],
        )

    # Restore a snapshot (used by both undo and redo).
    def _restore(self, snap):
        self.grid = [list(row) for row in snap[0]]
        self.cell_traps = {k: dict(t) for k, t in snap[1].items()}
        self.other_traps = [dict(t) for t in snap[2]]
        self.selected = None
        self.panel_fields = []
        self.panel_buttons = []
        self.carry = None
        self.dragging_devil = False
        self.path = None

    # Save the current state after every change.
    def _push_history(self):
        snap = self._snapshot()
        if self._hist_idx >= 0 and self._history[self._hist_idx] == snap:
            self._sync_history_buttons()
            return
        self._history = self._history[:self._hist_idx + 1]
        self._history.append(snap)
        if len(self._history) > self._hist_max:
            self._history.pop(0)
        self._hist_idx = len(self._history) - 1
        self._sync_history_buttons()

    def _sync_history_buttons(self):
        """Undo/Redo are clickable only while there is something to undo/redo."""
        toolbar = getattr(self, "toolbar", None)
        if toolbar:
            toolbar["Undo"].enabled = self._can_undo()
            toolbar["Redo"].enabled = self._can_redo()

    def _can_undo(self):
        return self._hist_idx > 0

    def _can_redo(self):
        return self._hist_idx < len(self._history) - 1

    # Undo / redo the last change.
    def undo(self):
        if not self._can_undo():
            return False
        self._hist_idx -= 1
        self._restore(self._history[self._hist_idx])
        self._sync_history_buttons()
        return True

    def redo(self):
        if not self._can_redo():
            return False
        self._hist_idx += 1
        self._restore(self._history[self._hist_idx])
        self._sync_history_buttons()
        return True

    def _clear_char(self, ch):
        for row in self.grid:
            for c, value in enumerate(row):
                if value == ch:
                    row[c] = "."

    def _trap_at(self, c, r):
        """Key of the trap covering this cell (moving blocks cover several cells), or None."""
        if (c, r) in self.cell_traps:
            return (c, r)
        for key, t in self.cell_traps.items():
            if t["type"] == "pusher":
                if t["x"] <= c < t["x"] + get_setting(t, "w") and t["y"] <= r < t["y"] + get_setting(t, "h"):
                    return key
        return None

    # Paint or erase one cell with the current tool.
    def _apply(self, c, r, erase=False):
        erase = erase or self.tool == "Erase"
        before = (self.grid[r][c], len(self.cell_traps), self.cell_traps.get((c, r)))
        tool = self.tool

        if erase:
            key = self._trap_at(c, r)
            if key is not None:
                self.cell_traps.pop(key)
            self.grid[r][c] = "."
        else:
            self.cell_traps.pop((c, r), None)
            if tool == "Ground":
                self.grid[r][c] = "#"
            elif tool in ("Spawn", "Door"):
                ch = "S" if tool == "Spawn" else "D"
                self._clear_char(ch)              # only one spawn and one door
                self.grid[r][c] = ch
            elif tool == "Collapse":
                self.grid[r][c] = "#"
                self.cell_traps[(c, r)] = {"type": "floor_collapse", "x": c, "y": r,
                                           "trigger_x": c, "radius": 2}
            elif tool == "Crumble":
                self.grid[r][c] = "#"
                self.cell_traps[(c, r)] = {"type": "crumble", "x": c, "y": r}
            elif tool in PUSHERS:
                self.cell_traps[(c, r)] = PUSHERS[tool](c, r)    # tiles underneath stay as they are
            else:
                self.grid[r][c] = "."             # every other obstacle sits in empty air
                if tool == "Spike":
                    trap = {"type": "spike", "x": c, "y": r}
                elif tool == "Pop-up":
                    trap = {"type": "spike", "x": c, "y": r, "trigger_x": max(0, c - 2), "radius": 3}
                elif tool == "Falling spike":
                    trap = {"type": "falling_spike", "x": c, "y": r, "trigger_x": max(0, c - 1), "radius": 8}
                elif tool == "Saw":
                    trap = {"type": "saw", "x": c, "y": r, "range": 4, "speed": 120}
                elif tool in ("Cannon L", "Cannon R", "Bomber"):
                    direction = {"Cannon L": "left", "Cannon R": "right", "Bomber": "down"}[tool]
                    trap = {"type": "cannon", "x": c, "y": r, "dir": direction}
                elif tool == "Trampoline":
                    trap = {"type": "trampoline", "x": c, "y": r}
                else:
                    trap = {"type": "invert", "x": c, "y": r, "trigger_x": c, "radius": 2}
                self.cell_traps[(c, r)] = trap
            if (c, r) in self.cell_traps and self.selected != (c, r):
                self._select((c, r))              # a new trap opens its settings straight away

        if self.selected is not None and self.selected not in self.cell_traps:
            self._select(None)
        if (self.grid[r][c], len(self.cell_traps), self.cell_traps.get((c, r))) != before:
            self.path = None                      # level changed, old path is invalid

    # Mouse painting: turn a screen position into grid cells.
    def _paint_at(self, pos, first_click=False):
        if self._panel_open() and self._panel_rect().collidepoint(pos):
            return
        c, r = pos[0] // T, pos[1] // T
        if not (0 <= c < COLS and TOOLBAR_H // T <= r < ROWS):
            return
        erasing = self.paint_button == 3
        if not erasing and self.tool == "Select":
            if first_click:
                self._select_or_grab(c, r)
            return
        if not first_click and not erasing and self.tool in PUSHERS:
            return                                # big blocks: one per click, not one per dragged cell
        self._apply(c, r, erase=erasing)

    # ---------- move a block (double-click) ----------

    # Click a trap: select it (settings panel) or pick it up on double-click.
    def _select_or_grab(self, c, r):
        key = self._trap_at(c, r)
        tile = (c, r) if key is None and self.grid[r][c] in ("S", "D") else None
        target = key or tile
        now = pygame.time.get_ticks()
        last_time, last_target = self._last_click
        self._last_click = (now, target)
        if target is not None and target == last_target and now - last_time < 400:
            self._last_click = (0, None)
            self._grab(key, tile)
        else:
            self._select(key)

    # Pick up a trap or tile so it can be moved elsewhere.
    def _grab(self, key, tile):
        self._select(None)
        if key is not None:
            trap = self.cell_traps.pop(key)
            if trap["type"] in SOLID_TRAPS:
                self.grid[key[1]][key[0]] = "."
            self.carry = {"trap": trap, "key": key}
        else:
            c, r = tile
            self.carry = {"ch": self.grid[r][c], "key": tile}
            self.grid[r][c] = "."
        self.paint_button = None
        self.path = None

    def _say(self, text, color):
        self.message, self.message_color = text, color

    def _carry_cancel(self):
        key = self.carry["key"]
        if "trap" in self.carry:
            self.cell_traps[key] = self.carry["trap"]
            if self.carry["trap"]["type"] in SOLID_TRAPS:
                self.grid[key[1]][key[0]] = "#"
        else:
            self.grid[key[1]][key[0]] = self.carry["ch"]
        self.carry = None

    # Drop whatever is being carried at (c, r).
    def _carry_drop(self, c, r):
        if not (0 <= c < COLS and TOOLBAR_H // T <= r < ROWS):
            return
        if self._trap_at(c, r) is not None or self.grid[r][c] in ("S", "D"):
            self._say("Something is already there", config.RED)
            return
        if "trap" in self.carry:
            trap = self.carry["trap"]
            kind = trap["type"]
            if kind in SOLID_TRAPS:
                self.grid[r][c] = "#"
            elif kind != "pusher" and self.grid[r][c] != ".":
                self._say("That obstacle can't go inside ground", config.RED)
                return
            self.cell_traps[(c, r)] = moved_copy(trap, self.carry["key"], c, r)
            self.carry = None
            self._select((c, r))
        else:
            if self.grid[r][c] != ".":
                self._say("Spawn and Door need an empty cell", config.RED)
                return
            self.grid[r][c] = self.carry["ch"]
            self.carry = None
        self.message = ""
        self.path = None
        self._push_history()

    # ---------- settings panel ----------

    # Select a trap and build its settings panel.
    def _select(self, key):
        self.selected = key if key in self.cell_traps else None
        self.panel_fields = fields_for(self.cell_traps[self.selected]) if self.selected else []
        self.panel_buttons = []
        for i, field in enumerate(self.panel_fields):
            x0 = 10 + (i % 4) * 225
            y = TOOLBAR_H + 22 + (i // 4) * 34
            for label, step, dx in (("-", -1, 165), ("+", 1, 200)):
                button = Button(label, (x0 + dx, y), size=(30, 26), font_size=24)
                self.panel_buttons.append((button, field, step))

    def _panel_open(self):
        return bool(self.panel_fields) and not self.menu_open

    def _panel_rect(self):
        rows = (len(self.panel_fields) + 3) // 4
        return pygame.Rect(0, TOOLBAR_H, config.WIDTH, rows * 34 + 12)

    # Change one parameter of the selected trap (+/- buttons).
    def _change(self, field, step):
        trap = self.cell_traps[self.selected]
        key = field[1]
        current = get_setting(trap, key)
        if len(field) == 3:                       # a choice: cycle through the options
            options = field[2]
            index = options.index(current) if current in options else 0
            trap[key] = options[(index + step) % len(options)]
        else:
            _, _, inc, low, high = field
            if current is None:                   # radius "off": + switches it on
                if step > 0:
                    trap[key] = low
            else:
                new = round(current + step * inc, 2)
                if key == "radius" and new < low:
                    trap.pop(key)                 # below the minimum = no radius limit
                else:
                    trap[key] = max(low, min(high, new))
        if trap["type"] == "pusher" and "ax" in trap:
            layout_pusher(trap)
        self.path = None
        self._push_history()

    # ---------- actions ----------

    # Run the BFS solver: can the spawn actually reach the door?
    def _check(self):
        self.path = find_path(self.to_data())
        if self.path:
            self.message = f"Beatable: BFS found a path in {len(self.path) - 1} moves"
            self.message_color = config.GREEN
        else:
            self.message = "Not beatable, or Spawn / Door is not standing on ground"
            self.message_color = config.RED
        return self.path is not None

    # Save - asking for a name on new levels and checking beatability first.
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

    # Write the level to the database: insert a new one or update the existing.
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

    # Toolbar buttons: undo, redo, obstacles menu, check, save, back.
    def _toolbar_action(self, label):
        if label == "Undo":
            self.undo()
            return
        if label == "Redo":
            self.redo()
            return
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

    # All editor input: tools, painting, dragging, panels and menus.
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

        if self.carry:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and event.pos[1] >= TOOLBAR_H:
                self._carry_drop(event.pos[0] // T, event.pos[1] // T)
            elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == 3) or key == pygame.K_ESCAPE:
                self._carry_cancel()
            return                              # everything else is ignored while carrying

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

        if self._panel_open():
            if self.close_button.handle_event(event) or key == pygame.K_ESCAPE:
                self._select(None)
                return
            for button, field, step in self.panel_buttons:
                if button.handle_event(event):
                    self._change(field, step)
                    return
            if event.type == pygame.MOUSEBUTTONDOWN and self._panel_rect().collidepoint(event.pos):
                return                         # clicks on the panel never paint

        # Drag the devil around the grid
        if self._has_devil() and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 \
                and self._devil_rect().collidepoint(event.pos):
            self.dragging_devil = True
            self.paint_button = None
            return
        if self.dragging_devil:
            if event.type == pygame.MOUSEMOTION:
                self._move_devil(event.pos)
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                self.dragging_devil = False
                self._push_history()
            return

        if (event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3)
                and event.pos[1] >= TOOLBAR_H):
            self.paint_button = event.button     # painting starts only from a click inside the grid
            self._paint_at(event.pos, first_click=True)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == self.paint_button:
            self.paint_button = None
            self._push_history()
        elif key in TOOL_KEYS:
            self.tool = TOOL_KEYS[key]
        elif key == pygame.K_v:
            self._check()
        elif key == pygame.K_s and event.mod & pygame.KMOD_CTRL:
            self._request_save()
        elif key == pygame.K_z and event.mod & pygame.KMOD_CTRL:
            self.undo()
        elif key == pygame.K_y and event.mod & pygame.KMOD_CTRL:
            self.redo()
        elif key == pygame.K_ESCAPE:
            self.manager.pop()

    # Mostly static - only animations and messages need updating.
    def update(self, dt):
        if self.dragging_devil:
            self._move_devil(pygame.mouse.get_pos())
        elif self.state == "edit" and self.paint_button and not self.menu_open:
            self._paint_at(pygame.mouse.get_pos())   # drag to paint

    # ---------- drawing ----------

    # Draw traps that sit on a single grid cell.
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
            reach = get_setting(trap, "range") * T
            if get_setting(trap, "axis") == "y":
                end = (center[0], center[1] + reach)
            else:
                end = (center[0] + reach, center[1])
            pygame.draw.line(surface, config.GREY, center, end, 2)
            draw_saw(surface, center, 0)
        elif kind == "invert":
            pygame.draw.rect(surface, config.PURPLE, (c * T + 3, r * T + 3, T - 6, T - 6), border_radius=4)
            draw_text(surface, "<>", 20, config.WHITE, (c * T + T // 2, r * T + T // 2))
        elif kind == "cannon":
            draw_cannon(surface, c, r, get_setting(trap, "dir"))
        elif kind == "crumble":
            draw_crumble(surface, pygame.Rect(c * T, r * T, T, T))
        elif kind == "trampoline":
            draw_trampoline(surface, c, r, 0)
        elif kind == "pusher":
            block = pygame.Rect(trap["x"] * T, trap["y"] * T,
                                get_setting(trap, "w") * T, get_setting(trap, "h") * T)
            pygame.draw.rect(surface, (230, 170, 40), block)
            pygame.draw.rect(surface, config.DARK, block, width=2)
            arrow = {"right": ">>", "left": "<<", "down": "vv", "up": "^^"}[get_setting(trap, "dir")]
            draw_text(surface, arrow, 26, config.DARK, block.center)

    # Highlight the selected trap (and the range of pushers).
    def _draw_selection(self, surface, trap):
        """Show what the settings mean: trigger column, radius, and where a block stops."""
        if trap.get("trigger_x") is not None:
            x = trap["trigger_x"] * T
            for y in range(TOOLBAR_H, config.HEIGHT, 12):
                pygame.draw.line(surface, config.WHITE, (x, y), (x, y + 6), 2)
        if trap.get("radius"):
            cx, cy = trigger_center(trap)
            pygame.draw.circle(surface, config.WHITE, (int(cx), int(cy)), int(trap["radius"] * T), 2)
        if trap["type"] == "pusher":
            dx, dy = Pusher.STEPS[get_setting(trap, "dir")]
            dist = get_setting(trap, "dist") * T
            w, h = get_setting(trap, "w") * T, get_setting(trap, "h") * T
            end = pygame.Rect(trap["x"] * T + dx * dist, trap["y"] * T + dy * dist, w, h)
            pygame.draw.rect(surface, config.WHITE, end, width=2)
            start = pygame.Rect(trap["x"] * T, trap["y"] * T, w, h)
            pygame.draw.rect(surface, config.YELLOW, start, width=3)
        else:
            c, r = self.selected
            pygame.draw.rect(surface, config.YELLOW, (c * T, r * T, T, T), width=3)

    # Draw grid, traps, Devil, selection, toolbar and any open panel.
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

        if self.selected in self.cell_traps:
            self._draw_selection(surface, self.cell_traps[self.selected])

        if self.path:
            points = [(c * T + T // 2, r * T + T // 2) for c, r in self.path]
            if len(points) > 1:
                pygame.draw.lines(surface, config.WHITE, False, points, 2)
            for p in points:
                pygame.draw.circle(surface, config.WHITE, p, 4)

        if self.carry:
            mx, my = pygame.mouse.get_pos()
            c = max(0, min(COLS - 1, mx // T))
            r = max(TOOLBAR_H // T, min(ROWS - 1, my // T))
            if "trap" in self.carry:
                ghost = moved_copy(self.carry["trap"], self.carry["key"], c, r)
                self._draw_cell_trap(surface, c, r, ghost)
                if ghost["type"] == "pusher":
                    box = pygame.Rect(ghost["x"] * T, ghost["y"] * T,
                                      get_setting(ghost, "w") * T, get_setting(ghost, "h") * T)
                else:
                    box = pygame.Rect(c * T, r * T, T, T)
            else:
                box = pygame.Rect(c * T, r * T, T, T)
                draw_text(surface, self.carry["ch"], 24, config.WHITE, box.center)
            pygame.draw.rect(surface, config.YELLOW, box, width=3)

        # Draw the devil where it was placed (under the toolbar/menus)
        if self._has_devil():
            self._draw_devil(surface)

        # toolbar
        pygame.draw.rect(surface, config.DARK, (0, 0, config.WIDTH, TOOLBAR_H))
        for label, button in self.toolbar.items():
            if label in BASIC_TOOLS:
                button.draw(surface, highlight=(label == self.tool))
            elif label == "Obstacles":
                button.draw(surface, highlight=(self.menu_open or self.tool in OBSTACLES))
            elif label == "Undo":
                button.draw(surface, highlight=self._can_undo())
            elif label == "Redo":
                button.draw(surface, highlight=self._can_redo())
            else:
                button.draw(surface)

        cx = config.WIDTH // 2
        if self.carry:
            draw_text(surface, "Click to drop  -  right-click or Esc to cancel", 20, config.YELLOW, (cx, 48))
        elif self.message:
            draw_text(surface, self.message, 20, self.message_color, (cx, 48))
        else:
            devil = "  -  Devil ON (drag; wakes & chases)" if self._has_devil() else ""
            draw_text(surface, f"{self.name or 'New level'}  -  Tool: {self.tool}{devil}  -  right-click erases",
                      20, config.WHITE, (cx, 48))

        # settings panel for the selected trap
        if self._panel_open():
            rect = self._panel_rect()
            pygame.draw.rect(surface, config.DARK, rect)
            pygame.draw.line(surface, config.YELLOW, rect.bottomleft, rect.bottomright, 2)
            trap = self.cell_traps[self.selected]
            for i, field in enumerate(self.panel_fields):
                x0 = 10 + (i % 4) * 225
                y = TOOLBAR_H + 22 + (i // 4) * 34
                text = f"{field[0]}: {show_value(get_setting(trap, field[1]))}"
                draw_text(surface, text, 20, config.WHITE, (x0 + 75, y))
            for button, _, _ in self.panel_buttons:
                button.draw(surface)
            self.close_button.draw(surface)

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
