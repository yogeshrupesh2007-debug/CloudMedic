import unittest
from detector import Detector


class DetectorTest(unittest.TestCase):
    def test_scoring_and_separation(self):
        d = Detector()
        self.assertIsNone(d.simulate())
        for i in range(60):
            d.observe([10+i%10, 50+i%7])
        self.assertIsNone(d.live)
        d.observe([15, 53])
        self.assertEqual(d.live["label"], "Typical")
        d.simulate()
        self.assertEqual(d.demo["label"], "Unusual")
        self.assertEqual(d.live["label"], "Typical")
        self.assertEqual(len(d.rows), 60)
