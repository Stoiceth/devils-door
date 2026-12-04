from dsa.sorting import merge_sort
from game import config

T = config.TILE


def build_leaderboard(runs, limit=10):
    """Best finished run per player, ranked by time, then by deaths.
    Dictionary pass: O(n). Merge sort on the k players: O(k log k)."""
    best = {}
    for run in runs:
        current = best.get(run["username"])
        if current is None or (run["time_ms"], run["deaths"]) < (current["time_ms"], current["deaths"]):
            best[run["username"]] = run
    ranked = merge_sort(list(best.values()), key=lambda r: (r["time_ms"], r["deaths"]))
    return ranked[:limit]


def death_heatmap(points):
    """Count deaths per tile: {(col, row): count}."""
    counts = {}
    for x, y in points:
        cell = (int(x // T), int(y // T))
        counts[cell] = counts.get(cell, 0) + 1
    return counts