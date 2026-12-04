"""Copy every level in data/game.db into game/levels_seed.py so it can be committed."""
import pprint

from db.database import Database
from game import config


def main():
    db = Database(config.DB_PATH)
    levels = [db.get_level(item["id"]) for item in db.list_levels()]
    db.close()
    for level in levels:
        level.pop("id")   # ids are assigned fresh when seeding

    path = config.ROOT / "game" / "levels_seed.py"
    path.write_text(
        '"""Starter levels, exported from the level editor. Loaded into an empty database."""\n\n'
        "LEVELS = " + pprint.pformat(levels, width=100, sort_dicts=False) + "\n",
        encoding="utf-8",
    )
    print(f"Exported {len(levels)} levels to {path}")


if __name__ == "__main__":
    main()