from pathlib import Path

# Project root - every asset and database path is built from this,
# so the game runs no matter which folder it is started from.
ROOT = Path(__file__).resolve().parent.parent
# The one SQLite file holding all profiles, levels, runs and deaths.
DB_PATH = ROOT / "data" / "game.db"

TITLE = "Devil's Door"
# Window size in pixels (scaled fullscreen): 32 x 18 tiles of 30 px.
WIDTH, HEIGHT = 960, 540
FPS = 60
# Size of one grid cell in pixels - the unit for all level geometry.
TILE = 30            # 32 x 18 tiles fills 960 x 540
# Largest physics step allowed; a slow frame is clamped instead of
# letting the player jump across a wall.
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

# ====================================================================
# Player physics - shared by the player and the demon
# The demon uses the same gravity and jump so it moves like the player.
# ====================================================================
# Player physics (pixels and seconds)
PLAYER_W, PLAYER_H = 20, 26
# Horizontal walking speed in pixels per second.
MOVE_SPEED = 240
# Downward acceleration in pixels per second squared.
GRAVITY = 2000
# Upward speed at the start of a jump (~3.5 tiles high).
JUMP_SPEED = 650     # max jump height ~105px = 3.5 tiles
# Terminal fall speed - stops falls from accelerating forever.
MAX_FALL = 900
# You may still jump this long after walking off a ledge.
COYOTE_TIME = 0.10
# A jump pressed this early before landing is remembered.
JUMP_BUFFER = 0.10
