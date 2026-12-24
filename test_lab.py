import unittest
from services import Lab, call


class ChainTest(unittest.TestCase):
    def test_chain(self):
        lab = Lab()
        self.addCleanup(lab.close)
        log = lambda _: None
        lab.action("fail-storage", log)
        self.assertEqual(list(lab.states.values()), ["Offline", "Degraded", "Degraded"])
        lab.deadlines["storage"] = 0
        lab.check(log)
        self.assertEqual(set(lab.states.values()), {"Healthy"})
        lab.action("lab-toggle", log)
        lab.action("fail-orders", log)
        lab.deadlines["orders"] = 0
        lab.check(log)
        self.assertEqual(list(lab.states.values()), ["Healthy", "Offline", "Degraded"])
        lab.action("restore-orders", log)
        self.assertEqual(set(lab.states.values()), {"Healthy"})
