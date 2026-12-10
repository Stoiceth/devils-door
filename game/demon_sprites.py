import os
import pygame
from game import config

class DemonSpriteSystem:
    _sprites = None

    @classmethod
    def load(cls):
        if cls._sprites is not None:
            return cls._sprites

        cls._sprites = {"idle": [], "chase": [], "attack": [], "hit": [], "death": []}
        folder = "assets/demon"

        for state in cls._sprites.keys():
            i = 1
            while True:
                # Skip _0.png as it's a header
                path = os.path.join(folder, f"{state}_{i}.png")
                if os.path.exists(path):
                    img = pygame.image.load(path)
                    if pygame.display.get_init() and pygame.display.get_surface():
                        img = img.convert_alpha()
                    cls._sprites[state].append(img)
                    i += 1
                else:
                    break
            # Fallback if empty
            if not cls._sprites[state]:
                cls._sprites[state] = []

        return cls._sprites
