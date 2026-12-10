class _Node:
    __slots__ = ("value", "next")

    def __init__(self, value):
        self.value = value
        self.next = None


class Queue:
    """FIFO queue as a linked list. Enqueue and dequeue are both O(1).
    A Python list with pop(0) would be O(n) because every item shifts."""

    def __init__(self, items=()):
        self._head = None
        self._tail = None
        self._size = 0
        for item in items:
            self.enqueue(item)

    def enqueue(self, value):
        node = _Node(value)
        if self._tail is None:
            self._head = self._tail = node
        else:
            self._tail.next = node
            self._tail = node
        self._size += 1

    def dequeue(self):
        if self._head is None:
            raise IndexError("dequeue from empty queue")
        node = self._head
        self._head = node.next
        if self._head is None:
            self._tail = None
        self._size -= 1
        return node.value

    def peek(self):
        if self._head is None:
            raise IndexError("peek from empty queue")
        return self._head.value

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

    def is_empty(self):
        return self._head is None

    def __len__(self):
        return self._size

    def __iter__(self):
        node = self._head
        while node is not None:
            yield node.value
            node = node.next