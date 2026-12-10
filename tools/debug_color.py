import pygame
import os

def debug_color():
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    sheet = pygame.image.load("assets/teen-hero-sprite-sheet.png")
    # Let's inspect a pixel known to be on a grey border line.
    # We can search the first row for any non-white, non-black pixel.
    w, h = sheet.get_size()
    for y in range(h):
        for x in range(w):
            c = sheet.get_at((x, y))
            if c.r != 255 or c.g != 255 or c.b != 255:
                print(f"First non-white pixel at ({x},{y}): {c}")
                return

if __name__ == "__main__":
    debug_color()
