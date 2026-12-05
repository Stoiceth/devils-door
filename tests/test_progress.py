import unittest

from game.progress import unlocked_flags


class ProgressTests(unittest.TestCase):
    def test_story_unlocks_in_order(self):
        levels = [{"id": 1}, {"id": 2}, {"id": 3}]
        self.assertEqual(unlocked_flags(levels, set()), [True, False, False])
        self.assertEqual(unlocked_flags(levels, {1}), [True, True, False])
        self.assertEqual(unlocked_flags(levels, {1, 2}), [True, True, True])
        self.assertEqual(unlocked_flags(levels, {2}), [True, False, False])


if __name__ == "__main__":
    unittest.main()