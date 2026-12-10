import pygame
import os

def extract_all():
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)

    file_path = "assets/player_sheet (2).jpg"
    sheet = pygame.image.load(file_path).convert()
    width, height = sheet.get_size()

    alpha_sheet = pygame.Surface((width, height), pygame.SRCALPHA)
    alpha_sheet.blit(sheet, (0, 0))

    px_array = pygame.PixelArray(alpha_sheet)
    for x in range(width):
        for y in range(height):
            r, g, b, a = alpha_sheet.get_at((x, y))
            if r > 235 and g > 235 and b > 235:
                px_array[x, y] = (0, 0, 0, 0)
    del px_array

    out_dir = "assets/player"
    os.makedirs(out_dir, exist_ok=True)

    # Let's extract fixed-width columns per row because character sheets have uniform grid spacing!
    # Row 1: Idle (Y: 100 to 380, X starts around 40, 4 items)
    # Row 2: Walk (Y: 410 to 680, X starts around 40, 7 items)
    # Row 3: Jump (Y: 700 to 1000, X starts around 40, 5 items)

    def extract_grid_row(y_start, y_end, x_start, count, prefix):
        # Estimate stride width based on total span / count
        # Let's measure each frame precisely
        for i in range(count):
            # We can crop a generous box around each expected sprite slot
            box_w = 210
            box_h = y_end - y_start
            x = x_start + i * box_w

            sub = alpha_sheet.subsurface(pygame.Rect(x, y_start, box_w, box_h))

            # Find tight non-empty bounding box within sub
            sw, sh = sub.get_size()
            min_x, max_x, min_y, max_y = sw, 0, sh, 0
            has_content = False
            for sx in range(sw):
                for sy in range(sh):
                    if sub.get_at((sx, sy))[3] > 0:
                        has_content = True
                        if sx < min_x: min_x = sx
                        if sx > max_x: max_x = sx
                        if sy < min_y: min_y = sy
                        if sy > max_y: max_y = sy

            if has_content and (max_x - min_x > 10) and (max_y - min_y > 10):
                tight = sub.subsurface(pygame.Rect(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1))
                pygame.image.save(tight, os.path.join(out_dir, f"{prefix}_{i}.png"))
                print(f"Saved {prefix}_{i}.png")

    print("Extracting Idle...")
    extract_grid_row(110, 390, 40, 4, "idle")

    print("Extracting Walk...")
    extract_grid_row(410, 680, 40, 7, "walk")

    print("Extracting Jump...")
    extract_grid_row(700, 1000, 40, 5, "jump")

if __name__ == "__main__":
    extract_all()
