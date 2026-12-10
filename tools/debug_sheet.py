import pygame
import os

def debug():
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    sheet = pygame.image.load("assets/teen-hero-sprite-sheet.png")
    w, h = sheet.get_size()
    # sample some pixels around the center of the first box
    print("Sample pixel at (320, 200):", sheet.get_at((320, 200)))
    print("Sample pixel at (300, 180):", sheet.get_at((300, 180)))

if __name__ == "__main__":
    debug()
