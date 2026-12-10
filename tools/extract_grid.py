import pygame
import os

def extract_grid():
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)

    def process(filename, out_folder, rows_config):
        path = os.path.join("assets", filename)
        if not os.path.exists(path): return

        sheet = pygame.image.load(path).convert_alpha()
        w, h = sheet.get_size()
        os.makedirs(out_folder, exist_ok=True)

        for f in os.listdir(out_folder):
            os.remove(os.path.join(out_folder, f))

        # The images look like a grid of roughly 120x120 or 150x150 cells, or we can just scan for bounding boxes of non-white connected components.
        # Let's find all connected components of non-white pixels!
        # Since each sprite is inside its own white box with a grey border, we can find bounding boxes of all objects.

        # Let's create a binary mask where True = non-white pixel
        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            for x in range(w):
                c = sheet.get_at((x, y))
                # If not pure white background (255,255,255) and not light grey border (around 220-245)
                # Actually, let's treat anything that is NOT pure white (255,255,255) as content.
                if c.r < 252 or c.g < 252 or c.b < 252:
                    mask.set_at((x, y), (255, 255, 255, 255))
                else:
                    mask.set_at((x, y), (0, 0, 0, 0))

        # We can find bounding boxes of connected components
        # Or simpler: since the user provided clean boxed sprites in a grid, let's find the grid spacing.
        # Let's inspect horizontal projection (sum of non-white pixels per column)
        col_sums = [0] * w
        for x in range(w):
            col_sum = 0
            for y in range(h):
                if mask.get_at((x, y))[3] > 0:
                    col_sum += 1
            col_sums[x] = col_sum

        # Find vertical projection (sum per row)
        row_sums = [0] * h
        for y in range(h):
            row_sum = 0
            for x in range(w):
                if mask.get_at((x, y))[3] > 0:
                    row_sum += 1
            row_sums[y] = row_sum

        # Find row bands (where row_sum > 10)
        row_bands = []
        in_band = False
        start_y = 0
        for y in range(h):
            if row_sums[y] > 20 and not in_band:
                in_band = True
                start_y = y
            elif row_sums[y] <= 20 and in_band:
                if y - start_y > 30: # minimum height of a sprite row
                    row_bands.append((start_y, y))
                in_band = False
        if in_band:
            row_bands.append((start_y, h))

        print(f"{filename}: Detected {len(row_bands)} row bands: {row_bands}")

        for r_idx, (y1, y2) in enumerate(row_bands):
            if r_idx >= len(rows_config): break
            anim_name = rows_config[r_idx]

            # Find individual sprites within this row band by scanning X where col_sums > 5
            sprites_in_row = []
            in_sprite = False
            start_x = 0
            for x in range(w):
                # check if this column has content within y1..y2
                has_col = any(mask.get_at((x, y))[3] > 0 for y in range(y1, y2))
                if has_col and not in_sprite:
                    in_sprite = True
                    start_x = x
                elif not has_col and in_sprite:
                    if x - start_x > 25: # minimum sprite width
                        sprites_in_row.append((start_x, x))
                    in_sprite = False
            if in_sprite:
                sprites_in_row.append((start_x, w))

            print(f"  Row {r_idx} ({anim_name}): found {len(sprites_in_row)} sprites")

            for s_idx, (sx1, sx2) in enumerate(sprites_in_row):
                # Crop with a slight padding or exact box
                sub = sheet.subsurface(pygame.Rect(sx1 - 2, y1 - 2, (sx2 - sx1) + 4, (y2 - y1) + 4)).copy()

                # Make white background transparent
                pa = pygame.PixelArray(sub)
                pa.replace((255, 255, 255), (0, 0, 0, 0), distance=0.05)
                # Also remove the grey border color if captured
                # Let's replace any light grey (230-245) with transparent
                for xx in range(sub.get_width()):
                    for yy in range(sub.get_height()):
                        color = sub.get_at((xx, yy))
                        if 220 <= color.r <= 250 and 220 <= color.g <= 250 and 220 <= color.b <= 250:
                            sub.set_at((xx, yy), (0, 0, 0, 0))
                del pa

                fname = f"{anim_name}_{s_idx}.png"
                pygame.image.save(sub, os.path.join(out_folder, fname))

    process("teen-hero-sprite-sheet.png", "assets/player", ["idle", "walk", "jump"])
    process("demon-sprite-sheet.png", "assets/demon", ["idle", "chase", "attack", "hit", "death"])
    print("Grid extraction completed!")

if __name__ == "__main__":
    extract_grid()
