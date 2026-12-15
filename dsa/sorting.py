# ====================================================================
# Merge sort - stable O(n log n) sorting, written by hand
# Used for the leaderboard and for ordering traps as they arm.
# ====================================================================
def merge_sort(items, key=lambda x: x):
    """Stable merge sort. O(n log n). Returns a new sorted list."""
    # Base case: a list of 0 or 1 items is already sorted.
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    # Sort each half recursively, then merge the two sorted halves.
    left = merge_sort(items[:mid], key)
    right = merge_sort(items[mid:], key)
    return _merge(left, right, key)


# Merge two sorted lists by repeatedly taking the smaller front item.
def _merge(left, right, key):
    result = []
    i = j = 0
    # Ties take the left item first - that is what keeps the sort stable.
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):   # <= keeps it stable
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    # One side is exhausted: the rest of the other side is already sorted.
    result.extend(left[i:])
    result.extend(right[j:])
    return result
