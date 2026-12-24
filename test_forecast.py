import unittest
from forecast import Forecast


class TestForecast(unittest.TestCase):
    def setUp(self):
        self.f = Forecast(":memory:")
        self.addCleanup(self.f.close)

    def test_live(self):
        for i in range(60):
            self.f.observe([10+i, 70], i)
        state = self.f.state()
        self.assertEqual(state["mae"], [0, 0, 30, 0, 30, 0])
        self.assertEqual(state["evaluated"], 1)
        self.assertFalse(state["live"][1]["alert"])
        self.assertEqual(state["live"][0]["method"],"Last reading")
        for i in range(60,69):
            self.f.observe([10+i, 70], i)
        self.assertEqual(self.f.live[0]["method"],"Trend")
        self.assertTrue(self.f.live[0]["alert"])
        self.assertEqual(self.f.db.execute("select count(*) from readings").fetchone()[0],69)
        self.f.observe([50, 50], 80)
        self.assertFalse(self.f.live)

    def test_demo(self):
        self.f.simulate()
        self.assertEqual(self.f.demo["estimate"],96.3)
        self.assertEqual(self.f.demo["warning"],"90% in about 21 s")
        self.assertFalse(self.f.rows)
        self.assertFalse(self.f.saved)
