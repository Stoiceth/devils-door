import pygame
from game import config

# ====================================================================
# Demon sprites - loads each animation state once
# States: idle, chase, attack, hit, death. Cached and shared.
# ====================================================================
class DemonSpriteSystem:
    _sprites = None

    @classmethod
    # Load the numbered frames from assets/demon, skipping _0 (a header).
    def load(cls):
        if cls._sprites is not None:
            return cls._sprites

        cls._sprites = {"idle": [], "chase": [], "attack": [], "hit": [], "death": []}
        folder = config.ROOT / "assets" / "demon"

        for state in cls._sprites.keys():
            i = 1
            while True:
                # Skip _0.png as it's a header
                path = folder / f"{state}_{i}.png"
                if path.exists():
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
