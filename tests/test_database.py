import unittest

from db.database import Database

LEVEL = {"name": "T", "tiles": ["S..D", "####"],
         "traps": [{"type": "spike", "x": 1, "y": 0}]}


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")   # fresh in-memory database per test

    def tearDown(self):
        self.db.close()

    def test_create_and_list_players(self):
        pid = self.db.create_player("Zeth")
        self.assertEqual(self.db.list_players(), [{"id": pid, "username": "Zeth"}])

    def test_duplicate_name_rejected_ignoring_case(self):
        self.db.create_player("Zeth")
        with self.assertRaises(ValueError):
            self.db.create_player("zeth")

    def test_names_are_cleaned_and_validated(self):
        self.db.create_player("  Zeth   Manalo ")
        self.assertEqual(self.db.list_players()[0]["username"], "Zeth Manalo")
        with self.assertRaises(ValueError):
            self.db.create_player("x")
        with self.assertRaises(ValueError):
            self.db.create_player("bad!name")

    def test_rename_to_taken_name_rejected(self):
        self.db.create_player("Zeth")
        pid = self.db.create_player("Ana")
        with self.assertRaises(ValueError):
            self.db.rename_player(pid, "ZETH")

    def test_level_crud(self):
        lid = self.db.save_level(LEVEL)
        self.assertEqual(self.db.get_level(lid)["traps"], LEVEL["traps"])
        self.db.update_level(lid, {**LEVEL, "name": "T2", "traps": []})
        self.assertEqual(self.db.get_level(lid)["name"], "T2")
        self.assertEqual(self.db.get_level(lid)["traps"], [])
        self.db.delete_level(lid)
        with self.assertRaises(ValueError):
            self.db.get_level(lid)

    def test_deleting_player_removes_their_runs_and_deaths(self):
        pid = self.db.create_player("Zeth")
        lid = self.db.save_level(LEVEL)
        rid = self.db.start_run(pid, lid)
        self.db.record_death(rid, 10.0, 20.0, "spike")
        self.db.delete_player(pid)
        self.assertEqual(self.db.get_death_points(lid), [])

    def test_story_levels_are_protected(self):
        self.db.sync_official_levels([LEVEL])
        lid = self.db.list_levels(official=True)[0]["id"]
        with self.assertRaises(ValueError):
            self.db.delete_level(lid)
        with self.assertRaises(ValueError):
            self.db.update_level(lid, LEVEL)

    def test_sync_updates_existing_story_level(self):
        self.db.sync_official_levels([LEVEL])
        self.db.sync_official_levels([{**LEVEL, "traps": []}])
        levels = self.db.list_levels(official=True)
        self.assertEqual(len(levels), 1)
        self.assertEqual(self.db.get_level(levels[0]["id"])["traps"], [])

    def test_sync_removes_orphaned_story_levels(self):
        self.db.sync_official_levels([LEVEL, {**LEVEL, "name": "L2"}])
        self.assertEqual(len(self.db.list_levels(official=True)), 2)
        self.db.sync_official_levels([LEVEL])
        self.assertEqual(len(self.db.list_levels(official=True)), 1)
        self.assertEqual(self.db.list_levels(official=True)[0]["name"], "T")


if __name__ == "__main__":
    unittest.main()