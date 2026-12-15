from dsa.hash_table import HashTable
from dsa.sorting import merge_sort
from game import config

T = config.TILE


# ====================================================================
# Statistics - leaderboard ranking and death heatmap
# Both are computed from rows stored in SQLite.
# ====================================================================
def build_leaderboard(runs, limit=10):
    """Best finished run per player, ranked by time, then by deaths.
    Hash Table pass: O(n). Merge sort on the k players: O(k log k)."""
    # Pass 1 - keep only each player's best run (fewest time, then deaths): O(n).
    # Hash Table: username -> best run, the same key -> value lookup a
    # database index performs on the users table.
    best = HashTable()
    for run in runs:
        current = best.get(run["username"])
        if current is None or (run["time_ms"], run["deaths"]) < (current["time_ms"], current["deaths"]):
            best[run["username"]] = run
    # Pass 2 - rank the k players with our own merge sort: O(k log k).
    ranked = merge_sort(list(best.values()), key=lambda r: (r["time_ms"], r["deaths"]))
    return ranked[:limit]


# Turn every death coordinate into a tile and count them, so the
# stats screen can shade the level where players die most.
def death_heatmap(points):
    """Count deaths per tile: {(col, row): count}."""
    # Hash Table: tile (col, row) -> death count - every death increments
    # the count stored under its tile key in O(1).
    counts = HashTable()
    for x, y in points:
        cell = (int(x // T), int(y // T))
        counts[cell] = counts.get(cell, 0) + 1
    return counts.to_dict()
