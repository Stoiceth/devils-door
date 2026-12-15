import unittest

import pygame

from game import config
from game.level import Level
from dsa.linked_queue import Queue
from game.traps import Cannon, Crumble, Devil, Shot, TrapSystem, circle_hits_rect

T = config.TILE


class TrapTests(unittest.TestCase):
    def test_devil_follows_trail_with_delay(self):
        devil = Devil({"type": "devil", "delay": 0.5})
        devil.update(0.1, None, pygame.FRect(100, 100, 20, 26))   # first position recorded
        devil.update(0.45, None, pygame.FRect(300, 100, 20, 26))
        self.assertIsNone(devil.pos)                               # not 0.5s behind yet
        devil.update(0.1, None, pygame.FRect(300, 100, 20, 26))
        self.assertEqual(devil.pos, (110, 113))                    # exactly where the player was

    def test_placed_devil_starts_at_its_spot(self):
        devil = Devil({"type": "devil", "delay": 0.5, "x": 8, "y": 1})
        # Standing on the bottom of its cell, like the player would.
        self.assertEqual(devil.body.midbottom, ((8 + 0.5) * T, (1 + 1) * T))
        self.assertEqual(devil.pos, devil.body.center)

    def test_placed_devil_waits_until_player_comes_close(self):
        level = Level({"name": "t", "tiles": [
            "..........",
            "S........D",
            "##########",
        ]})
        devil = Devil({"type": "devil", "delay": 0.5, "x": 8, "y": 1})
        spawn = devil.pos
        px, py = level.spawn_pos()
        far = pygame.FRect(px, py, config.PLAYER_W, config.PLAYER_H)   # 7 tiles away
        for _ in range(40):
            devil.update(0.1, level, far)
        self.assertEqual(devil.pos, spawn)              # never snapped to the player
        self.assertFalse(devil.awake)
        self.assertEqual(devil.anim_state, "idle")

    def test_placed_devil_wakes_and_chases_player(self):
        level = Level({"name": "t", "tiles": [
            "..........",
            "S........D",
            "##########",
        ]})
        devil = Devil({"type": "devil", "delay": 0.5, "x": 3, "y": 1})
        spawn = devil.pos
        px, py = level.spawn_pos()
        player = pygame.FRect(px, py, config.PLAYER_W, config.PLAYER_H)   # 3 tiles away
        for _ in range(20):                                         # 1/3 second
            devil.update(1 / 60, level, player)
        self.assertTrue(devil.awake)                                # close enough to notice
        self.assertEqual(devil.anim_state, "chase")
        self.assertLess(devil.pos[0], spawn[0])                     # moved toward the player

    def test_placed_devil_chases_around_wall(self):
        level = Level({"name": "t", "tiles": [
            "#######",
            "#S.#.D#",
            "#.....#",
            "#######",
        ]})
        devil = Devil({"type": "devil", "delay": 0.5, "x": 4, "y": 1})
        player = pygame.FRect(T + 5, 2 * T - config.PLAYER_H,
                              config.PLAYER_W, config.PLAYER_H)   # standing on the floor
        visited = set()
        closest = float("inf")
        for _ in range(120):                                        # 2 seconds
            devil.update(1 / 60, level, player)
            cell = (int(devil.pos[0] // T), int(devil.pos[1] // T))
            visited.add(cell)
            self.assertFalse(level.is_solid(*cell),
                             f"devil entered a wall at {cell}")
            closest = min(closest, abs(devil.pos[0] - player.centerx)
                          + abs(devil.pos[1] - player.centery))
        self.assertIn((4, 2), visited)                              # went down around the wall
        self.assertNotIn((3, 1), visited)                           # never crossed the wall
        self.assertLess(closest, 30)                                # reached the player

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

    def test_upward_shot_expires_off_screen(self):
        level = Level({"name": "t", "tiles": ["S.D", "..."]})
        shot = Shot(45, 400, 0, -260, bomb=False)
        for _ in range(120):                      # 2 seconds, enough to leave the top
            shot.update(1 / 60, level)
        self.assertTrue(shot.done)                # no ceiling, so it must not live forever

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