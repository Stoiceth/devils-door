from dsa.linked_queue import Queue


def bfs(start, goal, neighbors):
    """Breadth-first search. Returns the shortest path (fewest moves) from
    start to goal as a list of nodes, or None if goal can't be reached.
    neighbors(node) returns the nodes reachable in one move."""
    queue = Queue([start])
    parent = {start: None}        # doubles as the visited set
    while not queue.is_empty():
        node = queue.dequeue()
        if node == goal:
            path = []
            while node is not None:
                path.append(node)
                node = parent[node]
            return path[::-1]
        for nxt in neighbors(node):
            if nxt not in parent:
                parent[nxt] = node
                queue.enqueue(nxt)
    return None