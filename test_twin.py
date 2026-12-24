import itertools
import unittest
from twin import CHAIN, Experiment, compare, project
from services import Lab


class TestTwin(unittest.TestCase):
    def test_all_combinations(self):
        lab = Lab()
        self.addCleanup(lab.close)
        lab.auto = False
        def send(op, n):
            lab.action(op+"-"+n, lambda _: None)
        for bits in itertools.product([0,1],repeat=3):
            faults = [n for n,b in zip(CHAIN,bits) if b]
            for n in CHAIN:
                send("fail" if n in faults else "restore", n)
            original = lab.states.copy()
            rows = compare(lab.states)
            self.assertEqual(len(rows),4)
            self.assertEqual(lab.states, original)
            for row in rows:
                n = row["target"]
                if n:
                    send("restore", n)
                self.assertEqual(row["after"],lab.states)
                if n in faults:
                    send("fail", n)

    def test_missing(self):
        self.assertEqual(compare(dict(project([]),storage="Unreachable")),[])

    def test_expired(self):
        t = Experiment()
        t.freeze(project(["storage"]))
        t.observe(project([]))
        t.observe(project([]),"restore-storage")
        self.assertEqual(t.data["status"],"Expired")

    def test_mismatch(self):
        t = Experiment()
        t.freeze(project(["storage"]))
        t.observe(project(["orders"]),"restore-storage")
        self.assertEqual(t.data["matches"],1)
