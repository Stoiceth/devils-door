import pygame
from game import config
from game.audio import audio
from game.scene import Scene
from ui.widgets import button_row, draw_text

class SettingsScene(Scene):
    def __init__(self, manager):
        super().__init__(manager)
        self.back_buttons = button_row(["Back"], config.HEIGHT - 60, width=150)
        self.volume_buttons = button_row(["Music -", "Music +"], 220, width=150)
        self.sfx_buttons = button_row(["SFX -", "SFX +"], 340, width=150)
        self.reset_buttons = button_row(["Reset Defaults"], 420, width=200)

    def handle_event(self, event):
        for label, button in self.volume_buttons.items():
            if button.handle_event(event):
                audio.play_sfx("click")
                if label == "Music -":
                    audio.set_music_volume(max(0.0, audio.music_vol - 0.1))
                elif label == "Music +":
                    audio.set_music_volume(min(1.0, audio.music_vol + 0.1))
                return
        for label, button in self.sfx_buttons.items():
            if button.handle_event(event):
                audio.play_sfx("click")
                if label == "SFX -":
                    audio.set_sfx_volume(max(0.0, audio.sfx_vol - 0.1))
                elif label == "SFX +":
                    audio.set_sfx_volume(min(1.0, audio.sfx_vol + 0.1))
                return
        for label, button in self.reset_buttons.items():
            if button.handle_event(event):
                audio.play_sfx("click")
                audio.set_music_volume(0.8)
                audio.set_sfx_volume(1.0)
                return
        for label, button in self.back_buttons.items():
            if button.handle_event(event):
                audio.play_sfx("click")
                self.manager.pop()
                return

    def draw(self, surface):
        surface.fill(config.DARK)
        cx = config.WIDTH // 2
        draw_text(surface, "SETTINGS", 64, config.YELLOW, (cx, 80))
        draw_text(surface, f"Music Volume: {int(audio.music_vol * 100)}%", 28, config.WHITE, (cx, 150))
        draw_text(surface, f"SFX Volume: {int(audio.sfx_vol * 100)}%", 28, config.WHITE, (cx, 270))
        for button in self.volume_buttons.values():
            button.draw(surface)
        for button in self.sfx_buttons.values():
            button.draw(surface)
        for button in self.reset_buttons.values():
            button.draw(surface)
        for button in self.back_buttons.values():
            button.draw(surface)
