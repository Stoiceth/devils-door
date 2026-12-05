def unlocked_flags(levels, completed_ids):
    """Story levels unlock in order: a level is open only if every level before
    it is completed. completed_ids is a set, so each check is O(1)."""
    flags = []
    is_open = True
    for level in levels:
        flags.append(is_open)
        is_open = is_open and level["id"] in completed_ids
    return flags