# One link in the chain: a value plus a pointer to the next node.
class _Node:
    __slots__ = ("value", "next")

    def __init__(self, value):
        self.value = value
        self.next = None


# ====================================================================
# Queue - our own FIFO built from linked nodes
# Enqueue and dequeue are both O(1). A Python list with pop(0) is O(n)
# ====================================================================
class Queue:
    """FIFO queue as a linked list. Enqueue and dequeue are both O(1).
    A Python list with pop(0) would be O(n) because every item shifts."""

    def __init__(self, items=()):
        # head = front (next to leave), tail = back (last to arrive), size = length.
        self._head = None
        self._tail = None
        self._size = 0
        for item in items:
            self.enqueue(item)

    # Add to the back: attach the new node after the tail.
    def enqueue(self, value):
        node = _Node(value)
        if self._tail is None:
            self._head = self._tail = node
        else:
            self._tail.next = node
            self._tail = node
        self._size += 1

    # Remove from the front and return its value.
    def dequeue(self):
        if self._head is None:
            raise IndexError("dequeue from empty queue")
        node = self._head
        self._head = node.next
        if self._head is None:
            self._tail = None
        self._size -= 1
        return node.value

    # Look at the front value without removing it.
    def peek(self):
        if self._head is None:
            raise IndexError("peek from empty queue")
        return self._head.value

    # Remove the first node holding `value` (the trap system retires traps this way).
    def remove(self, value):
        """Remove the first node holding `value`. Silently ignores missing items."""
        prev = None
        node = self._head
        while node is not None:
            if node.value is value:
                if prev is None:
                    self._head = node.next
                else:
                    prev.next = node.next
                if node.next is None:
                    self._tail = prev
                self._size -= 1
                return
            prev, node = node, node.next

    # True when nothing is left - this is how BFS knows it is done.
    def is_empty(self):
        return self._head is None

    # Length is a counter, not a walk, so it stays O(1).
    def __len__(self):
        return self._size

    # Walk front to back without changing the queue.
    def __iter__(self):
        node = self._head
        while node is not None:
            yield node.value
            node = node.next
