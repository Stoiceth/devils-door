from functools import lru_cache

import pygame


@lru_cache(maxsize=32)
def get_font(size):
    # Cached: creating a font every frame is slow
    return pygame.font.Font(None, size)


def draw_text(surface, text, size, color, center):
    image = get_font(size).render(text, True, color)
    surface.blit(image, image.get_rect(center=center))