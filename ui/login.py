import pygame

from game import config
from game.scene import Scene
from ui.menu import MenuScene
from ui.widgets import Button, TextInput, draw_text


class LoginScene(Scene):
    def __init__(self, manager):
        super().__init__(manager)
        cx = config.WIDTH // 2
        self.username = TextInput("Username", (cx - 150, 210, 300, 42))
        self.password = TextInput("Password", (cx - 150, 300, 300, 42), max_len=32, password=True)
        self.fields = [self.username, self.password]
        self.focus = 0
        self.fields[0].active = True
        self.mode = "login"          # or "register"
        self.message = ""
        self.message_color = config.RED
        self.submit_button = Button("", (cx - 135, 440), size=(250, 46))
        self.switch_button = Button("", (cx + 135, 440), size=(250, 46))
        self._update_labels()

    def _update_labels(self):
        if self.mode == "login":
            self.submit_button.label = "Log in"
            self.switch_button.label = "Create account"
        else:
            self.submit_button.label = "Register"
            self.switch_button.label = "Back to login"

    def _toggle_mode(self):
        self.mode = "register" if self.mode == "login" else "login"
        self.message = ""
        self._update_labels()

    def _set_focus(self, index):
        self.fields[self.focus].active = False
        self.focus = index % len(self.fields)
        self.fields[self.focus].active = True

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, field in enumerate(self.fields):
                if field.rect.collidepoint(event.pos):
                    self._set_focus(i)
        if self.submit_button.handle_event(event):
            self.submit()
            return
        if self.switch_button.handle_event(event):
            self._toggle_mode()
            return

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_TAB, pygame.K_DOWN):
                self._set_focus(self.focus + 1)
                return
            if event.key == pygame.K_UP:
                self._set_focus(self.focus - 1)
                return
            if event.key == pygame.K_RETURN:
                self.submit()
                return
            if event.key == pygame.K_F2:
                self._toggle_mode()
                return
            if event.key == pygame.K_ESCAPE:
                self.manager.clear()   # quit the game
                return
        self.fields[self.focus].handle_event(event)

    def submit(self):
        name, pw = self.username.text.strip(), self.password.text
        db = self.manager.db
        try:
            if self.mode == "register":
                db.create_user(name, pw)
            user_id = db.verify_user(name, pw)
            if user_id is None:
                raise ValueError("Wrong username or password")
        except ValueError as e:
            self.message = str(e)
            self.message_color = config.RED
            return

        self.manager.user = {"id": user_id, "username": name}
        self.password.text = ""
        self.message = ""
        self.mode = "login"
        self._update_labels()
        self.manager.push(MenuScene(self.manager))

    def draw(self, surface):
        surface.fill(config.DARK)
        cx = config.WIDTH // 2
        draw_text(surface, config.TITLE.upper(), 64, config.YELLOW, (cx, 80))
        draw_text(surface, "LOGIN" if self.mode == "login" else "REGISTER", 36, config.WHITE, (cx, 140))
        for field in self.fields:
            field.draw(surface)
        if self.message:
            draw_text(surface, self.message, 26, self.message_color, (cx, 375))
        self.submit_button.draw(surface)
        self.switch_button.draw(surface)
        draw_text(surface, "TAB switch field   |   ENTER submit   |   F11 full screen   |   ESC quit",
                  22, config.WHITE, (cx, config.HEIGHT - 30))