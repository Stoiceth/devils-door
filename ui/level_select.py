import pygame

from game import config
from game.play import PlayScene
from game.progress import unlocked_flags
from game.scene import Scene
from ui.editor import EditorScene
from ui.level_stats import LevelStatsScene
from ui.widgets import draw_text

VISIBLE = 7   # levels shown at once; the list scrolls with the selection


class LevelSelectScene(Scene):
    def __init__(self, manager, official):
        super().__init__(manager)
        self.official = official      # True = Story Mode, False = Custom Levels
        self.selected = 0
        self.confirm_delete = False
        self.message = ""
        self.message_color = config.GREEN
        self.refresh()

    def refresh(self):
        db = self.manager.db
        self.levels = db.list_levels(official=self.official)
        self.completed = db.completed_level_ids(self.manager.user["id"])
        if self.official:
            self.unlocked = unlocked_flags(self.levels, self.completed)
        else:
            self.unlocked = [True] * len(self.levels)
        self.selected = min(self.selected, max(0, len(self.levels) - 1))

    def on_resume(self):
        self.refresh()   # a level may have been beaten, created, edited or deleted

    def _selected_id(self):
        return self.levels[self.selected]["id"]

    def _open(self, make_scene):
        """Open a scene that loads from the database. A broken level shows an error, not a crash."""
        try:
            self.manager.push(make_scene())
        except (ValueError, KeyError) as e:
            self.message, self.message_color = f"Could not open level: {e}", config.RED

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return

        if self.confirm_delete:
            if event.key == pygame.K_y:
                try:
                    self.manager.db.delete_level(self._selected_id())
                    self.message, self.message_color = "Level deleted", config.GREEN
                except ValueError as e:
                    self.message, self.message_color = str(e), config.RED
                self.refresh()
            self.confirm_delete = False
            return

        self.message = ""
        if event.key == pygame.K_ESCAPE:
            self.manager.pop()
        elif event.key == pygame.K_n and not self.official:
            self.manager.push(EditorScene(self.manager))
        elif not self.levels:
            return
        elif event.key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % len(self.levels)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(self.levels)
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.unlocked[self.selected]:
                self._open(lambda: PlayScene(self.manager, self._selected_id()))
            else:
                self.message, self.message_color = "Locked: beat the previous level first", config.RED
        elif event.key == pygame.K_l:
            self._open(lambda: LevelStatsScene(self.manager, self._selected_id()))
        elif event.key == pygame.K_e and not self.official:
            self._open(lambda: EditorScene(self.manager, self._selected_id()))
        elif event.key in (pygame.K_DELETE, pygame.K_x) and not self.official:
            self.confirm_delete = True

    def draw(self, surface):
        surface.fill(config.DARK)
        cx = config.WIDTH // 2
        title = "STORY MODE" if self.official else "CUSTOM LEVELS"
        draw_text(surface, title, 56, config.YELLOW, (cx, 70))

        if not self.levels:
            empty = "No story levels" if self.official else "No custom levels yet - press N to create one"
            draw_text(surface, empty, 30, config.WHITE, (cx, 250))

        start = max(0, min(self.selected - VISIBLE // 2, len(self.levels) - VISIBLE))
        for i in range(start, min(start + VISIBLE, len(self.levels))):
            level = self.levels[i]
            if not self.unlocked[i]:
                label, color = f"[LOCKED] {level['name']}", config.GREY
            else:
                done = "  (cleared)" if level["id"] in self.completed else ""
                label = level["name"] + done
                color = config.WHITE
            if i == self.selected:
                label = f"> {label} <"
                color = config.YELLOW if self.unlocked[i] else config.GREY
            draw_text(surface, label, 34, color, (cx, 150 + (i - start) * 46))

        if self.confirm_delete:
            name = self.levels[self.selected]["name"]
            draw_text(surface, f"Delete '{name}'?  Y = yes, any other key = cancel",
                      28, config.RED, (cx, 480))
        elif self.message:
            draw_text(surface, self.message, 28, self.message_color, (cx, 480))

        hint = ("ENTER play  |  L stats  |  ESC back" if self.official else
                "ENTER play  |  L stats  |  E edit  |  N new  |  DEL delete  |  ESC back")
        draw_text(surface, hint, 22, config.WHITE, (cx, config.HEIGHT - 25))