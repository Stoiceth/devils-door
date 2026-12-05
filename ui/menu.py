from game import config
from game.scene import Scene
from ui.account import AccountScene
from ui.level_select import LevelSelectScene
from ui.widgets import ButtonList, draw_text


class MenuScene(Scene):
    OPTIONS = ["Story Mode", "Custom Levels", "Account", "Log out", "Quit"]

    def __init__(self, manager):
        super().__init__(manager)
        self.menu = ButtonList(self.OPTIONS, top=260)

    def handle_event(self, event):
        choice = self.menu.handle_event(event)
        if choice is None:
            return
        option = self.OPTIONS[choice]
        if option == "Story Mode":
            self.manager.push(LevelSelectScene(self.manager, official=True))
        elif option == "Custom Levels":
            self.manager.push(LevelSelectScene(self.manager, official=False))
        elif option == "Account":
            self.manager.push(AccountScene(self.manager))
        elif option == "Log out":
            self.manager.user = None
            self.manager.pop()        # back to login
        elif option == "Quit":
            self.manager.clear()      # empty stack = game closes

    def draw(self, surface):
        surface.fill(config.DARK)
        cx = config.WIDTH // 2
        draw_text(surface, config.TITLE.upper(), 72, config.YELLOW, (cx, 110))
        if self.manager.user:
            draw_text(surface, f"Player: {self.manager.user['username']}", 28, config.WHITE, (cx, 185))
        self.menu.draw(surface)