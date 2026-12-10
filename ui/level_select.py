import pygame

from game.audio import audio
from game import config
from game.play import PlayScene
from game.progress import unlocked_flags
from game.scene import Scene, LoadingScene
from ui.editor import EditorScene
from ui.level_stats import LevelStatsScene
from ui.widgets import button_row, draw_text

VISIBLE = 7   # levels shown at once; the list scrolls with the selection


class LevelSelectScene(Scene):
    def __init__(self, manager, official):
        super().__init__(manager)
        self.official = official      # True = Story Mode, False = Custom Levels
        self.selected = 0
        self.confirm_delete = False
        self.message = ""
        self.message_color = config.GREEN
        audio.play_music("default")
        labels = (["Play", "Stats", "Back"] if official else
                  ["Play", "Stats", "Edit", "New", "Delete", "Back"])
        self.actions = button_row(labels, config.HEIGHT - 45, width=140)
        self.confirm_buttons = button_row(["Yes, delete", "Cancel"], config.HEIGHT - 45, width=170)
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
        audio.play_music("default")

    def _selected_id(self):
        return self.levels[self.selected]["id"]

    def _visible(self):
        """(index, rect) for each level row currently on screen."""
        start = max(0, min(self.selected - VISIBLE // 2, len(self.levels) - VISIBLE))
        rows = []
        for i in range(start, min(start + VISIBLE, len(self.levels))):
            rect = pygame.Rect(0, 0, 600, 40)
            rect.center = (config.WIDTH // 2, 150 + (i - start) * 46)
            rows.append((i, rect))
        return rows

    def _open(self, make_scene):
        """Open a scene that loads from the database. A broken level shows an error, not a crash."""
        try:
            self.manager.push(make_scene())
        except (ValueError, KeyError) as e:
            self.message, self.message_color = f"Could not open level: {e}", config.RED

    def _delete(self):
        try:
            self.manager.db.delete_level(self._selected_id())
            self.message, self.message_color = "Level deleted", config.GREEN
        except ValueError as e:
            self.message, self.message_color = str(e), config.RED
        self.confirm_delete = False
        self.refresh()

    def _do(self, action):
        """One place for every action, used by both buttons and keys."""
        self.message = ""
        if action == "Back":
            self.manager.pop()
            return
        if action == "New":
            self.manager.push(EditorScene(self.manager))
            return
        if not self.levels:
            return
        if action == "Play":
            if self.unlocked[self.selected]:
                # Wrap the PlayScene in a LoadingScene
                level_data = self.levels[self.selected]
                level_id = level_data["id"]
                level_name = level_data["name"]
                play_factory = lambda m: PlayScene(m, level_id)
                self.manager.push(LoadingScene(self.manager, lambda: None, play_factory, style=level_name))
            else:
                self.message, self.message_color = "Locked: beat the previous level first", config.RED
        elif action == "Stats":
            self._open(lambda: LevelStatsScene(self.manager, self._selected_id()))
        elif action == "Edit":
            self._open(lambda: EditorScene(self.manager, self._selected_id()))
        elif action == "Delete":
            self.confirm_delete = True

    def handle_event(self, event):
        key = event.key if event.type == pygame.KEYDOWN else None

        if self.confirm_delete:
            if self.confirm_buttons["Yes, delete"].handle_event(event) or key == pygame.K_y:
                self._delete()
            elif self.confirm_buttons["Cancel"].handle_event(event) or key is not None:
                self.confirm_delete = False
            return

        for label, button in self.actions.items():
            if button.handle_event(event):
                self._do(label)
                return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in self._visible():
                if rect.collidepoint(event.pos):
                    audio.play_sfx("click")
                    if i == self.selected:
                        self._do("Play")      # click a selected level again to play it
                    else:
                        self.selected = i
                    return
        elif event.type == pygame.MOUSEWHEEL and self.levels:
            self.selected = max(0, min(len(self.levels) - 1, self.selected - event.y))
        elif key == pygame.K_ESCAPE:
            audio.play_sfx("click")
            self._do("Back")
        elif key in (pygame.K_UP, pygame.K_w) and self.levels:
            audio.play_sfx("click")
            self.selected = (self.selected - 1) % len(self.levels)
        elif key in (pygame.K_DOWN, pygame.K_s) and self.levels:
            audio.play_sfx("click")
            self.selected = (self.selected + 1) % len(self.levels)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            audio.play_sfx("click")
            self._do("Play")
        elif key == pygame.K_l:
            audio.play_sfx("click")
            self._do("Stats")
        elif not self.official:
            if key == pygame.K_n:
                audio.play_sfx("click")
                self._do("New")
            elif key == pygame.K_e:
                audio.play_sfx("click")
                self._do("Edit")
            elif key in (pygame.K_DELETE, pygame.K_x):
                audio.play_sfx("click")
                self._do("Delete")

    def draw(self, surface):
        surface.fill(config.DARK)
        cx = config.WIDTH // 2
        draw_text(surface, "STORY MODE" if self.official else "CUSTOM LEVELS", 56, config.YELLOW, (cx, 70))

        if not self.levels:
            empty = "No story levels" if self.official else "No custom levels yet - click New to create one"
            draw_text(surface, empty, 30, config.WHITE, (cx, 250))

        for i, rect in self._visible():
            level = self.levels[i]
            locked = not self.unlocked[i]
            if locked:
                label = f"[LOCKED] {level['name']}"
            else:
                label = level["name"] + ("  (cleared)" if level["id"] in self.completed else "")
            if i == self.selected:
                pygame.draw.rect(surface, (60, 30, 30), rect, border_radius=8)
                pygame.draw.rect(surface, config.YELLOW, rect, width=2, border_radius=8)
            color = config.GREY if locked else (config.YELLOW if i == self.selected else config.WHITE)
            draw_text(surface, label, 32, color, rect.center)

        if self.confirm_delete:
            name = self.levels[self.selected]["name"]
            draw_text(surface, f"Delete '{name}'?", 28, config.RED, (cx, 462))
            for button in self.confirm_buttons.values():
                button.draw(surface)
        else:
            if self.message:
                draw_text(surface, self.message, 26, self.message_color, (cx, 462))
            for button in self.actions.values():
                button.draw(surface)