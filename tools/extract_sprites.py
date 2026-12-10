import pygame
import os

def extract_and_save_sprites():
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)

    file_path = "assets/player_sheet (2).jpg"
    sheet = pygame.image.load(file_path).convert()
    width, height = sheet.get_size()

    out_dir = "assets/player"
    os.makedirs(out_dir, exist_ok=True)

    # Convert sheet to Surface with SRCALPHA
    alpha_sheet = pygame.Surface((width, height), pygame.SRCALPHA)
    alpha_sheet.blit(sheet, (0, 0))

    # Make background (white/near white) transparent
    # Any pixel where R, G, B are all > 235 becomes transparent
    px_array = pygame.PixelArray(alpha_sheet)
    for x in range(width):
        for y in range(height):
            r, g, b, a = alpha_sheet.get_at((x, y))
            if r > 235 and g > 235 and b > 235:
                px_array[x, y] = (0, 0, 0, 0)
    del px_array # release lock

    # Helper to find tight bounding boxes of sprites in a region
    def extract_sprites_from_region(x_min, y_min, x_max, y_max, num_expected):
        region = alpha_sheet.subsurface(pygame.Rect(x_min, y_min, x_max - x_min, y_max - y_min))
        rw, rh = region.get_size()

        # Find non-empty columns
        cols = []
        for x in range(rw):
            has_pixel = False
            for y in range(rh):
                if region.get_at((x, y))[3] > 0: # alpha > 0
                    has_pixel = True
                    break
            if has_pixel:
                cols.append(x)

        # Split into sprite column groups
        groups = []
        if cols:
            curr = [cols[0]]
            for c in cols[1:]:
                if c - curr[-1] > 10: # gap between sprites
                    groups.append((curr[0], curr[-1]))
                    curr = [c]
                else:
                    curr.append(c)
            groups.append((curr[0], curr[-1]))

        print(f"Region ({x_min},{y_min}) found {len(groups)} groups (expected {num_expected})")

        sprites = []
        for min_x, max_x in groups:
            # Find tight Y bounds for this sprite
            min_y, max_y = rh, 0
            for x in range(min_x, max_x + 1):
                for y in range(rh):
                    if region.get_at((x, y))[3] > 0:
                        if y < min_y: min_y = y
                        if y > max_y: max_y = y
            if max_y >= min_y:
                sub = region.subsurface(pygame.Rect(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1))
                sprites.append(sub)

        return sprites

    # 1. IDLE (row Y: 110..400, X: 500..1500 -> 4 frames)
    idle_sprites = extract_sprites_from_region(500, 110, 1500, 400, 4)
    for i, spr in enumerate(idle_sprites):
        pygame.image.save(spr, os.path.join(out_dir, f"idle_{i}.png"))

    # 2. WALK (row Y: 430..680, X: 50..1500 -> 7 frames)
    walk_sprites = extract_sprites_from_region(50, 430, 1500, 680, 7)
    for i, spr in enumerate(walk_sprites):
        pygame.image.save(spr, os.path.join(out_dir, f"walk_{i}.png"))

    # 3. JUMP (row Y: 700..1000, X: 500..1500 -> 5 frames)
    # Note: Jump header "Jump Animation" is on the left (X: 39..519)
    jump_sprites = extract_sprites_from_region(520, 700, 1500, 1000, 5)
    for i, spr in enumerate(jump_sprites):
        pygame.image.save(spr, os.path.join(out_dir, f"jump_{i}.png"))

    print("Sprite extraction complete!")

if __name__ == "__main__":
    extract_and_save_sprites()
