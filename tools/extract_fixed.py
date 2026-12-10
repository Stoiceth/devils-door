import pygame
import os

def extract():
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)

    def process_sheet(filename, out_folder, rows_config):
        path = os.path.join("assets", filename)
        if not os.path.exists(path): return

        sheet = pygame.image.load(path).convert_alpha()
        w, h = sheet.get_size()
        os.makedirs(out_folder, exist_ok=True)

        # Clear folder first
        for f in os.listdir(out_folder):
            os.remove(os.path.join(out_folder, f))

        # We'll scan for ANY non-white pixel to find the boxes.
        # Once we find a non-white pixel, we check if it belongs to a border.
        visited = set()
        boxes = []

        for y in range(h):
            for x in range(w):
                if (x, y) in visited: continue
                c = sheet.get_at((x, y))
                # Border is greyish/not white.
                # Character is also not white.
                # Let's find the rectangle by scanning right and down from the first non-white pixel of a border.
                if 230 <= c.r <= 250 and 230 <= c.g <= 250 and 230 <= c.b <= 250 and c.r == c.g == c.b:
                    # Found a potential top-left of a box border
                    # Find width
                    bw = 0
                    while x + bw < w and 230 <= sheet.get_at((x + bw, y)).r <= 250:
                        bw += 1
                    # Find height
                    bh = 0
                    while y + bh < h and 230 <= sheet.get_at((x, y + bh)).r <= 250:
                        bh += 1

                    if bw > 50 and bh > 50:
                        # Found a box!
                        boxes.append(pygame.Rect(x, y, bw, bh))
                        # Mark area as visited
                        for vy in range(y, y + bh):
                            for vx in range(x, x + bw):
                                visited.add((vx, vy))

        # Filter out overlapping boxes or very small ones
        boxes = [b for b in boxes if b.width < 500 and b.height < 500]

        # Group into rows
        rows = []
        if boxes:
            boxes.sort(key=lambda r: (r.y, r.x))
            curr_row = [boxes[0]]
            for b in boxes[1:]:
                if abs(b.y - curr_row[0].y) < 50:
                    curr_row.append(b)
                else:
                    rows.append(sorted(curr_row, key=lambda r: r.x))
                    curr_row = [b]
            rows.append(sorted(curr_row, key=lambda r: r.x))

        print(f"{filename}: Found {len(boxes)} boxes in {len(rows)} rows.")

        for i, row in enumerate(rows):
            if i < len(rows_config):
                anim_name = rows_config[i]
                for j, box in enumerate(row):
                    # Inner content
                    inner = box.inflate(-2, -2)
                    sprite = sheet.subsurface(inner).copy()

                    # Transparent background (white -> transparent)
                    pa = pygame.PixelArray(sprite)
                    pa.replace((255, 255, 255), (0, 0, 0, 0), distance=0.08)
                    del pa

                    # Tight crop the actual character inside the box
                    # (removes empty space while keeping relative alignment if possible)
                    # Actually, better keep consistent size for now to avoid jitter.
                    # BUT the user mentioned "feet in ground" bug.
                    # Let's find the bottom-most pixel and use that as anchor.

                    fname = f"{anim_name}_{j}.png"
                    pygame.image.save(sprite, os.path.join(out_folder, fname))

    hero_rows = ["idle", "walk", "jump"]
    demon_rows = ["idle", "chase", "attack", "hit", "death"]

    process_sheet("teen-hero-sprite-sheet.png", "assets/player", hero_rows)
    process_sheet("demon-sprite-sheet.png", "assets/demon", demon_rows)

if __name__ == "__main__":
    extract()
