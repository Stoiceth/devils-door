import unittest

import pygame

from game import config
from game.level import Level
from game.traps import Devil, TrapSystem, circle_hits_rect

T = config.TILE


class TrapTests(unittest.TestCase):
    def test_devil_follows_trail_with_delay(self):
        devil = Devil({"type": "devil", "delay": 0.5})
        devil.update(0.1, None, pygame.FRect(100, 100, 20, 26))   # first position recorded
        devil.update(0.45, None, pygame.FRect(300, 100, 20, 26))
        self.assertIsNone(devil.pos)                               # not 0.5s behind yet
        devil.update(0.1, None, pygame.FRect(300, 100, 20, 26))
        self.assertEqual(devil.pos, (110, 113))                    # exactly where the player was

    def test_invert_zone_flips_controls_until_reset(self):
        level = Level({"name": "t", "tiles": ["S.......D", "#########"]})
        system = TrapSystem(level, [{"type": "invert", "x": 2, "y": 0}])
        self.assertFalse(system.inverted)
        system.update(0.016, pygame.FRect(2 * T, 0, 20, 26))
        self.assertTrue(system.inverted)
        system.reset()
        self.assertFalse(system.inverted)

    def test_circle_rect_collision(self):
        self.assertTrue(circle_hits_rect((0, 0), 10, pygame.FRect(5, 5, 10, 10)))
        self.assertFalse(circle_hits_rect((0, 0), 5, pygame.FRect(10, 10, 5, 5)))


if __name__ == "__main__":
    unittest.main()