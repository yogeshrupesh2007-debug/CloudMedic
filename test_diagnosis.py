import unittest
from diagnosis import Challenge, PATTERNS, candidates, next_check


class DiagnosisTests(unittest.TestCase):
    def test_all_masks(self):
        for cause, pattern in PATTERNS.items():
            for mask in range(8):
                visible = [None if mask & (1 << i) else x for i, x in enumerate(pattern)]
                options = candidates(visible)
                self.assertIn(cause, options)
                check = next_check(visible)
                if len(options) == 1:
                    self.assertIsNone(check)
                else:
                    visible[check] = pattern[check]
                    self.assertLess(len(candidates(visible)), len(options))

    def test_practice(self):
        q = Challenge()
        self.assertEqual(q.visible(), [503,503,None])
        q.action("4", {})
        q.action("4", {})
        self.assertEqual(q.correct, 1)
        q.action("probe", {})
        self.assertEqual(q.visible(), [503]*3)
        q.capture(dict(storage="Healthy", orders="Offline", gateway="Degraded"))
        q.action("probe", {})
        self.assertTrue(q.state()["result"].startswith("Orders"))
