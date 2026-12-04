import unittest

from db.database import Database

LEVEL = {"name": "T", "tiles": ["S..D", "####"],
         "traps": [{"type": "spike", "x": 1, "y": 0}]}


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")   # fresh in-memory database per test

    def tearDown(self):
        self.db.close()

    def test_register_and_login(self):
        uid = self.db.create_user("zeth", "secret123")
        self.assertEqual(self.db.verify_user("zeth", "secret123"), uid)
        self.assertIsNone(self.db.verify_user("zeth", "wrong-pass"))

    def test_duplicate_username_rejected(self):
        self.db.create_user("zeth", "secret123")
        with self.assertRaises(ValueError):
            self.db.create_user("ZETH", "secret123")

    def test_short_password_rejected(self):
        with self.assertRaises(ValueError):
            self.db.create_user("zeth", "123")

    def test_level_crud(self):
        lid = self.db.save_level(LEVEL)
        self.assertEqual(self.db.get_level(lid)["traps"], LEVEL["traps"])
        self.db.update_level(lid, {**LEVEL, "name": "T2", "traps": []})
        self.assertEqual(self.db.get_level(lid)["name"], "T2")
        self.assertEqual(self.db.get_level(lid)["traps"], [])
        self.db.delete_level(lid)
        with self.assertRaises(ValueError):
            self.db.get_level(lid)

    def test_deleting_user_removes_their_runs_and_deaths(self):
        uid = self.db.create_user("zeth", "secret123")
        lid = self.db.save_level(LEVEL)
        rid = self.db.start_run(uid, lid)
        self.db.record_death(rid, 10.0, 20.0, "spike")
        self.db.delete_user(uid)
        self.assertEqual(self.db.get_death_points(lid), [])

    def test_rename_to_taken_name_rejected(self):
        self.db.create_user("zeth", "secret123")
        uid = self.db.create_user("ana", "secret123")
        with self.assertRaises(ValueError):
            self.db.rename_user(uid, "Zeth")
            
if __name__ == "__main__":
    unittest.main()