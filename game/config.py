from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "game.db"

TITLE = "Devil's Door"
WIDTH, HEIGHT = 960, 540
FPS = 60
TILE = 30            # 32 x 18 tiles fills 960 x 540
MAX_DT = 0.05        # cap frame time so physics never "teleports"

# Colors
BG = (220, 90, 50)
YELLOW = (250, 200, 50)
DARK = (40, 20, 20)
WHITE = (255, 255, 255)
RED = (255, 90, 90)
GREEN = (120, 230, 120)
GREY = (130, 130, 130)
PURPLE = (170, 80, 220)

# Player physics (pixels and seconds)
PLAYER_W, PLAYER_H = 20, 26
MOVE_SPEED = 240
GRAVITY = 2000
JUMP_SPEED = 650     # max jump height ~105px = 3.5 tiles
MAX_FALL = 900
COYOTE_TIME = 0.10
JUMP_BUFFER = 0.10