"""
Database viewer - show the tables and rows of the game's SQLite database.

Usage (from the project folder):
    python tools/view_db.py              # every table, first 10 rows each
    python tools/view_db.py levels       # one table, first 10 rows
    python tools/view_db.py levels 50    # one table, first 50 rows
    python tools/view_db.py --schema     # only the CREATE TABLE statements

This opens the SAME file the game uses (data/game.db, read-only mode),
so rows you add while playing show up here the next time you run it.
"""

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "game.db"

DEFAULT_LIMIT = 10
# Long values (level layouts are JSON) are cut so rows still fit on screen.
MAX_CELL = 38


def fit(value, width):
    """One cell, cut to `width` characters and padded with spaces."""
    text = "NULL" if value is None else str(value)
    text = text.replace("\n", " ")
    if len(text) > MAX_CELL:
        text = text[: MAX_CELL - 3] + "..."
    return text.ljust(width)


def show_table(conn, name, limit):
    """Print one table: its schema, row count and the first `limit` rows."""
    schema = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()[0]
    total = conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    rows = conn.execute(f'SELECT * FROM "{name}" LIMIT ?', (limit,)).fetchall()

    print()
    print("=" * 78)
    print(f" TABLE: {name}   ({total} row{'s' if total != 1 else ''} saved)")
    print("=" * 78)
    print(schema.strip())
    if not rows:
        print("\n  (empty)")
        return
    headers = [d[0] for d in conn.execute(f'SELECT * FROM "{name}" LIMIT 0').description]
    widths = [len(h) for h in headers]
    for row in rows:
        for i, value in enumerate(row):
            widths[i] = max(widths[i], len(fit(value, 0)))
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    print()
    print(line)
    print("|" + "|".join(f" {h.ljust(w)} " for h, w in zip(headers, widths)) + "|")
    print(line)
    for row in rows:
        print("|" + "|".join(f" {fit(v, w)} " for v, w in zip(row, widths)) + "|")
    print(line)
    if total > len(rows):
        print(f"  ... {total - len(rows)} more row(s) - run: python tools/view_db.py {name} {total}")


def main():
    args = sys.argv[1:]
    schema_only = "--schema" in args
    args = [a for a in args if a != "--schema"]
    name = args[0] if args else None
    limit = int(args[1]) if len(args) > 1 else DEFAULT_LIMIT

    if not DB_PATH.exists():
        print(f"No database yet: {DB_PATH}")
        print("Run the game once (python main.py) - it creates the database on startup.")
        return

    # Read-only: the viewer can never change or lock the game's data.
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        if name is not None and name not in tables:
            print(f"Unknown table '{name}'. Pick one of: {', '.join(tables)}")
            return
        print(f"Database: {DB_PATH}")
        print(f"Tables  : {', '.join(tables)}")
        for table in ([name] if name else tables):
            if schema_only:
                print()
                print(conn.execute(
                    "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?",
                    (table,)).fetchone()[0].strip())
            else:
                show_table(conn, table, limit)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
