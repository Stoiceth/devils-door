import pygame
import os

def fine_tune():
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

    # In image player_sheet (2).jpg:
    # Top banners are red headers like "Idle Animation" at Y: ~40..90.
    # The actual character sprites start below the banner!

    # Let's define exact bounding boxes for each character pose:
    # 1. Idle: Y: 130..380.
    # The 4 idle frames are located horizontally at X:
    # Frame 0: 500..680
    # Frame 1: 710..890
    # Frame 2: 920..1100
    # Frame 3: 1130..1310

    def crop_exact(x1, y1, x2, y2, filename):
        sub = alpha_sheet.subsurface(pygame.Rect(x1, y1, x2 - x1, y2 - y1))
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
        if has_content:
            tight = sub.subsurface(pygame.Rect(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1))
            pygame.image.save(tight, os.path.join(out_dir, filename))
            print(f"Saved {filename} size {tight.get_size()}")

    # Clear directory
    for f in os.listdir(out_dir):
        os.remove(os.path.join(out_dir, f))

    # IDLE (4 frames)
    crop_exact(500, 130, 680, 380, "idle_0.png")
    crop_exact(710, 130, 890, 380, "idle_1.png")
    crop_exact(920, 130, 1100, 380, "idle_2.png")
    crop_exact(1130, 130, 1310, 380, "idle_3.png")

    # WALK (7 frames)
    # Row Y: 430..680
    # Walk X bounds:
    crop_exact(50, 430, 230, 680, "walk_0.png")
    crop_exact(250, 430, 430, 680, "walk_1.png")
    crop_exact(450, 430, 630, 680, "walk_2.png")
    crop_exact(650, 430, 830, 680, "walk_3.png")
    crop_exact(850, 430, 1030, 680, "walk_4.png")
    crop_exact(1050, 430, 1230, 680, "walk_5.png")
    crop_exact(1250, 430, 1450, 680, "walk_6.png")

    # JUMP (5 frames)
    # Row Y: 720..980
    # Note header "Jump Animation" is X: 39..519
    crop_exact(520, 720, 700, 980, "jump_0.png")
    crop_exact(720, 720, 900, 980, "jump_1.png")
    crop_exact(920, 720, 1100, 980, "jump_2.png")
    crop_exact(1120, 720, 1300, 980, "jump_3.png")
    crop_exact(1320, 720, 1500, 980, "jump_4.png")

if __name__ == "__main__":
    fine_tune()
