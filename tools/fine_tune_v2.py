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

    def crop_exact(x1, y1, x2, y2, filename):
        sub = alpha_sheet.subsurface(pygame.Rect(x1, y1, x2 - x1, y2 - y1))
        # Keep full frame size for consistent feet placement!
        # Do not use tight bounding box for animations where character moves/bounces.
        pygame.image.save(sub, os.path.join(out_dir, filename))
        print(f"Saved {filename} size {sub.get_size()}")

    # Clear directory
    for f in os.listdir(out_dir):
        os.remove(os.path.join(out_dir, f))

    # IDLE (4 frames) - Keep frame height fixed (380-130 = 250)
    crop_exact(500, 130, 680, 380, "idle_0.png")
    crop_exact(710, 130, 890, 380, "idle_1.png")
    crop_exact(920, 130, 1100, 380, "idle_2.png")
    crop_exact(1130, 130, 1310, 380, "idle_3.png")

    # WALK (7 frames) - Keep frame height fixed (680-430 = 250)
    crop_exact(50, 430, 230, 680, "walk_0.png")
    crop_exact(250, 430, 430, 680, "walk_1.png")
    crop_exact(450, 430, 630, 680, "walk_2.png")
    crop_exact(650, 430, 830, 680, "walk_3.png")
    crop_exact(850, 430, 1030, 680, "walk_4.png")
    crop_exact(1050, 430, 1230, 680, "walk_5.png")
    crop_exact(1250, 430, 1450, 680, "walk_6.png")

    # JUMP (5 frames) - Keep frame height fixed (980-720 = 260)
    crop_exact(520, 720, 700, 980, "jump_0.png")
    crop_exact(720, 720, 900, 980, "jump_1.png")
    crop_exact(920, 720, 1100, 980, "jump_2.png")
    crop_exact(1120, 720, 1300, 980, "jump_3.png")
    crop_exact(1320, 720, 1500, 980, "jump_4.png")

if __name__ == "__main__":
    fine_tune()
