from dsa.stack import Stack


class Scene:
    """Base class for every screen. Subclasses override what they need."""

    def __init__(self, manager):
        self.manager = manager

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surface):
        pass

    def on_exit(self):
        """Called when this scene is removed from the stack."""
        pass

    def on_resume(self):
        """Called when this scene becomes the top scene again."""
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
            self._stack.pop().on_exit()
            if not self._stack.is_empty():
                self._stack.peek().on_resume()

    def replace(self, scene):
        self.pop()
        self.push(scene)

    def clear(self):
        while not self._stack.is_empty():
            self.pop()

    def is_empty(self):
        return self._stack.is_empty()