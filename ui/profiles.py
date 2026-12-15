import pygame

from game import config
from game.audio import audio
from game.scene import Scene
from ui.menu import MenuScene
from ui.widgets import TextInput, button_row, draw_text

VISIBLE = 6


# ====================================================================
# Profiles - the "Who is playing?" selector
# Create, choose, rename or delete a local player.
# ====================================================================
class ProfileScene(Scene):
    """Offline-game save profiles: pick a player or create one. No passwords."""

    def __init__(self, manager):
        super().__init__(manager)
        cx = config.WIDTH // 2
        self.selected = 0
        self.state = "pick"          # "pick" | "new" | "rename" | "confirm_delete"
        self.message = ""
        self.message_color = config.RED
        self.eat_text = False        # skip the letter typed by the N / E shortcut itself
        audio.play_music("default")
        self.actions = button_row(["Play", "New Player", "Rename", "Delete", "Quit"],
                                  config.HEIGHT - 45, width=150)
        self.name_input = TextInput("Player name", (cx - 160, 230, 320, 42), max_len=16)
        self.form_buttons = button_row(["Save", "Cancel"], 330, width=160)
        self.confirm_buttons = button_row(["Yes, delete", "Cancel"], 330, width=170)
        self.refresh()
        if not self.players:
            self._open_form("new")   # first launch: go straight to creating a player

    # Reload profiles and clamp the selection.
    def refresh(self):
        self.players = self.manager.db.list_players()
        self.selected = min(self.selected, max(0, len(self.players) - 1))

    def on_resume(self):
        self.refresh()
        audio.play_music("default")

    def _visible(self):
        start = max(0, min(self.selected - VISIBLE // 2, len(self.players) - VISIBLE))
        rows = []
        for i in range(start, min(start + VISIBLE, len(self.players))):
            rect = pygame.Rect(0, 0, 420, 38)
            rect.center = (config.WIDTH // 2, 185 + (i - start) * 44)
            rows.append((i, rect))
        return rows

    # ---------- actions ----------

    # Open the new / rename form with a text input.
    def _open_form(self, mode):
        self.state = mode
        self.name_input.text = self.players[self.selected]["username"] if mode == "rename" else ""
        self.name_input.active = True
        self.message = ""

    def _close_form(self):
        self.state = "pick"
        self.name_input.active = False
        self.eat_text = False

    # Create or rename the player, then reload the list.
    def _save_form(self):
        db = self.manager.db
        try:
            if self.state == "new":
                player_id = db.create_player(self.name_input.text)
            else:
                player_id = self.players[self.selected]["id"]
                db.rename_player(player_id, self.name_input.text)
        except ValueError as e:
            self.message, self.message_color = str(e), config.RED
            return
        self._close_form()
        self.refresh()
        self.selected = next(i for i, p in enumerate(self.players) if p["id"] == player_id)
        self.message, self.message_color = "Saved", config.GREEN

    # Enter the game as the selected player.
    def _play(self):
        if not self.players:
            return
        player = self.players[self.selected]
        self.manager.user = {"id": player["id"], "username": player["username"]}
        self.message = ""
        self.manager.push(MenuScene(self.manager))

    # Delete the selected profile (and its saved runs).
    def _delete(self):
        self.manager.db.delete_player(self.players[self.selected]["id"])
        self.state = "pick"
        self.refresh()
        self.message, self.message_color = "Player deleted", config.GREEN

    # Shared action handler for buttons and keys.
    def _do(self, action):
        if action == "Play":
            self._play()
        elif action == "New Player":
            self._open_form("new")
        elif action == "Quit":
            self.manager.clear()
        elif not self.players:
            return
        elif action == "Rename":
            self._open_form("rename")
        elif action == "Delete":
            self.state = "confirm_delete"
            self.message = ""

    # ---------- scene ----------

    def handle_event(self, event):
        key = event.key if event.type == pygame.KEYDOWN else None

        if self.state in ("new", "rename"):
            if event.type == pygame.TEXTINPUT and self.eat_text:
                self.eat_text = False
                return
            if key is not None:
                self.eat_text = False
            if self.form_buttons["Save"].handle_event(event) or key == pygame.K_RETURN:
                self._save_form()
            elif self.form_buttons["Cancel"].handle_event(event) or key == pygame.K_ESCAPE:
                self._close_form()
            else:
                self.name_input.handle_event(event)
            return

        if self.state == "confirm_delete":
            if self.confirm_buttons["Yes, delete"].handle_event(event) or key == pygame.K_y:
                self._delete()
            elif self.confirm_buttons["Cancel"].handle_event(event) or key is not None:
                self.state = "pick"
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
                        self._play()          # click the selected player again to play
                    else:
                        self.selected = i
                    return
        elif event.type == pygame.MOUSEWHEEL and self.players:
            self.selected = max(0, min(len(self.players) - 1, self.selected - event.y))
        elif key == pygame.K_ESCAPE:
            self._do("Quit")
        elif key in (pygame.K_UP, pygame.K_w) and self.players:
            self.selected = (self.selected - 1) % len(self.players)
        elif key in (pygame.K_DOWN, pygame.K_s) and self.players:
            self.selected = (self.selected + 1) % len(self.players)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            audio.play_sfx("click")
            self._do("Play")
        elif key == pygame.K_n:
            self.eat_text = True
            self._do("New Player")
        elif key == pygame.K_e:
            self.eat_text = True
            self._do("Rename")
        elif key in (pygame.K_DELETE, pygame.K_x):
            self._do("Delete")

    def draw(self, surface):
        surface.fill(config.DARK)
        cx = config.WIDTH // 2
        draw_text(surface, config.TITLE.upper(), 64, config.YELLOW, (cx, 70))

        if self.state in ("new", "rename"):
            title = "NEW PLAYER" if self.state == "new" else "RENAME PLAYER"
            draw_text(surface, title, 32, config.WHITE, (cx, 150))
            self.name_input.draw(surface)
            for button in self.form_buttons.values():
                button.draw(surface)
        elif self.state == "confirm_delete":
            name = self.players[self.selected]["username"]
            draw_text(surface, f"Delete '{name}' and all their progress?", 30, config.RED, (cx, 260))
            for button in self.confirm_buttons.values():
                button.draw(surface)
        else:
            draw_text(surface, "WHO'S PLAYING?", 32, config.WHITE, (cx, 130))
            if not self.players:
                draw_text(surface, "No players yet - click New Player", 28, config.WHITE, (cx, 250))
            for i, rect in self._visible():
                selected = i == self.selected
                if selected:
                    pygame.draw.rect(surface, (60, 30, 30), rect, border_radius=8)
                    pygame.draw.rect(surface, config.YELLOW, rect, width=2, border_radius=8)
                color = config.YELLOW if selected else config.WHITE
                draw_text(surface, self.players[i]["username"], 32, color, rect.center)
            for button in self.actions.values():
                button.draw(surface)

        if self.message:
            draw_text(surface, self.message, 26, self.message_color, (cx, 448))
