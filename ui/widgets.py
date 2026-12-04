from functools import lru_cache

import pygame

from game import config


@lru_cache(maxsize=32)
def get_font(size):
    # Cached: creating a font every frame is slow
    return pygame.font.Font(None, size)


def draw_text(surface, text, size, color, center):
    image = get_font(size).render(text, True, color)
    surface.blit(image, image.get_rect(center=center))


class TextInput:
    """Single-line text box. Typing uses TEXTINPUT events (handles Shift,
    symbols and other keyboard layouts correctly); Backspace uses KEYDOWN."""

    def __init__(self, label, rect, max_len=20, password=False):
        self.label = label
        self.rect = pygame.Rect(rect)
        self.max_len = max_len
        self.password = password
        self.text = ""
        self.active = False

    def handle_event(self, event):
        if not self.active:
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        elif event.type == pygame.TEXTINPUT:
            for ch in event.text:
                if ch.isprintable() and len(self.text) < self.max_len:
                    self.text += ch

    def draw(self, surface):
        draw_text(surface, self.label, 24, config.WHITE, (self.rect.centerx, self.rect.top - 16))
        border = config.YELLOW if self.active else config.WHITE
        pygame.draw.rect(surface, (20, 10, 10), self.rect, border_radius=6)
        pygame.draw.rect(surface, border, self.rect, width=2, border_radius=6)

        shown = "*" * len(self.text) if self.password else self.text
        blink = self.active and pygame.time.get_ticks() // 500 % 2 == 0
        image = get_font(30).render(shown + ("|" if blink else ""), True, config.WHITE)

        # If the text is wider than the box, show only its right end
        max_w = self.rect.width - 20
        area = pygame.Rect(max(0, image.get_width() - max_w), 0, max_w, image.get_height())
        surface.blit(image, (self.rect.left + 10, self.rect.centery - image.get_height() // 2), area)