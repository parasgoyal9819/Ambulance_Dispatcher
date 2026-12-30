import os
import tempfile
import unittest
from dispatcher import Dispatcher


class DispatcherTest(unittest.TestCase):
    def setUp(self):
        self.app = Dispatcher(":memory:")

    def add(self, place, severity):
        return self.app.register("Test", "9999999999", place, "test", severity)

    def test_priority_and_ties(self):
        a, b, c = self.add("Market", 3), self.add("Market", 9), self.add("Market", 9)
        self.assertEqual([r[0] for r in self.app.dispatch()], [b, c, a])

    def test_nearest_ambulance_and_route(self):
        self.add("Bus Stand", 5)
        self.assertEqual(
            self.app.dispatch()[0][1:], ("A02", ["College", "Bus Stand"], 5)
        )

    def test_waits_when_fleet_busy_then_dispatches(self):
        ids = [self.add("Market", 5) for _ in range(5)]
        self.assertEqual(len(self.app.dispatch()), 4)
        self.assertEqual(self.app.dispatch(), [])
        self.app.complete("a04")
        self.assertEqual(self.app.dispatch()[0][:2], (ids[4], "A04"))

    def test_invalid_input(self):
        for args in [
            ("", "9999999999", "Market", "x", 5),
            ("A", "12", "Market", "x", 5),
            ("A", "9999999999", "Moon", "x", 5),
            ("A", "9999999999", "Market", "x", 11),
        ]:
            with self.assertRaises(ValueError):
                self.app.register(*args)
        with self.assertRaises(ValueError):
            self.app.complete("A01")

    def test_data_persists(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "t.db")
            first = Dispatcher(path)
            first.register("A", "9999999999", "market", "x", 5)
            first.db.close()
            second = Dispatcher(path)
            self.assertEqual(len(second.rows("emergencies")), 1)
            second.db.close()


if __name__ == "__main__":
    unittest.main()
