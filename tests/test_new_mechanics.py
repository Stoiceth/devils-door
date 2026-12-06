import unittest

import pygame

from game import config
from game.effects import DeathBurst
from game.level import Level
from game.player import Player
from game.solver import find_path
from game.traps import Pusher, TrapSystem

T = config.TILE


class NewMechanicsTests(unittest.TestCase):
    def test_wall_pushes_then_crushes_against_ground(self):
        level = Level({"name": "t", "tiles": ["S.......#D", "##########"]})
        wall = Pusher({"type": "pusher", "x": 0, "y": 0, "w": 1, "h": 1,
                       "dir": "right", "dist": 8, "hidden": False})
        wall.active = True
        player = pygame.FRect(1 * T + 2, 0, 20, 26)
        for _ in range(3):
            wall.update(0.05, level, player)
        self.assertGreaterEqual(player.left, wall.block.right)   # shoved, not overlapping
        for _ in range(40):
            wall.update(0.05, level, player)
        self.assertTrue(wall.crushed)                             # squeezed into the ground at column 8

    def test_trampoline_launches_player(self):
        level = Level({"name": "t", "tiles": ["S..D", "####"]})
        system = TrapSystem(level, [{"type": "trampoline", "x": 1, "y": 0}])
        player = Player(1 * T + 5, T - config.PLAYER_H)          # standing on the spring
        system.bounce(player)
        self.assertLess(player.vy, -1000)
        self.assertTrue(player.launched)

    def test_bfs_uses_trampolines(self):
        tiles = ["....D.", "...###", "......", "......", "......",
                 "......", "......", "S.....", "######"]
        self.assertIsNone(find_path({"name": "t", "tiles": tiles}))
        spring = [{"type": "trampoline", "x": 1, "y": 7}]
        self.assertIsNotNone(find_path({"name": "t", "tiles": tiles, "traps": spring}))

    def test_death_effect_ends(self):
        burst = DeathBurst(100, 100)
        for _ in range(50):
            burst.update(0.02)
        self.assertTrue(burst.done)


if __name__ == "__main__":
    unittest.main()