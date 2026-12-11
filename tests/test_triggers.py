import unittest

import pygame

from game import config
from game.level import Level
from game.traps import TrapSystem

T = config.TILE


class TriggerTests(unittest.TestCase):
    def test_reset_forgets_moving_walls(self):
        level = Level({"name": "t", "tiles": ["S.....D", "#######"]})
        system = TrapSystem(level, [{"type": "pusher", "x": 3, "y": 0, "w": 1, "h": 1,
                                     "hidden": False, "trigger_x": 6}])
        system.update(0.016, pygame.FRect(0, 0, 20, 26))
        self.assertEqual(len(level.blockers), 1)
        system.reset()
        self.assertEqual(level.blockers, [])        # no invisible wall after dying

    def test_trap_waits_until_player_is_inside_radius(self):
        level = Level({"name": "t", "tiles": ["S.....D", "#######"]})
        system = TrapSystem(level, [{"type": "spike", "x": 3, "y": 0, "trigger_x": 0, "radius": 1}])
        spike = system.traps[0]
        system.update(0.016, pygame.FRect(3 * T, 400, 20, 26))   # right column, far below
        self.assertFalse(spike.active)
        system.update(0.016, pygame.FRect(3 * T + 5, 2, 20, 26))  # next to it
        self.assertTrue(spike.active)

    def test_trap_triggers_both_directions_by_default(self):
        level = Level({"name": "t", "tiles": ["S.....D", "#######"]})
        system = TrapSystem(level, [{"type": "spike", "x": 5, "y": 0, "trigger_x": 3, "radius": 1}])
        spike = system.traps[0]
        # Start left of trigger, walk right across it
        system.update(0.016, pygame.FRect(2 * T, 0, 20, 26))
        self.assertFalse(spike.active or spike in system.armed)
        system.update(0.016, pygame.FRect(4 * T, 0, 20, 26))
        self.assertTrue(spike.active or spike in system.armed)
        # Reset and walk right-to-left
        system.reset()
        spike = system.traps[0]
        system.update(0.016, pygame.FRect(5 * T, 0, 20, 26))
        self.assertFalse(spike.active or spike in system.armed)
        system.update(0.016, pygame.FRect(2 * T, 0, 20, 26))
        self.assertTrue(spike.active or spike in system.armed)

    def test_left_to_right_only_trap(self):
        level = Level({"name": "t", "tiles": ["S.....D", "#######"]})
        system = TrapSystem(level, [{"type": "spike", "x": 5, "y": 0, "trigger_x": 3, "radius": 1,
                                     "trigger_dir": "left_to_right"}])
        spike = system.traps[0]
        # Walk right-to-left across trigger (should NOT arm)
        system.update(0.016, pygame.FRect(5 * T, 0, 20, 26))
        self.assertFalse(spike in system.armed)
        system.update(0.016, pygame.FRect(2 * T, 0, 20, 26))
        self.assertFalse(spike in system.armed)
        # Walk left-to-right across trigger (should arm, then fire when in range)
        system.update(0.016, pygame.FRect(4 * T, 0, 20, 26))
        self.assertTrue(spike.active or spike in system.armed)

    def test_right_to_left_only_trap(self):
        level = Level({"name": "t", "tiles": ["S.....D", "#######"]})
        system = TrapSystem(level, [{"type": "spike", "x": 5, "y": 0, "trigger_x": 3, "radius": 1,
                                     "trigger_dir": "right_to_left"}])
        spike = system.traps[0]
        # Walk left-to-right across trigger (should NOT arm)
        system.update(0.016, pygame.FRect(2 * T, 0, 20, 26))
        self.assertFalse(spike in system.armed)
        system.update(0.016, pygame.FRect(4 * T, 0, 20, 26))
        self.assertFalse(spike in system.armed)
        # Walk right-to-left across trigger (should arm)
        system.update(0.016, pygame.FRect(2 * T, 0, 20, 26))
        self.assertTrue(spike.active or spike in system.armed)


if __name__ == "__main__":
    unittest.main()