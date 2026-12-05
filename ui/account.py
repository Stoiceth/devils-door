import pygame

from game import config
from game.scene import Scene
from ui.widgets import Button, ButtonList, TextInput, draw_text


class AccountScene(Scene):
    OPTIONS = ["Change username", "Delete account", "Back"]

    def __init__(self, manager):
        super().__init__(manager)
        cx = config.WIDTH // 2
        self.menu = ButtonList(self.OPTIONS, top=230)
        self.state = "menu"          # "menu" | "rename" | "confirm_delete"
        self.message = ""
        self.message_color = config.WHITE
        self.input = TextInput("New username", (cx - 150, 260, 300, 42))
        self.save_button = Button("Save", (cx - 90, 350), size=(160, 44))
        self.cancel_button = Button("Cancel", (cx + 90, 350), size=(160, 44))
        self.yes_button = Button("Yes, delete", (cx - 110, 360), size=(200, 44))
        self.no_button = Button("Cancel", (cx + 110, 360), size=(200, 44))

    def _back_to_menu(self):
        self.state = "menu"
        self.input.active = False

    def handle_event(self, event):
        key = event.key if event.type == pygame.KEYDOWN else None

        if self.state == "rename":
            if self.save_button.handle_event(event) or key == pygame.K_RETURN:
                self._rename()
            elif self.cancel_button.handle_event(event) or key == pygame.K_ESCAPE:
                self._back_to_menu()
            else:
                self.input.handle_event(event)
            return

        if self.state == "confirm_delete":
            if self.yes_button.handle_event(event) or key == pygame.K_y:
                self._delete()
            elif self.no_button.handle_event(event) or key in (pygame.K_n, pygame.K_ESCAPE):
                self._back_to_menu()
            return

        if key == pygame.K_ESCAPE:
            self.manager.pop()
            return
        choice = self.menu.handle_event(event)
        if choice is None:
            return
        self.message = ""
        if choice == 0:
            self.state = "rename"
            self.input.text = self.manager.user["username"]
            self.input.active = True
        elif choice == 1:
            self.state = "confirm_delete"
        else:
            self.manager.pop()

    def _rename(self):
        try:
            self.manager.db.rename_user(self.manager.user["id"], self.input.text)
        except ValueError as e:
            self.message, self.message_color = str(e), config.RED
            return
        self.manager.user["username"] = self.input.text.strip()
        self.message, self.message_color = "Username updated", config.GREEN
        self._back_to_menu()

    def _delete(self):
        self.manager.db.delete_user(self.manager.user["id"])
        self.manager.user = None
        self.manager.pop()   # account screen
        self.manager.pop()   # main menu -> back to login

    def draw(self, surface):
        surface.fill(config.DARK)
        cx = config.WIDTH // 2
        draw_text(surface, "ACCOUNT", 56, config.YELLOW, (cx, 80))
        draw_text(surface, f"Logged in as {self.manager.user['username']}", 28, config.WHITE, (cx, 140))

        if self.state == "rename":
            self.input.draw(surface)
            self.save_button.draw(surface)
            self.cancel_button.draw(surface)
        elif self.state == "confirm_delete":
            draw_text(surface, "Delete this account and all its runs?", 32, config.RED, (cx, 280))
            self.yes_button.draw(surface)
            self.no_button.draw(surface)
        else:
            self.menu.draw(surface)

        if self.message:
            draw_text(surface, self.message, 26, self.message_color, (cx, 440))