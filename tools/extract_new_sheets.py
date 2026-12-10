import pygame
import os

def extract():
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)

    def process_sheet(filename, out_folder, rows_config):
        path = os.path.join("assets", filename)
        if not os.path.exists(path):
            print(f"Skipping {filename}: not found")
            return

        sheet = pygame.image.load(path).convert_alpha()
        w, h = sheet.get_size()
        print(f"Processing {filename} ({w}x{h})...")

        os.makedirs(out_folder, exist_ok=True)

        # Detect the grey box color. It's the light grey borders.
        # Based on visual, it's around (238, 238, 238).
        # We'll scan and find all closed rectangles.

        # Actually, since the layout is fairly regular, let's use a simpler heuristic:
        # 1. Find all pixels that are "border-ish" (light grey).
        # 2. Use flood fill or similar to find the connected components of the WHITE interiors of these boxes.

        # Better: Scan for the specific grey color (238, 238, 238) or similar.
        # Let's find the first occurrence of a light grey pixel that isn't white.
        box_color = None
        for y in range(h):
            for x in range(w):
                c = sheet.get_at((x, y))
                # Light grey border is usually slightly darker than white background
                if 200 <= c.r <= 245 and 200 <= c.g <= 245 and 200 <= c.b <= 245:
                    if c.r == c.g == c.b: # usually greyscale
                        box_color = c
                        break
            if box_color: break

        if not box_color:
            box_color = (231, 231, 231, 255) # Fallback common color
            print(f"Box color not detected, using fallback {box_color}")
        else:
            print(f"Detected box border color: {box_color}")

        # Find all rectangles of this color
        # We'll use a simple scanline approach to find the top-left of each box
        boxes = []
        visited = set()

        for y in range(h):
            for x in range(w):
                if (x, y) in visited: continue
                c = sheet.get_at((x, y))
                if c == box_color:
                    # Found a top-left corner or edge.
                    # Trace the rectangle.
                    # Find width
                    bw = 0
                    while x + bw < w and sheet.get_at((x + bw, y)) == box_color:
                        bw += 1
                    # Find height
                    bh = 0
                    while y + bh < h and sheet.get_at((x, y + bh)) == box_color:
                        bh += 1

                    if bw > 20 and bh > 20:
                        # Validate it's a box (check bottom and right edges)
                        if (sheet.get_at((x + bw - 1, y + bh - 1)) == box_color):
                            boxes.append(pygame.Rect(x, y, bw, bh))
                            # Mark as visited
                            for vy in range(y, y + bh):
                                for vx in range(x, x + bw):
                                    visited.add((vx, vy))

        print(f"Found {len(boxes)} boxes.")

        # Sort boxes by Y then X
        boxes.sort(key=lambda r: (r.y // 50, r.x)) # divide Y by 50 to group rows

        # Group into rows based on Y
        rows = []
        if boxes:
            curr_row = [boxes[0]]
            for b in boxes[1:]:
                if abs(b.centery - curr_row[0].centery) < 50:
                    curr_row.append(b)
                else:
                    rows.append(sorted(curr_row, key=lambda r: r.x))
                    curr_row = [b]
            rows.append(sorted(curr_row, key=lambda r: r.x))

        print(f"Grouped into {len(rows)} rows.")

        # Map rows to animations
        for i, row in enumerate(rows):
            if i < len(rows_config):
                anim_name = rows_config[i]
                for j, box in enumerate(row):
                    # Crop content INSIDE the box (1px border)
                    inner = box.inflate(-2, -2)
                    sprite = sheet.subsurface(inner).copy()

                    # Make the background of this sprite transparent
                    # The character background inside the box is white (255, 255, 255)
                    pa = pygame.PixelArray(sprite)
                    pa.replace((255, 255, 255), (0, 0, 0, 0), distance=0.05) # replace white with transparency
                    del pa

                    fname = f"{anim_name}_{j}.png"
                    pygame.image.save(sprite, os.path.join(out_folder, fname))
                    # print(f"Saved {fname}")

    # Configuration for sheets
    hero_rows = ["idle", "walk", "jump"]
    demon_rows = ["idle", "chase", "attack", "hit", "death"]

    # Process Hero
    process_sheet("teen-hero-sprite-sheet.png", "assets/player", hero_rows)
    # Process Demon
    process_sheet("demon-sprite-sheet.png", "assets/demon", demon_rows)

    print("Extraction complete!")

if __name__ == "__main__":
    extract()
