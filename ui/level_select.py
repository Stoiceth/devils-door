import pygame

from game.audio import audio
from game import config
from game.play import PlayScene
from game.progress import unlocked_flags
from game.scene import Scene, LoadingScene
from ui.editor import EditorScene
from ui.level_stats import LevelStatsScene
from ui.widgets import Button, TextInput, button_row, draw_text

VISIBLE = 7   # levels shown at once; the list scrolls with the selection


# ====================================================================
# Level select - the story or custom level lists
# Play, stats, edit, new, duplicate, rename, delete - with confirm dialogs.
# ====================================================================
class LevelSelectScene(Scene):
    # official=True is Story Mode; False is Custom Levels.
    def __init__(self, manager, official):
        super().__init__(manager)
        self.official = official      # True = Story Mode, False = Custom Levels
        self.selected = 0
        self.confirm_delete = False
        self.renaming = False
        self.message = ""
        self.message_color = config.GREEN
        audio.play_music("default")
        if official:
            labels = ["Play", "Stats", "Back"]
        else:
            labels = ["Play", "Stats", "Edit", "New", "Duplicate", "Rename", "Delete", "Back"]
        # Eight buttons on a 960px screen: narrower and a smaller font.
        self.actions = button_row(labels, config.HEIGHT - 45, width=108, gap=8, font_size=22)
        self.confirm_buttons = button_row(["Yes, delete", "Cancel"], config.HEIGHT - 45, width=170)
        cx = config.WIDTH // 2
        self.rename_input = TextInput("Level name", (cx - 160, 230, 320, 42), max_len=30)
        self.rename_save = Button("Save", (cx - 90, 320), size=(160, 44))
        self.rename_cancel = Button("Cancel", (cx + 90, 320), size=(160, 44))
        self.refresh()

    # Reload the list from the database and clamp the selection.
    def refresh(self):
        db = self.manager.db
        self.levels = db.list_levels(official=self.official)
        self.completed = db.completed_level_ids(self.manager.user["id"])
        if self.official:
            self.unlocked = unlocked_flags(self.levels, self.completed)
        else:
            self.unlocked = [True] * len(self.levels)
        self.selected = min(self.selected, max(0, len(self.levels) - 1))

    # A level may have been created, edited or deleted while we were away.
    def on_resume(self):
        self.refresh()   # a level may have been beaten, created, edited or deleted
        audio.play_music("default")

    def _selected_id(self):
        return self.levels[self.selected]["id"]

    # Which level rows are on screen (the list scrolls with the selection).
    def _visible(self):
        """(index, rect) for each level row currently on screen."""
        start = max(0, min(self.selected - VISIBLE // 2, len(self.levels) - VISIBLE))
        rows = []
        for i in range(start, min(start + VISIBLE, len(self.levels))):
            rect = pygame.Rect(0, 0, 600, 40)
            rect.center = (config.WIDTH // 2, 150 + (i - start) * 46)
            rows.append((i, rect))
        return rows

    # Open a scene that loads from the database; a broken level shows an error.
    def _open(self, make_scene):
        """Open a scene that loads from the database. A broken level shows an error, not a crash."""
        try:
            self.manager.push(make_scene())
        except (ValueError, KeyError) as e:
            self.message, self.message_color = f"Could not open level: {e}", config.RED

    # Delete the selected custom level.
    def _delete(self):
        try:
            self.manager.db.delete_level(self._selected_id())
            self.message, self.message_color = "Level deleted", config.GREEN
        except ValueError as e:
            self.message, self.message_color = str(e), config.RED
        self.confirm_delete = False
        self.refresh()

    # Copy the selected level under a free name.
    def _duplicate(self):
        try:
            new_id = self.manager.db.duplicate_level(
                self._selected_id(), author_id=self.manager.user["id"])
            name = self.manager.db.get_level(new_id)["name"]
            self.message, self.message_color = f"Duplicated as '{name}'", config.GREEN
        except ValueError as e:
            self.message, self.message_color = str(e), config.RED
        self.refresh()

    # Rename dialog: text input plus save / cancel.
    def _open_rename(self):
        self.renaming = True
        self.rename_input.text = self.levels[self.selected]["name"]
        self.rename_input.active = True

    def _close_rename(self):
        self.renaming = False
        self.rename_input.active = False

    # Apply the new name (rejected if it is already taken).
    def _rename(self):
        try:
            self.manager.db.rename_level(self._selected_id(), self.rename_input.text)
            self.message, self.message_color = "Level renamed", config.GREEN
        except ValueError as e:
            self.message, self.message_color = str(e), config.RED
        self._close_rename()
        self.refresh()

    # One place for every action, shared by buttons and keys.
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
                if audio.is_demon_level(level_name):
                    music = "demon"
                else:
                    music = "story" if self.official else "custom"
                play_factory = lambda m: PlayScene(m, level_id)
                self.manager.push(LoadingScene(self.manager, lambda: None, play_factory,
                                               style=level_name, music=music))
            else:
                self.message, self.message_color = "Locked: beat the previous level first", config.RED
        elif action == "Stats":
            self._open(lambda: LevelStatsScene(self.manager, self._selected_id()))
        elif action == "Edit":
            self._open(lambda: EditorScene(self.manager, self._selected_id()))
        elif action == "Duplicate":
            self._duplicate()
        elif action == "Rename":
            self._open_rename()
        elif action == "Delete":
            self.confirm_delete = True

    # Input: list navigation, buttons, confirm and rename dialogs.
    def handle_event(self, event):
        key = event.key if event.type == pygame.KEYDOWN else None

        if self.confirm_delete:
            if self.confirm_buttons["Yes, delete"].handle_event(event) or key == pygame.K_y:
                self._delete()
            elif self.confirm_buttons["Cancel"].handle_event(event) or key is not None:
                self.confirm_delete = False
            return

        if self.renaming:
            if self.rename_save.handle_event(event) or key == pygame.K_RETURN:
                self._rename()
            elif self.rename_cancel.handle_event(event) or key == pygame.K_ESCAPE:
                self._close_rename()
            else:
                self.rename_input.handle_event(event)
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
            elif key == pygame.K_c:
                audio.play_sfx("click")
                self._do("Duplicate")
            elif key == pygame.K_r:
                audio.play_sfx("click")
                self._do("Rename")
            elif key == pygame.K_e:
                audio.play_sfx("click")
                self._do("Edit")
            elif key in (pygame.K_DELETE, pygame.K_x):
                audio.play_sfx("click")
                self._do("Delete")

    # Draw the list, messages, buttons and any open dialog.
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

        if self.renaming:
            shade = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 170))
            surface.blit(shade, (0, 0))
            self.rename_input.draw(surface)
            self.rename_save.draw(surface)
            self.rename_cancel.draw(surface)
