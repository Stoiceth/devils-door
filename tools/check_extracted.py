import pygame
import os

def check():
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    for fname in sorted(os.listdir("assets/player")):
        p = os.path.join("assets/player", fname)
        img = pygame.image.load(p)
        print(f"{fname}: {img.get_size()}")

if __name__ == "__main__":
    check()
