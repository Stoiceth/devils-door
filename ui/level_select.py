import pygame

from game import config
from game.play import PlayScene
from game.scene import Scene
from ui.editor import EditorScene
from ui.level_stats import LevelStatsScene
from ui.widgets import draw_text

VISIBLE = 7   # levels shown at once; the list scrolls with the selection


class LevelSelectScene(Scene):
    def __init__(self, manager):
        super().__init__(manager)
        self.selected = 0
        self.confirm_delete = False
        self.message = ""
        self.refresh()
        self.message_color = config.GREEN

    def _open(self, make_scene):
        """Open a scene that loads from the database. A broken level shows an error, not a crash."""
        try:
            self.manager.push(make_scene())
        except (ValueError, KeyError) as e:
            self.message, self.message_color = f"Could not open level: {e}", config.RED

    def refresh(self):
        self.levels = self.manager.db.list_levels()
        self.selected = min(self.selected, max(0, len(self.levels) - 1))

    def on_resume(self):
        self.refresh()   # a level may have been created, edited or deleted

    def _selected_id(self):
        return self.levels[self.selected]["id"]

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return

        if self.confirm_delete:
            if event.key == pygame.K_y:
                self.manager.db.delete_level(self._selected_id())
                self.message = "Level deleted"
                self.refresh()
            self.confirm_delete = False
            return

        self.message = ""
        if event.key == pygame.K_ESCAPE:
            self.manager.pop()
        elif event.key == pygame.K_n:
            self.manager.push(EditorScene(self.manager))
        elif not self.levels:
            return
        elif event.key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % len(self.levels)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(self.levels)
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self._open(lambda: PlayScene(self.manager, self._selected_id()))
        elif event.key == pygame.K_l:
            self._open(lambda: LevelStatsScene(self.manager, self._selected_id()))
        elif event.key == pygame.K_e:
            self._open(lambda: EditorScene(self.manager, self._selected_id()))
        elif event.key in (pygame.K_DELETE, pygame.K_x):
            self.confirm_delete = True

    def draw(self, surface):
        surface.fill(config.DARK)
        cx = config.WIDTH // 2
        draw_text(surface, "SELECT LEVEL", 56, config.YELLOW, (cx, 70))

        if not self.levels:
            draw_text(surface, "No levels yet - press N to create one", 30, config.WHITE, (cx, 250))

        start = max(0, min(self.selected - VISIBLE // 2, len(self.levels) - VISIBLE))
        for i in range(start, min(start + VISIBLE, len(self.levels))):
            name = self.levels[i]["name"]
            selected = i == self.selected
            color = config.YELLOW if selected else config.WHITE
            label = f"> {name} <" if selected else name
            draw_text(surface, label, 34, color, (cx, 150 + (i - start) * 46))

        if self.confirm_delete:
            name = self.levels[self.selected]["name"]
            draw_text(surface, f"Delete '{name}'?  Y = yes, any other key = cancel",
                      28, config.RED, (cx, 480))
        elif self.message:
            draw_text(surface, self.message, 28, self.message_color, (cx, 480))

        draw_text(surface, "ENTER play  |  L stats  |  E edit  |  N new  |  DEL delete  |  ESC back",
                  22, config.WHITE, (cx, config.HEIGHT - 25))