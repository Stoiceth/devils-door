import unittest

import pygame

from game import config
from game.level import Level
from game.traps import Devil, TrapSystem, circle_hits_rect
from dsa.linked_queue import Queue
from game.traps import Cannon, Crumble, Devil, TrapSystem, circle_hits_rect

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

    def test_queue_iterates_front_to_back(self):
        self.assertEqual(list(Queue([1, 2, 3])), [1, 2, 3])

    def test_cannon_removes_old_shots(self):
        level = Level({"name": "t", "tiles": ["#S.D.", "#####"]})
        cannon = Cannon({"type": "cannon", "x": 4, "y": 0, "dir": "left", "interval": 0.2})
        far_away = pygame.FRect(-500, -500, 20, 26)
        for _ in range(40):                       # 2 seconds of firing
            cannon.update(0.05, level, far_away)
        self.assertLessEqual(len(cannon.shots), 3)   # dead shots were dequeued

    def test_crumble_vanishes_after_being_stood_on(self):
        level = Level({"name": "t", "tiles": ["S..D", "####"]})
        tile = Crumble({"type": "crumble", "x": 1, "y": 1})
        standing = pygame.FRect(1 * T + 5, 1 * T - 26, 20, 26)   # feet on the tile
        tile.update(0.1, level, standing)
        self.assertIn((1, 1), level.solid)
        tile.update(0.5, level, standing)
        self.assertNotIn((1, 1), level.solid)

if __name__ == "__main__":
    unittest.main()