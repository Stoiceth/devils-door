# ====================================================================
# Stack - LIFO container used for scene navigation
# Push a screen to open it, pop it to go back to the previous one.
# ====================================================================
class Stack:
    """LIFO stack. Used for scene navigation: push a screen, pop to go back."""

    def __init__(self):
        self._items = []

    # Put an item on top.
    def push(self, item):
        self._items.append(item)

    # Remove and return the item on top.
    def pop(self):
        if not self._items:
            raise IndexError("pop from empty stack")
        return self._items.pop()

    # Read the top item without removing it.
    def peek(self):
        if not self._items:
            raise IndexError("peek from empty stack")
        return self._items[-1]

    # True when there are no items left.
    def is_empty(self):
        return not self._items

    # How many items are currently stored.
    def __len__(self):
        return len(self._items)
