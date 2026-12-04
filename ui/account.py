import pygame

from game import config
from game.scene import Scene
from ui.widgets import TextInput, draw_text


class AccountScene(Scene):
    OPTIONS = ["Change username", "Delete account", "Back"]

    def __init__(self, manager):
        super().__init__(manager)
        self.selected = 0
        self.state = "menu"          # "menu" | "rename" | "confirm_delete"
        self.message = ""
        self.message_color = config.WHITE
        self.input = TextInput("New username", (config.WIDTH // 2 - 150, 280, 300, 42))

    def handle_event(self, event):
        if self.state == "rename":
            self.input.handle_event(event)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    self._rename()
                elif event.key == pygame.K_ESCAPE:
                    self.state = "menu"
                    self.input.active = False
            return

        if event.type != pygame.KEYDOWN:
            return

        if self.state == "confirm_delete":
            if event.key == pygame.K_y:
                self._delete()
            elif event.key in (pygame.K_n, pygame.K_ESCAPE):
                self.state = "menu"
            return

        if event.key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % len(self.OPTIONS)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(self.OPTIONS)
        elif event.key == pygame.K_ESCAPE:
            self.manager.pop()
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            choice = self.OPTIONS[self.selected]
            self.message = ""
            if choice == "Change username":
                self.state = "rename"
                self.input.text = self.manager.user["username"]
                self.input.active = True
            elif choice == "Delete account":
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
        self.state = "menu"
        self.input.active = False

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
            draw_text(surface, "ENTER save   |   ESC cancel", 22, config.WHITE, (cx, 350))
        elif self.state == "confirm_delete":
            draw_text(surface, "Delete this account and all its runs?", 32, config.RED, (cx, 260))
            draw_text(surface, "Y = delete   |   N = cancel", 28, config.WHITE, (cx, 310))
        else:
            for i, option in enumerate(self.OPTIONS):
                color = config.YELLOW if i == self.selected else config.WHITE
                label = f"> {option} <" if i == self.selected else option
                draw_text(surface, label, 36, color, (cx, 230 + i * 55))

        if self.message:
            draw_text(surface, self.message, 26, self.message_color, (cx, 430))