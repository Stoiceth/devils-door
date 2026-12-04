"""Starter levels, loaded into the database the first time the game runs.

RULES FOR DESIGNING A LEVEL
- Exactly 18 rows, each exactly 32 characters
- '#' = solid ground   '.' = empty   'S' = spawn (one)   'D' = door (one)
- Rows count from 0 (top) to 17 (bottom). Columns count from 0 (left) to 31 (right)
- Trap types:
    spike           x, y  (+ trigger_x to make it pop up)
    floor_collapse  x, y, width, height, trigger_x
    door_run        trigger_x, to_x
- Every level must be beaten by actually playing it before it is added
"""

EMPTY = "." * 32

LEVELS = [
    {
        "name": "Level 1 - Trust Issues",
        "tiles": [EMPTY] * 13 + [
            "........................###.....",
            EMPTY,
            "..S..........................D..",
            "############...#################",
            "############...#################",
        ],
        "traps": [
            {"type": "spike", "x": 7, "y": 15, "trigger_x": 5},
            {"type": "floor_collapse", "x": 16, "y": 16, "width": 3, "height": 2, "trigger_x": 17},
            {"type": "spike", "x": 21, "y": 15},
            {"type": "door_run", "trigger_x": 27, "to_x": 31},
        ],
    },
]