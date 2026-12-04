import hashlib
import hmac
import json
import os
import re
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash BLOB NOT NULL,
    salt          BLOB NOT NULL,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS levels (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    author_id   INTEGER REFERENCES users(id) ON DELETE SET NULL,
    layout      TEXT NOT NULL,
    order_index INTEGER NOT NULL DEFAULT 0,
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

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
MIN_PASSWORD = 6


def _hash_password(password, salt):
    # scrypt is deliberately slow, which makes brute-forcing stolen hashes expensive
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)


class Database:
    """All SQL in the project lives here. Every method raises ValueError with a
    message the UI can show directly."""

    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")   # SQLite ignores FKs without this
        self.conn.executescript(SCHEMA)

    def close(self):
        self.conn.close()

    # ---------------- users ----------------

    @staticmethod
    def _check_username(username):
        if not USERNAME_RE.match(username):
            raise ValueError("Username: 3-20 letters, numbers or _")

    def create_user(self, username, password):
        username = username.strip()
        self._check_username(username)
        if len(password) < MIN_PASSWORD:
            raise ValueError(f"Password must be at least {MIN_PASSWORD} characters")
        salt = os.urandom(16)
        try:
            with self.conn:
                cur = self.conn.execute(
                    "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
                    (username, _hash_password(password, salt), salt),
                )
        except sqlite3.IntegrityError:
            raise ValueError("Username already taken") from None
        return cur.lastrowid

    def verify_user(self, username, password):
        """Returns the user id, or None if the login is wrong."""
        row = self.conn.execute(
            "SELECT id, password_hash, salt FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()
        if row is None:
            return None
        if hmac.compare_digest(_hash_password(password, row["salt"]), row["password_hash"]):
            return row["id"]
        return None

    def rename_user(self, user_id, new_username):
        new_username = new_username.strip()
        self._check_username(new_username)
        try:
            with self.conn:
                cur = self.conn.execute(
                    "UPDATE users SET username = ? WHERE id = ?", (new_username, user_id))
        except sqlite3.IntegrityError:
            raise ValueError("Username already taken") from None
        if cur.rowcount == 0:
            raise ValueError("User not found")

    def delete_user(self, user_id):
        with self.conn:
            self.conn.execute("DELETE FROM users WHERE id = ?", (user_id,))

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

    def list_levels(self):
        rows = self.conn.execute("SELECT id, name FROM levels ORDER BY order_index, id")
        return [dict(r) for r in rows]

    def get_level(self, level_id):
        """Returns {id, name, tiles, traps}: the same shape the game's Level class reads."""
        row = self.conn.execute(
            "SELECT id, name, layout FROM levels WHERE id = ?", (level_id,)).fetchone()
        if row is None:
            raise ValueError(f"Level {level_id} not found")
        traps = [
            {"type": t["type"], **json.loads(t["params"])}
            for t in self.conn.execute(
                "SELECT type, params FROM traps WHERE level_id = ? ORDER BY id", (level_id,))
        ]
        return {"id": row["id"], "name": row["name"],
                "tiles": json.loads(row["layout"]), "traps": traps}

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
        self._check_level(data)
        try:
            with self.conn:
                cur = self.conn.execute(
                    "UPDATE levels SET name = ?, layout = ? WHERE id = ?",
                    (data["name"].strip(), json.dumps(data["tiles"]), level_id),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Level {level_id} not found")
                self.conn.execute("DELETE FROM traps WHERE level_id = ?", (level_id,))
                self._insert_traps(level_id, data.get("traps", []))
        except sqlite3.IntegrityError:
            raise ValueError("A level with that name already exists") from None

    def delete_level(self, level_id):
        with self.conn:
            cur = self.conn.execute("DELETE FROM levels WHERE id = ?", (level_id,))
        if cur.rowcount == 0:
            raise ValueError(f"Level {level_id} not found")

    def seed_levels(self, levels):
        """Fill an empty database with the starter levels. Returns how many were added."""
        count = self.conn.execute("SELECT COUNT(*) FROM levels").fetchone()[0]
        if count > 0:
            return 0
        for data in levels:
            self.save_level(data)
        return len(levels)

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
        """Raw finished runs. Sorting happens in Python with our own merge sort (Phase 7)."""
        rows = self.conn.execute(
            """SELECT u.username, r.time_ms, r.deaths
               FROM runs r JOIN users u ON u.id = r.user_id
               WHERE r.level_id = ? AND r.completed = 1""",
            (level_id,))
        return [dict(r) for r in rows]