import pygame
import os

def process():
    pygame.init()
    # Create headless display
    pygame.display.set_mode((1, 1), pygame.HIDDEN)

    file_path = "assets/player_sheet (2).jpg"
    if not os.path.exists(file_path):
        print(f"Error: {file_path} not found")
        return

    sheet = pygame.image.load(file_path).convert()
    width, height = sheet.get_size()
    print(f"Sheet dimensions: {width}x{height}")

    # Let's check some pixels for background color (top-left)
    bg_color = sheet.get_at((0, 0))
    print(f"Background color detected at (0,0): {bg_color}")

    # Now let's try to detect the rows.
    # We can scan vertically and see where white space starts and ends.
    def is_mostly_bg(y):
        for x in range(0, width, 10): # sample every 10 pixels
            c = sheet.get_at((x, y))
            if abs(c[0]-bg_color[0]) > 20 or abs(c[1]-bg_color[1]) > 20 or abs(c[2]-bg_color[2]) > 20:
                return False
        return True

    rows = []
    in_row = False
    start_y = 0
    for y in range(height):
        mostly_bg = is_mostly_bg(y)
        if not mostly_bg and not in_row:
            in_row = True
            start_y = y
        elif mostly_bg and in_row:
            if y - start_y > 10: # minimum height for a row
                rows.append((start_y, y))
            in_row = False
    if in_row:
        rows.append((start_y, height))

    print(f"Detected {len(rows)} potential animation rows: {rows}")

if __name__ == "__main__":
    process()
