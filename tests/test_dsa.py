import random
import unittest

from dsa.hash_table import HashTable
from dsa.linked_queue import Queue
from dsa.sorting import merge_sort
from dsa.stack import Stack
from game.stats import build_leaderboard, death_heatmap


class DSATests(unittest.TestCase):
    def test_hash_table_matches_dict(self):
        # Capacity 2 forces collisions and resizes many times.
        table = HashTable(capacity=2)
        expected = {}
        for i in range(200):
            key = f"player{i % 37}"
            table[key] = i
            expected[key] = i
        self.assertEqual(table.to_dict(), expected)
        self.assertEqual(len(table), len(expected))
        for key, value in expected.items():
            self.assertEqual(table[key], value)
            self.assertIn(key, table)
        for key in list(expected)[:10]:
            del table[key]
            del expected[key]
        self.assertEqual(table.to_dict(), expected)

    def test_hash_table_chains_collisions(self):
        # Capacity 1: every key lands in the same bucket (worst case).
        table = HashTable(capacity=1)
        for i in range(20):
            table[i] = i * 2
        self.assertEqual(len(table), 20)
        self.assertEqual(table[7], 14)

    def test_hash_table_get_remove_defaults(self):
        table = HashTable({"a": 1})
        self.assertEqual(table.get("a"), 1)
        self.assertEqual(table.get("missing", 0), 0)
        self.assertTrue(table.remove("a"))
        self.assertFalse(table.remove("a"))
        with self.assertRaises(KeyError):
            table["a"]

    def test_merge_sort_matches_builtin(self):
        for _ in range(50):
            data = [random.randint(-100, 100) for _ in range(random.randint(0, 40))]
            self.assertEqual(merge_sort(data), sorted(data))

    def test_merge_sort_is_stable(self):
        items = [("a", 2), ("b", 1), ("c", 2), ("d", 1)]
        result = merge_sort(items, key=lambda x: x[1])
        self.assertEqual([x[0] for x in result], ["b", "d", "a", "c"])

    def test_queue_is_fifo(self):
        q = Queue([1, 2, 3])
        self.assertEqual([q.dequeue(), q.dequeue(), q.dequeue()], [1, 2, 3])
        with self.assertRaises(IndexError):
            q.dequeue()

    def test_stack_is_lifo(self):
        s = Stack()
        for i in (1, 2, 3):
            s.push(i)
        self.assertEqual([s.pop(), s.pop(), s.pop()], [3, 2, 1])

    def test_leaderboard_keeps_best_run_per_player(self):
        runs = [
            {"username": "ana", "time_ms": 9000, "deaths": 3},
            {"username": "zeth", "time_ms": 7000, "deaths": 5},
            {"username": "ana", "time_ms": 6000, "deaths": 8},
        ]
        board = build_leaderboard(runs)
        self.assertEqual([(r["username"], r["time_ms"]) for r in board],
                         [("ana", 6000), ("zeth", 7000)])

    def test_heatmap_counts_per_tile(self):
        heat = death_heatmap([(5, 5), (10, 20), (35, 5)])
        self.assertEqual(heat, {(0, 0): 2, (1, 0): 1})


if __name__ == "__main__":
    unittest.main()