from functools import lru_cache

import pygame

from game import config
from game.audio import audio


@lru_cache(maxsize=32)
# Cached font factory - creating a font every frame is slow.
def get_font(size):
    # Cached: creating a font every frame is slow
    return pygame.font.Font(None, size)


# Draw text centered on a point.
def draw_text(surface, text, size, color, center):
    image = get_font(size).render(text, True, color)
    surface.blit(image, image.get_rect(center=center))


# Text input box - typing uses TEXTINPUT events, so Shift and layouts work.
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

    # Backspace deletes; printable text is appended up to max_len.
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

# Clickable button; handle_event returns True when it is clicked.
class Button:
    """Clickable button. handle_event returns True when clicked."""

    def __init__(self, label, center, size=(320, 48), font_size=32, enabled=True):
        self.label = label
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = center
        self.font_size = font_size
        self.hover = False
        self.enabled = enabled

    def handle_event(self, event):
        if not self.enabled:
            self.hover = False
            return False
        if event.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                audio.play_sfx("click")
                return True
        return False

    def draw(self, surface, highlight=None):
        if not self.enabled:
            pygame.draw.rect(surface, (40, 20, 20), self.rect, border_radius=8)
            pygame.draw.rect(surface, (90, 50, 50), self.rect, width=2, border_radius=8)
            draw_text(surface, self.label, self.font_size, (110, 80, 80), self.rect.center)
            return
        lit = self.hover if highlight is None else highlight
        bg = config.YELLOW if lit else (60, 30, 30)
        fg = config.DARK if lit else config.WHITE
        pygame.draw.rect(surface, bg, self.rect, border_radius=8)
        pygame.draw.rect(surface, config.YELLOW, self.rect, width=2, border_radius=8)
        draw_text(surface, self.label, self.font_size, fg, self.rect.center)


# Vertical list of buttons driven by mouse or keyboard.
class ButtonList:
    """Vertical list of buttons that works with both keyboard and mouse.
    Keyboard: Up/Down + Enter. Mouse: hover + click.
    handle_event returns the index of the chosen option, or None."""

    def __init__(self, labels, top, spacing=56, size=(320, 48)):
        cx = config.WIDTH // 2
        self.buttons = [Button(label, (cx, top + i * spacing), size) for i, label in enumerate(labels)]
        self.selected = 0

    def handle_event(self, event):
        n = len(self.buttons)
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % n
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % n
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                audio.play_sfx("click")
                return self.selected
            return None
        for i, button in enumerate(self.buttons):
            if button.handle_event(event):
                return i
            if event.type == pygame.MOUSEMOTION and button.hover:
                self.selected = i       # mouse and keyboard share one highlight
        return None

    def draw(self, surface):
        for i, button in enumerate(self.buttons):
            button.draw(surface, highlight=(i == self.selected))

# Lay out a row of buttons centered on the screen.
def button_row(labels, y, width=150, height=40, gap=12, font_size=26):
    """Buttons side by side, centered on the screen. Returns {label: Button}, in order."""
    total = len(labels) * width + (len(labels) - 1) * gap
    left = (config.WIDTH - total) // 2
    return {
        label: Button(label, (left + i * (width + gap) + width // 2, y),
                      size=(width, height), font_size=font_size)
        for i, label in enumerate(labels)
    }
