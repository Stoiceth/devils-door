from game.audio import audio
from game import config
from game.scene import Scene
from ui.level_select import LevelSelectScene
from ui.settings import SettingsScene
from ui.widgets import ButtonList, draw_text


# Main menu - the hub that opens the other screens.
class MenuScene(Scene):
    OPTIONS = ["Story Mode", "Custom Levels", "Settings", "Switch Player", "Quit"]

    def __init__(self, manager):
        super().__init__(manager)
        self.menu = ButtonList(self.OPTIONS, top=270)
        audio.play_music("default")

    def handle_event(self, event):
        choice = self.menu.handle_event(event)
        if choice is None:
            return
        option = self.OPTIONS[choice]
        if option == "Story Mode":
            self.manager.push(LevelSelectScene(self.manager, official=True))
        elif option == "Custom Levels":
            self.manager.push(LevelSelectScene(self.manager, official=False))
        elif option == "Settings":
            self.manager.push(SettingsScene(self.manager))
        elif option == "Switch Player":
            self.manager.user = None
            self.manager.pop()        # back to the profile screen
        elif option == "Quit":
            self.manager.clear()      # empty stack = game closes

    def draw(self, surface):
        surface.fill(config.DARK)
        cx = config.WIDTH // 2
        draw_text(surface, config.TITLE.upper(), 72, config.YELLOW, (cx, 110))
        if self.manager.user:
            draw_text(surface, f"Player: {self.manager.user['username']}", 28, config.WHITE, (cx, 185))
        self.menu.draw(surface)
