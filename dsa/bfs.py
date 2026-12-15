from dsa.hash_table import HashTable
from dsa.linked_queue import Queue


# ====================================================================
# Breadth-first search - shortest path in an unweighted graph
# Used by the level solver and by the demon's pathfinding.
# BFS is built from two of our own structures: the frontier is a Queue
# and the visited set is a Hash Table (cell -> parent cell).
# ====================================================================
def bfs(start, goal, neighbors):
    """Breadth-first search. Returns the shortest path (fewest moves) from
    start to goal as a list of nodes, or None if goal can't be reached.
    neighbors(node) returns the nodes reachable in one move."""
    # Frontier: cells discovered but not explored yet (FIFO = level by level).
    queue = Queue([start])
    # parent[cell] = the cell we came from; it is also the visited set,
    # stored in our own Hash Table so "have I seen this cell?" is O(1).
    parent = HashTable({start: None})        # doubles as the visited set
    while not queue.is_empty():
        node = queue.dequeue()
        if node == goal:
            # Goal found: follow parent links back to the start, then reverse.
            path = []
            while node is not None:
                path.append(node)
                node = parent[node]
            return path[::-1]
        # Explore every cell reachable in one move.
        for nxt in neighbors(node):
            # Only enqueue a cell once - that keeps BFS at O(V + E).
            if nxt not in parent:
                parent[nxt] = node
                queue.enqueue(nxt)
    return None
