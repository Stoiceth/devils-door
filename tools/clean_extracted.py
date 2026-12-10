import pygame
import os

def clean_extracted():
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)

    for folder in ["assets/player", "assets/demon"]:
        if not os.path.exists(folder): continue
        for fname in os.listdir(folder):
            if not fname.endswith(".png"): continue
            fpath = os.path.join(folder, fname)
            img = pygame.image.load(fpath).convert_alpha()
            w, h = img.get_size()

            # Check if image is mostly empty (less than 100 non-transparent pixels)
            non_empty = 0
            for x in range(w):
                for y in range(h):
                    if img.get_at((x, y))[3] > 10:
                        non_empty += 1

            if non_empty < 100:
                print(f"Removing empty/glitched frame: {fpath}")
                os.remove(fpath)
            else:
                # Trim transparent borders around the sprite
                bbox = img.get_bounding_rect()
                if bbox.width > 10 and bbox.height > 10:
                    trimmed = img.subsurface(bbox).copy()
                    pygame.image.save(trimmed, fpath)
                    print(f"Trimmed {fpath} to {trimmed.get_size()}")

if __name__ == "__main__":
    clean_extracted()
