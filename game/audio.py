import json
import pygame
from pathlib import Path

class AudioManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AudioManager, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance

    def __init__(self):
        if self.initialized:
            return
        pygame.mixer.init()
        self.settings_path = Path(__file__).resolve().parent.parent / "data" / "audio_settings.json"
        self.music_vol, self.sfx_vol = 0.8, 1.0
        if self.settings_path.exists():
            with open(self.settings_path, "r") as f:
                data = json.load(f)
                self.music_vol = data.get("music_vol", 0.8)
                self.sfx_vol = data.get("sfx_vol", 1.0)
        self.sfx = {}
        self.current_music = None
        self.load_sfx()
        self.initialized = True

    def save_settings(self):
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.settings_path, "w") as f:
            json.dump({"music_vol": self.music_vol, "sfx_vol": self.sfx_vol}, f)

    def load_sfx(self):
        audio_dir = Path(__file__).resolve().parent.parent / "assets" / "audio"
        sfx_files = {
            "click": "Button Click.mp3",
            "jump": "Player Jump.mp3",
            "walk": "Player Walk.mp3",
            "death": "Player Died.mp3",
            "win": "Level beat.mp3",
            "attack": "Demon attack.mp3",
            "cannon_shoot": "Cannon Shooting.mp3",
            "bomb_explode": "Bomb Explosion.mp3"
        }
        for key, filename in sfx_files.items():
            path = audio_dir / filename
            if path.exists():
                try:
                    sound = pygame.mixer.Sound(str(path))
                    sound.set_volume(self.sfx_vol)
                    self.sfx[key] = sound
                except Exception:
                    pass

    def play_sfx(self, name):
        if name in self.sfx:
            self.sfx[name].play()

    def play_music(self, name, loops=-1, fade_ms=500):
        audio_dir = Path(__file__).resolve().parent.parent / "assets" / "audio"
        music_paths = {
            "default": audio_dir / "Default BG Music.mp3",
            "story": audio_dir / "music" / "BG On Game.ogg",
            "custom": audio_dir / "music" / "custom_level.ogg",
            "demon": audio_dir / "music" / "demon_level.ogg"
        }
        path = music_paths.get(name)
        if not path or not path.exists():
            return
        if self.current_music == name and pygame.mixer.music.get_busy():
            return
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(self.music_vol)
            pygame.mixer.music.play(loops, fade_ms=fade_ms)
            self.current_music = name
        except Exception:
            pass

    def stop_music(self, fade_ms=300):
        pygame.mixer.music.fadeout(fade_ms)
        self.current_music = None

    def pause_music(self):
        pygame.mixer.music.pause()

    def unpause_music(self):
        pygame.mixer.music.unpause()

    def set_music_volume(self, volume):
        self.music_vol = volume
        pygame.mixer.music.set_volume(volume)
        self.save_settings()

    def set_sfx_volume(self, volume):
        self.sfx_vol = volume
        for sound in self.sfx.values():
            sound.set_volume(volume)
        self.save_settings()

    def is_demon_level(self, level_name):
        return "demon" in level_name.lower()

# Global instance
audio = AudioManager()
