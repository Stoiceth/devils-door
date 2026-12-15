# Devil's Door

A 2D rage-platformer built with Python and pygame-ce.

The player crosses trap-filled stages to reach the exit door while a
physics-aware demon hunts them. Ten story levels unlock in order, custom
levels are built in the in-game editor, and local profiles, runs,
leaderboards and a death heatmap persist in SQLite.

Made for **CPE 201 - Data Structures & Algorithms**.

## Run

```bash
pip install -r requirements.txt
python main.py
```

The database file `data/game.db` is created automatically on first run,
so no setup step is needed.

## Data Structures & Algorithms

Every structure below is **written by hand** in `dsa/` - no library
shortcuts - and is used by the real game, not only by the tests.

| # | Structure / Algorithm | File | Where the game uses it | Complexity |
|---|----------------------|------|------------------------|------------|
| 1 | **Stack** (LIFO) | `dsa/stack.py` | Scene navigation history in `game/scene.py` - push a screen to open it, pop to go back | O(1) push / pop |
| 2 | **Linked Queue** (FIFO) | `dsa/linked_queue.py` | BFS frontier, the demon's trail, and cannon shots in `game/traps.py` | O(1) enqueue / dequeue |
| 3 | **Hash Table** (key -> value) | `dsa/hash_table.py` | BFS visited set in `dsa/bfs.py`, leaderboard and death heatmap in `game/stats.py`, trap registry in `game/traps.py`, sound registry in `game/audio.py` | O(1) average get / put / remove |
| 4 | **Merge Sort** | `dsa/sorting.py` | Leaderboard ranking in `game/stats.py`, trap arming order in `game/traps.py` | O(n log n), stable |
| 5 | **Breadth-First Search** | `dsa/bfs.py` | Beatability check in `game/solver.py`, demon pathfinding | O(V + E) |

How they connect:

- `Stack` keeps the **scene navigation** history (menu -> level select -> play).
- `Queue` is the **BFS frontier**: cells discovered but not explored yet.
- `Hash Table` is the **BFS visited set** (`cell -> parent cell`) and the
  game's key -> value registries. It is the data structure behind a
  database index, so it is labeled as such below.
- `Merge Sort` orders the **leaderboard** and the traps as they arm.
- `BFS` finds the **shortest path** - used to prove a level is beatable
  before saving it, and by the demon to chase the player.

## Database

The project has two layers of data storage, both labeled here.

### 1. Persistent database - SQLite (`db/database.py`)

All SQL in the project lives in `db/database.py`. The database file is
`data/game.db` (created on first run, ignored by git). Every query uses
`?` parameters, so user input can never change the SQL itself.

**Five tables, foreign keys and indexes:**

| Table | Holds | Key columns |
|-------|-------|-------------|
| `users` | One row per local player profile | `id`, `username` (unique) |
| `levels` | Story and custom levels | `id`, `name` (unique), `author_id -> users`, `layout` (JSON tile grid), `official`, `order_index` |
| `traps` | One row per trap of a level | `id`, `level_id -> levels`, `type`, `params` (JSON settings) |
| `runs` | One row per attempt | `id`, `user_id -> users`, `level_id -> levels`, `deaths`, `time_ms`, `completed` |
| `deaths` | Every death with its pixel position and cause (heatmap data) | `id`, `run_id -> runs`, `x`, `y`, `cause` |

Relationships:

```
users 1───< runs >───1 levels 1───< traps
              │
              1───< deaths
```

- `ON DELETE CASCADE` - deleting a player removes their runs and
  deaths; deleting a level removes its traps, runs and deaths.
- Indexes `idx_traps_level`, `idx_runs_level`, `idx_deaths_run` keep
  lookups fast.
- Story levels are seeded from `game/levels_seed.py` and synced on
  startup; custom levels with the same name are preserved.

### 2. Database-style data structure - Hash Table (`dsa/hash_table.py`)

A database finds a row by its key instead of scanning the table. That
idea is implemented by hand in `dsa/hash_table.py`:

- **Key -> value store** with `put`, `get`, `remove`, `keys`, `values`,
  `items` and `to_dict`.
- **Own hash function**: polynomial rolling hash for strings, mixed
  hashing for tuples such as heatmap cells `(col, row)`, value hash for
  numbers.
- **Separate chaining**: colliding keys share a bucket as a linked list.
- **Dynamic resizing**: the bucket array doubles when the load factor
  passes 0.75, keeping operations O(1) on average (amortized).

It powers the in-memory side of the data flow: BFS visited set,
leaderboard best-run lookup, death heatmap counting, trap registry and
sound registry.

## Project layout

```
main.py              entry point - opens the database and runs the scene loop
db/database.py       SQLite database layer (schema, migrations, all SQL)
dsa/                 hand-written data structures and algorithms
game/                game logic - physics, traps, demon, solver, stats, audio
ui/                  screens - profiles, menu, level select, editor, stats, settings
assets/              images and audio
data/                game.db and audio_settings.json (local runtime data)
tests/               automated unit tests
Final Documentation/ project report (PDF) and defense presentation (PPTX)
```

## Tests

```bash
python -m unittest discover tests
```

45 automated tests cover the DSA modules (including the Hash Table),
the database, the BFS solver, progression, traps, triggers and the demon.
