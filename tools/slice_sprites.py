import pygame
import os

def slice_sprites():
    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)

    file_path = "assets/player_sheet (2).jpg"
    sheet = pygame.image.load(file_path).convert()
    width, height = sheet.get_size()
    bg_color = (253, 253, 253)

    out_dir = "assets/player"
    os.makedirs(out_dir, exist_ok=True)

    # Defined row Y ranges based on previous inspection
    # Idle: ~87..424
    # Walk: ~425..673
    # Jump: ~684..990

    # Function to find sprite bounding boxes in a given Y range
    def find_sprites_in_row(y_min, y_max):
        # Create a mask for non-background pixels in this row
        non_bg_cols = []
        for x in range(width):
            has_pixel = False
            for y in range(y_min, y_max):
                c = sheet.get_at((x, y))
                # Check if it's significantly different from near-white BG
                if c[0] < 240 or c[1] < 240 or c[2] < 240:
                    has_pixel = True
                    break
            if has_pixel:
                non_bg_cols.append(x)

        # Group contiguous columns into sprite bounding boxes
        sprites = []
        if not non_bg_cols:
            return sprites

        start_x = non_bg_cols[0]
        prev_x = non_bg_cols[0]
        for x in non_bg_cols[1:]:
            if x - prev_x > 15: # gap between sprites
                if prev_x - start_x > 20: # min sprite width
                    sprites.append((start_x, prev_x))
                start_x = x
            prev_x = x
        if prev_x - start_x > 20:
            sprites.append((start_x, prev_x))

        return sprites

    # Row ranges:
    # Row 1: Idle (skip title text on left if any)
    idle_boxes = find_sprites_in_row(100, 360)
    print(f"Idle sprite X ranges: {idle_boxes}")

    walk_boxes = find_sprites_in_row(430, 670)
    print(f"Walk sprite X ranges: {walk_boxes}")

    jump_boxes = find_sprites_in_row(700, 980)
    print(f"Jump sprite X ranges: {jump_boxes}")

if __name__ == "__main__":
    slice_sprites()
