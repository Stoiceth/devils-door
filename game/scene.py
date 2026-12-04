from dsa.stack import Stack


class Scene:
    """Base class for every screen. Subclasses override these three methods."""

    def __init__(self, manager):
        self.manager = manager

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surface):
        pass


class SceneManager:
    """Keeps screens on a stack. The top screen is the active one."""

    def __init__(self, db):
        self.db = db
        self.user = None          # {"id": ..., "username": ...} after login
        self._stack = Stack()

    @property
    def current(self):
        return None if self._stack.is_empty() else self._stack.peek()

    def push(self, scene):
        self._stack.push(scene)

    def pop(self):
        if not self._stack.is_empty():
            self._stack.pop()

    def replace(self, scene):
        self.pop()
        self.push(scene)

    def is_empty(self):
        return self._stack.is_empty()

    def clear(self):
        while not self._stack.is_empty():
            self._stack.pop()