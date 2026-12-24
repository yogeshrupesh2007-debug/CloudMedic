import unittest
from cloudmedic import Monitor


class RecoveryTest(unittest.TestCase):
    def setUp(self):
        self.lab = Monitor()
        self.addCleanup(self.lab.recorder.close)
        self.addCleanup(self.lab.lab.close)
        self.addCleanup(self.lab.stop)
        self.lab.check()
        self.assertEqual(self.lab.status, "Healthy")

    def test_automatic(self):
        self.lab.action("stop")
        self.assertEqual(self.lab.status, "Offline")
        self.lab.down_since -= 6
        self.lab.attempt -= 6
        self.lab.check()
        self.assertEqual(self.lab.status, "Healthy")
        self.assertEqual(self.lab.recoveries, 1)

    def test_manual(self):
        self.lab.action("toggle")
        self.lab.action("stop")
        self.lab.down_since -= 6
        self.lab.attempt -= 6
        self.lab.check()
        self.assertEqual(self.lab.status, "Offline")
        self.lab.action("recover")
        self.assertEqual(self.lab.recoveries, 1)


if __name__ == "__main__":
    unittest.main()
