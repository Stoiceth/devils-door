import json
import re
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS levels (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    author_id   INTEGER REFERENCES users(id) ON DELETE SET NULL,
    layout      TEXT NOT NULL,
    order_index INTEGER NOT NULL DEFAULT 0,
    official    INTEGER NOT NULL DEFAULT 0 CHECK (official IN (0, 1)),
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS traps (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    level_id INTEGER NOT NULL REFERENCES levels(id) ON DELETE CASCADE,
    type     TEXT NOT NULL,
    params   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    level_id  INTEGER NOT NULL REFERENCES levels(id) ON DELETE CASCADE,
    deaths    INTEGER NOT NULL DEFAULT 0,
    time_ms   INTEGER NOT NULL DEFAULT 0,
    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
    played_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS deaths (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    x      REAL NOT NULL,
    y      REAL NOT NULL,
    cause  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_traps_level ON traps(level_id);
CREATE INDEX IF NOT EXISTS idx_runs_level  ON runs(level_id);
CREATE INDEX IF NOT EXISTS idx_deaths_run  ON deaths(run_id);
"""

NAME_RE = re.compile(r"^[A-Za-z0-9_\- ]{2,16}$")


def clean_name(name):
    """Trim and collapse spaces: '  Zeth   M ' -> 'Zeth M'."""
    return " ".join(name.split())


class Database:
    """All SQL in the project lives here. Every method raises ValueError with a
    message the UI can show directly. Every query uses ? parameters, so user
    input can never change the SQL itself (no SQL injection)."""

    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")   # SQLite ignores FKs without this
        self.conn.executescript(SCHEMA)
        self._migrate()

    def close(self):
        self.conn.close()

    def _columns(self, table):
        # table is always a constant from this file, never user input
        return {row["name"] for row in self.conn.execute(f"PRAGMA table_info({table})")}

    def _migrate(self):
        """Upgrade databases made by older versions of the game."""
        with self.conn:
            if "official" not in self._columns("levels"):
                self.conn.execute("ALTER TABLE levels ADD COLUMN official INTEGER NOT NULL DEFAULT 0")
            for old in ("password_hash", "salt"):          # accounts became profiles
                if old in self._columns("users"):
                    self.conn.execute(f"ALTER TABLE users DROP COLUMN {old}")

    # ---------------- players ----------------

    @staticmethod
    def _check_name(name):
        name = clean_name(name)
        if not NAME_RE.match(name):
            raise ValueError("Name: 2-16 letters, numbers, spaces, _ or -")
        return name

    def create_player(self, name):
        name = self._check_name(name)
        try:
            with self.conn:
                cur = self.conn.execute("INSERT INTO users (username) VALUES (?)", (name,))
        except sqlite3.IntegrityError:
            raise ValueError("That name is already taken") from None
        return cur.lastrowid

    def list_players(self):
        rows = self.conn.execute("SELECT id, username FROM users ORDER BY username COLLATE NOCASE")
        return [dict(r) for r in rows]

    def rename_player(self, player_id, new_name):
        new_name = self._check_name(new_name)
        try:
            with self.conn:
                cur = self.conn.execute(
                    "UPDATE users SET username = ? WHERE id = ?", (new_name, player_id))
        except sqlite3.IntegrityError:
            raise ValueError("That name is already taken") from None
        if cur.rowcount == 0:
            raise ValueError("Player not found")

    def delete_player(self, player_id):
        with self.conn:
            self.conn.execute("DELETE FROM users WHERE id = ?", (player_id,))

    # ---------------- levels ----------------

    @staticmethod
    def _check_level(data):
        if not str(data.get("name", "")).strip():
            raise ValueError("Level needs a name")
        tiles = data.get("tiles")
        if not tiles or any(len(row) != len(tiles[0]) for row in tiles):
            raise ValueError("All tile rows must have the same length")

    def _insert_traps(self, level_id, traps):
        self.conn.executemany(
            "INSERT INTO traps (level_id, type, params) VALUES (?, ?, ?)",
            [(level_id, t["type"], json.dumps({k: v for k, v in t.items() if k != "type"}))
             for t in traps],
        )

    def list_levels(self, official):
        rows = self.conn.execute(
            "SELECT id, name FROM levels WHERE official = ? ORDER BY order_index, id",
            (int(official),))
        return [dict(r) for r in rows]

    def get_level(self, level_id):
        """Returns {id, name, official, tiles, traps}: the shape the game's Level class reads."""
        row = self.conn.execute(
            "SELECT id, name, layout, official FROM levels WHERE id = ?", (level_id,)).fetchone()
        if row is None:
            raise ValueError(f"Level {level_id} not found")
        traps = [
            {"type": t["type"], **json.loads(t["params"])}
            for t in self.conn.execute(
                "SELECT type, params FROM traps WHERE level_id = ? ORDER BY id", (level_id,))
        ]
        return {"id": row["id"], "name": row["name"], "official": bool(row["official"]),
                "tiles": json.loads(row["layout"]), "traps": traps}

    def _require_custom(self, level_id):
        row = self.conn.execute("SELECT official FROM levels WHERE id = ?", (level_id,)).fetchone()
        if row is None:
            raise ValueError(f"Level {level_id} not found")
        if row["official"]:
            raise ValueError("Story levels can't be edited or deleted")

    def save_level(self, data, author_id=None):
        self._check_level(data)
        try:
            with self.conn:   # one transaction: level + all its traps, or nothing
                order = self.conn.execute(
                    "SELECT COALESCE(MAX(order_index), -1) + 1 FROM levels").fetchone()[0]
                cur = self.conn.execute(
                    "INSERT INTO levels (name, author_id, layout, order_index) VALUES (?, ?, ?, ?)",
                    (data["name"].strip(), author_id, json.dumps(data["tiles"]), order),
                )
                self._insert_traps(cur.lastrowid, data.get("traps", []))
        except sqlite3.IntegrityError as e:
            if "UNIQUE" in str(e):
                raise ValueError("A level with that name already exists") from None
            raise ValueError(f"Could not save level: {e}") from None
        return cur.lastrowid

    def update_level(self, level_id, data):
        self._require_custom(level_id)
        self._check_level(data)
        try:
            with self.conn:
                self.conn.execute(
                    "UPDATE levels SET name = ?, layout = ? WHERE id = ?",
                    (data["name"].strip(), json.dumps(data["tiles"]), level_id),
                )
                self.conn.execute("DELETE FROM traps WHERE level_id = ?", (level_id,))
                self._insert_traps(level_id, data.get("traps", []))
        except sqlite3.IntegrityError:
            raise ValueError("A level with that name already exists") from None

    def delete_level(self, level_id):
        self._require_custom(level_id)
        with self.conn:
            self.conn.execute("DELETE FROM levels WHERE id = ?", (level_id,))

    def sync_official_levels(self, levels):
        """Make the story levels match levels_seed.py. New levels are added,
        changed ones are updated, and players' runs are kept."""
        with self.conn:
            # Remove official levels no longer in seed
            names = [data["name"] for data in levels]
            if not names:
                self.conn.execute("DELETE FROM levels WHERE official = 1")
            else:
                placeholders = ",".join("?" * len(names))
                self.conn.execute(
                    f"DELETE FROM levels WHERE official = 1 AND name NOT IN ({placeholders})",
                    names
                )

            for index, data in enumerate(levels):
                self._check_level(data)
                row = self.conn.execute(
                    "SELECT id FROM levels WHERE name = ?", (data["name"],)).fetchone()
                if row:
                    level_id = row["id"]
                    self.conn.execute(
                        "UPDATE levels SET layout = ?, order_index = ?, official = 1 WHERE id = ?",
                        (json.dumps(data["tiles"]), index, level_id))
                    self.conn.execute("DELETE FROM traps WHERE level_id = ?", (level_id,))
                else:
                    cur = self.conn.execute(
                        "INSERT INTO levels (name, layout, order_index, official) VALUES (?, ?, ?, 1)",
                        (data["name"], json.dumps(data["tiles"]), index))
                    level_id = cur.lastrowid
                self._insert_traps(level_id, data.get("traps", []))

    # ---------------- runs & deaths ----------------

    def start_run(self, user_id, level_id):
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO runs (user_id, level_id) VALUES (?, ?)", (user_id, level_id))
        return cur.lastrowid

    def record_death(self, run_id, x, y, cause):
        with self.conn:
            self.conn.execute(
                "INSERT INTO deaths (run_id, x, y, cause) VALUES (?, ?, ?, ?)",
                (run_id, x, y, cause))

    def finish_run(self, run_id, deaths, time_ms, completed):
        with self.conn:
            self.conn.execute(
                "UPDATE runs SET deaths = ?, time_ms = ?, completed = ? WHERE id = ?",
                (deaths, time_ms, int(completed), run_id))

    def get_death_points(self, level_id):
        rows = self.conn.execute(
            "SELECT d.x, d.y FROM deaths d JOIN runs r ON r.id = d.run_id WHERE r.level_id = ?",
            (level_id,))
        return [(r["x"], r["y"]) for r in rows]

    def get_completed_runs(self, level_id):
        """Raw finished runs. Sorting happens in Python with our own merge sort."""
        rows = self.conn.execute(
            """SELECT u.username, r.time_ms, r.deaths
               FROM runs r JOIN users u ON u.id = r.user_id
               WHERE r.level_id = ? AND r.completed = 1""",
            (level_id,))
        return [dict(r) for r in rows]

    def next_official_level_id(self, level_id):
        row = self.conn.execute(
            """SELECT id FROM levels
               WHERE official = 1
                 AND order_index > (SELECT order_index FROM levels WHERE id = ?)
               ORDER BY order_index LIMIT 1""",
            (level_id,)).fetchone()
        return row["id"] if row else None

    def completed_level_ids(self, user_id):
        rows = self.conn.execute(
            "SELECT DISTINCT level_id FROM runs WHERE user_id = ? AND completed = 1", (user_id,))
        return {r["level_id"] for r in rows}