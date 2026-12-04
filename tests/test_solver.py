import unittest

from game.levels_seed import LEVELS
from game.solver import find_path


class SolverTests(unittest.TestCase):
    def test_level_one_is_beatable(self):
        self.assertIsNotNone(find_path(LEVELS[0]))

    def test_small_gap_is_beatable(self):
        level = {"name": "t", "tiles": ["S...D", "##.##"]}
        path = find_path(level)
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (4, 0))

    def test_gap_too_wide_is_not_beatable(self):
        level = {"name": "t", "tiles": ["S........D", "###......#"]}
        self.assertIsNone(find_path(level))

    def test_floating_door_is_not_beatable(self):
        level = {"name": "t", "tiles": ["...D", "S...", "####"]}
        self.assertIsNone(find_path(level))


if __name__ == "__main__":
    unittest.main()