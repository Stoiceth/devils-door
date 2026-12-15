# ====================================================================
# Progress - which story levels are unlocked
# Level N opens only after every earlier level has been completed.
# ====================================================================
def unlocked_flags(levels, completed_ids):
    """Story levels unlock in order: a level is open only if every level before
    it is completed. completed_ids is a set, so each check is O(1)."""
    # One True/False per level, in story order.
    # completed_ids is a set, so each membership test is O(1).
    flags = []
    is_open = True
    for level in levels:
        flags.append(is_open)
        is_open = is_open and level["id"] in completed_ids
    return flags
