# ====================================================================
# Hash Table - our own key -> value store, written from scratch
# This is the data structure behind a database: every row is found by
# hashing its key (a username, a level id, a tile) into a bucket, so a
# lookup does not scan the whole table. We use it everywhere the game
# keeps data under a key, and SQLite stores the same idea on disk.
# Collisions are handled with separate chaining (a linked list per
# bucket), and the table doubles its capacity when it gets too full.
# Average put / get / remove: O(1). Worst case (all keys collide): O(n).
# ====================================================================


# One entry in a bucket's chain: key -> value plus a pointer to the next entry.
class _Entry:
    __slots__ = ("key", "value", "next")

    def __init__(self, key, value, next_entry=None):
        self.key = key
        self.value = value
        self.next = next_entry


class HashTable:
    """Key -> value store built by hand. Separate chaining keeps colliding
    keys in a linked list per bucket, and the table resizes itself when the
    load factor (size / capacity) passes its limit. This is the same design
    a database uses for its in-memory index."""

    # `items` may be a dict or an iterable of (key, value) pairs, so a
    # HashTable can replace any dict literal without changing the callers.
    def __init__(self, items=None, capacity=8, load_factor=0.75):
        self._capacity = max(1, capacity)          # number of buckets
        self._load_factor = load_factor           # resize threshold
        self._buckets = [None] * self._capacity   # each bucket: an _Entry chain
        self._size = 0                           # number of stored keys
        if items is not None:
            pairs = items.items() if hasattr(items, "items") else items
            for key, value in pairs:
                self.put(key, value)

    # ---------------- hashing ----------------

    # Our own hash function - the step that turns a key into a number:
    #   strings -> polynomial rolling hash  h = h * 31 + character
    #   tuples  -> mix the hash of every part (used for (col, row) cells)
    #   numbers -> their own value
    @staticmethod
    def _hash(key):
        if isinstance(key, tuple):
            h = 17
            for part in key:
                h = (h * 31 + HashTable._hash(part)) & 0xFFFFFFFF
            return h
        if isinstance(key, str):
            h = 0
            for ch in key:
                h = (h * 31 + ord(ch)) & 0xFFFFFFFF
            return h
        return hash(key) & 0xFFFFFFFF

    # Squeeze the hash into a bucket index: 0 .. capacity-1.
    def _index(self, key):
        return self._hash(key) % self._capacity

    # ---------------- core dictionary operations ----------------

    # Insert a new key or overwrite the value of an existing one.
    def put(self, key, value):
        index = self._index(key)
        entry = self._buckets[index]
        # Walk this bucket's chain looking for the same key.
        while entry is not None:
            if entry.key == key:
                entry.value = value
                return
            entry = entry.next
        # Not found: add a new entry at the front of the chain (O(1)).
        self._buckets[index] = _Entry(key, value, self._buckets[index])
        self._size += 1
        # Too full? Double the buckets and spread the entries again.
        if self._size / self._capacity > self._load_factor:
            self._resize(self._capacity * 2)

    # Read a value; a missing key returns `default` instead of crashing.
    def get(self, key, default=None):
        entry = self._buckets[self._index(key)]
        while entry is not None:
            if entry.key == key:
                return entry.value
            entry = entry.next
        return default

    # Delete a key. Returns True if it existed, False otherwise.
    def remove(self, key):
        index = self._index(key)
        entry = self._buckets[index]
        prev = None
        while entry is not None:
            if entry.key == key:
                # Unlink the entry: the previous entry now skips it.
                if prev is None:
                    self._buckets[index] = entry.next
                else:
                    prev.next = entry.next
                self._size -= 1
                return True
            prev, entry = entry, entry.next
        return False

    # Grow the bucket array and re-insert every entry, so chains stay short.
    # This happens rarely, so its cost averages out to O(1) per insert.
    def _resize(self, new_capacity):
        old_buckets = self._buckets
        self._capacity = new_capacity
        self._buckets = [None] * new_capacity
        self._size = 0
        for entry in old_buckets:
            while entry is not None:
                self.put(entry.key, entry.value)
                entry = entry.next

    # ---------------- iteration helpers ----------------

    # Walk every key, value or (key, value) pair - order is arbitrary,
    # exactly like a real hash table.
    def keys(self):
        for entry in self._entries():
            yield entry.key

    def values(self):
        for entry in self._entries():
            yield entry.value

    def items(self):
        for entry in self._entries():
            yield entry.key, entry.value

    def _entries(self):
        for bucket in self._buckets:
            entry = bucket
            while entry is not None:
                yield entry
                entry = entry.next

    # Plain dict copy - used when a caller needs the built-in type back.
    def to_dict(self):
        return {key: value for key, value in self.items()}

    # ---------------- Python syntax support ----------------

    def __setitem__(self, key, value):
        self.put(key, value)

    def __getitem__(self, key):
        entry = self._buckets[self._index(key)]
        while entry is not None:
            if entry.key == key:
                return entry.value
            entry = entry.next
        raise KeyError(key)

    def __delitem__(self, key):
        if not self.remove(key):
            raise KeyError(key)

    def __contains__(self, key):
        entry = self._buckets[self._index(key)]
        while entry is not None:
            if entry.key == key:
                return True
            entry = entry.next
        return False

    def __len__(self):
        return self._size

    def __iter__(self):
        return self.keys()
