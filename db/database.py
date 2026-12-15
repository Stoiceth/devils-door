import json
import re
import sqlite3

# ====================================================================
# SQLite schema - five tables, foreign keys and indexes
# Levels store their tile grid as JSON; traps are rows with type + JSON params.
# ====================================================================
SCHEMA = """
-- One row per local player profile (created on the profile screen).
CREATE TABLE IF NOT EXISTS users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Story and custom levels. `layout` is a JSON list of tile-row strings;
-- `official` marks story levels, and `order_index` is their campaign order.
CREATE TABLE IF NOT EXISTS levels (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    author_id   INTEGER REFERENCES users(id) ON DELETE SET NULL,
    layout      TEXT NOT NULL,
    order_index INTEGER NOT NULL DEFAULT 0,
    official    INTEGER NOT NULL DEFAULT 0 CHECK (official IN (0, 1)),
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- One row per trap: its type plus a JSON blob of all its settings, so the
-- editor can save any trap configuration without a schema change.
CREATE TABLE IF NOT EXISTS traps (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    level_id INTEGER NOT NULL REFERENCES levels(id) ON DELETE CASCADE,
    type     TEXT NOT NULL,
    params   TEXT NOT NULL
);

-- One row per attempt: who played which level, deaths, time, completed or not.
CREATE TABLE IF NOT EXISTS runs (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    level_id  INTEGER NOT NULL REFERENCES levels(id) ON DELETE CASCADE,
    deaths    INTEGER NOT NULL DEFAULT 0,
    time_ms   INTEGER NOT NULL DEFAULT 0,
    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
    played_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Every single death with its pixel position and cause - the heatmap data.
CREATE TABLE IF NOT EXISTS deaths (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    x      REAL NOT NULL,
    y      REAL NOT NULL,
    cause  TEXT NOT NULL
);

-- Indexes on the columns we look up most often keep queries fast.
CREATE INDEX IF NOT EXISTS idx_traps_level ON traps(level_id);
CREATE INDEX IF NOT EXISTS idx_runs_level  ON runs(level_id);
CREATE INDEX IF NOT EXISTS idx_deaths_run  ON deaths(run_id);
"""

# Player names: 2-16 characters of letters, digits, spaces, _ or -.
NAME_RE = re.compile(r"^[A-Za-z0-9_\- ]{2,16}$")


# Trim and collapse spaces: '  Zeth   M ' becomes 'Zeth M'.
def clean_name(name):
    """Trim and collapse spaces: '  Zeth   M ' -> 'Zeth M'."""
    return " ".join(name.split())


