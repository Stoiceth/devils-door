import pygame
from game import config
from pathlib import Path

class AudioManager:
    def __init__(self):
        pygame.mixer.init()
        self.music_vol = 0.8
        self.sfx_vol = 1.0
        self.sfx = {}
        self.load_sfx()

    def load_sfx(self):
        sfx_dir = Path("assets/audio/sfx")
        for file in sfx_dir.glob("*.mp3"):
            sound = pygame.mixer.Sound(str(file))
            sound.set_volume(self.sfx_vol)
            self.sfx[file.stem] = sound

    def play_sfx(self, name):
        if name in self.sfx:
            self.sfx[name].play()

    def play_music(self, path, loops=-1, volume=0.8):
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play(loops)
        except pygame.error:
            pass

    def stop_music(self):
        pygame.mixer.music.stop()

    def set_music_volume(self, volume):
        self.music_vol = volume
        pygame.mixer.music.set_volume(volume)

    def set_sfx_volume(self, volume):
        self.sfx_vol = volume
        for sound in self.sfx.values():
            sound.set_volume(volume)