# ====================================================================
# Database - every SQL statement in the project lives here
# Methods raise ValueError with a message the UI can show directly.
# ====================================================================
class Database:
    """All SQL in the project lives here. Every method raises ValueError with a
    message the UI can show directly. Every query uses ? parameters, so user
    input can never change the SQL itself (no SQL injection)."""

    # Open the file, switch on foreign keys, create missing tables, then
    # migrate databases made by older versions of the game.
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        # SQLite ignores foreign keys unless this is switched on.
        self.conn.execute("PRAGMA foreign_keys = ON")   # SQLite ignores FKs without this
        self.conn.executescript(SCHEMA)
        self._migrate()

    # Release the database file.
    def close(self):
        self.conn.close()

    # Column names of a table - used to detect old schemas.
    def _columns(self, table):
        # table is always a constant from this file, never user input
        return {row["name"] for row in self.conn.execute(f"PRAGMA table_info({table})")}

    # Upgrade databases created by older versions of the game.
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
    # Validate and normalize a player name before it reaches SQL.
    def _check_name(name):
        name = clean_name(name)
        if not NAME_RE.match(name):
            raise ValueError("Name: 2-16 letters, numbers, spaces, _ or -")
        return name

    # Insert a profile; a duplicate name becomes a friendly error.
    def create_player(self, name):
        name = self._check_name(name)
        try:
            with self.conn:
                cur = self.conn.execute("INSERT INTO users (username) VALUES (?)", (name,))
        except sqlite3.IntegrityError:
            raise ValueError("That name is already taken") from None
        return cur.lastrowid

    # All profiles, alphabetical (case-insensitive).
    def list_players(self):
        rows = self.conn.execute("SELECT id, username FROM users ORDER BY username COLLATE NOCASE")
        return [dict(r) for r in rows]

    # Rename a profile; the unique index still prevents duplicates.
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

    # Deleting a player also deletes their runs and deaths (ON DELETE CASCADE).
    def delete_player(self, player_id):
        with self.conn:
            self.conn.execute("DELETE FROM users WHERE id = ?", (player_id,))

    # ---------------- levels ----------------

    @staticmethod
    # Validate a level before saving: it needs a name and equal-length rows.
    def _check_level(data):
        if not str(data.get("name", "")).strip():
            raise ValueError("Level needs a name")
        tiles = data.get("tiles")
        if not tiles or any(len(row) != len(tiles[0]) for row in tiles):
            raise ValueError("All tile rows must have the same length")

    # Store each trap as a row: type plus a JSON of its remaining settings.
    def _insert_traps(self, level_id, traps):
        self.conn.executemany(
            "INSERT INTO traps (level_id, type, params) VALUES (?, ?, ?)",
            [(level_id, t["type"], json.dumps({k: v for k, v in t.items() if k != "type"}))
             for t in traps],
        )

    # First unused variant of a name ('X (copy)', 'X (copy) 2', ...) so a
    # copy or a story sync never overwrites an existing level.
    def _free_level_name(self, base):
        """First unused variant of a name, so a custom level is never overwritten."""
        name = base
        suffix = 2
        while self.conn.execute("SELECT 1 FROM levels WHERE name = ?", (name,)).fetchone():
            name = f"{base} {suffix}"
            suffix += 1
        return name

    # Just id + name for the level-select menus, story or custom.
    def list_levels(self, official):
        rows = self.conn.execute(
            "SELECT id, name FROM levels WHERE official = ? ORDER BY order_index, id",
            (int(official),))
        return [dict(r) for r in rows]

    # Rebuild {id, name, official, tiles, traps} - exactly what Level reads.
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

    # Story levels are read-only: refuse to edit, rename or delete them.
    def _require_custom(self, level_id):
        row = self.conn.execute("SELECT official FROM levels WHERE id = ?", (level_id,)).fetchone()
        if row is None:
            raise ValueError(f"Level {level_id} not found")
        if row["official"]:
            raise ValueError("Story levels can't be edited or deleted")

    # Insert a new level and all its traps inside one transaction
    # (both succeed or neither does).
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

    # Overwrite a custom level: update the row, then replace all its traps.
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

    # Remove a level; its traps, runs and deaths cascade away.
    def delete_level(self, level_id):
        self._require_custom(level_id)
        with self.conn:
            self.conn.execute("DELETE FROM levels WHERE id = ?", (level_id,))

    # Rename a custom level; a name that is already taken is rejected.
    def rename_level(self, level_id, new_name):
        self._require_custom(level_id)
        new_name = clean_name(str(new_name))
        if not new_name:
            raise ValueError("Level needs a name")
        try:
            with self.conn:
                self.conn.execute(
                    "UPDATE levels SET name = ? WHERE id = ?", (new_name, level_id))
        except sqlite3.IntegrityError:
            raise ValueError("A level with that name already exists") from None

    # Copy a level (tiles and traps) under a free '<name> (copy)' name.
    def duplicate_level(self, level_id, author_id=None):
        """Copy a level (tiles and traps) under a free '<name> (copy)' name."""
        data = self.get_level(level_id)
        data["name"] = self._free_level_name(f"{data['name']} (copy)")
        return self.save_level(data, author_id=author_id)

    # Make the story campaign match levels_seed.py:
    #   add new levels, update changed ones, remove deleted ones,
    #   but never throw away players' runs or same-named custom levels.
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
                    "SELECT id, official FROM levels WHERE name = ?", (data["name"],)).fetchone()
                if row is not None and not row["official"]:
                    # A player's custom level has the same name as this story
                    # level. Keep both: rename the custom one, then add the story.
                    self.conn.execute(
                        "UPDATE levels SET name = ? WHERE id = ?",
                        (self._free_level_name(f"{data['name']} (custom)"), row["id"]),
                    )
                    row = None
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

    # A run starts when a level opens and is finished on win or on exit.
    def start_run(self, user_id, level_id):
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO runs (user_id, level_id) VALUES (?, ?)", (user_id, level_id))
        return cur.lastrowid

    # Store one death with its exact position and cause.
    def record_death(self, run_id, x, y, cause):
        with self.conn:
            self.conn.execute(
                "INSERT INTO deaths (run_id, x, y, cause) VALUES (?, ?, ?, ?)",
                (run_id, x, y, cause))

    # Close a run with its final totals.
    def finish_run(self, run_id, deaths, time_ms, completed):
        with self.conn:
            self.conn.execute(
                "UPDATE runs SET deaths = ?, time_ms = ?, completed = ? WHERE id = ?",
                (deaths, time_ms, int(completed), run_id))

    # All death positions of a level - the input of the heatmap.
    def get_death_points(self, level_id):
        rows = self.conn.execute(
            "SELECT d.x, d.y FROM deaths d JOIN runs r ON r.id = d.run_id WHERE r.level_id = ?",
            (level_id,))
        return [(r["x"], r["y"]) for r in rows]

    # Finished runs of a level - raw rows for the leaderboard.
    def get_completed_runs(self, level_id):
        """Raw finished runs. Sorting happens in Python with our own merge sort."""
        rows = self.conn.execute(
            """SELECT u.username, r.time_ms, r.deaths
               FROM runs r JOIN users u ON u.id = r.user_id
               WHERE r.level_id = ? AND r.completed = 1""",
            (level_id,))
        return [dict(r) for r in rows]

    # The story level after this one, if any (drives the Next Level button).
    def next_official_level_id(self, level_id):
        row = self.conn.execute(
            """SELECT id FROM levels
               WHERE official = 1
                 AND order_index > (SELECT order_index FROM levels WHERE id = ?)
               ORDER BY order_index LIMIT 1""",
            (level_id,)).fetchone()
        return row["id"] if row else None

    # Which levels this player has already beaten - used to unlock the next.
    def completed_level_ids(self, user_id):
        rows = self.conn.execute(
            "SELECT DISTINCT level_id FROM runs WHERE user_id = ? AND completed = 1", (user_id,))
        return {r["level_id"] for r in rows}
