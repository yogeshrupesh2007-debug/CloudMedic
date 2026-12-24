import unittest
from advisor import advise, ORDER, PATTERNS


class AdviceTest(unittest.TestCase):
    def test_single_failure(self):
        for key, root in PATTERNS.items():
            result = advise(dict(zip(ORDER,key)),key[-1],[],False,False)
            self.assertIn(root.title(), result["title"])
            self.assertIn("Restart now" if root=="worker" else "Restore "+root,result["action"])

    def test_unknown(self):
        for state in ("Offline","Unreachable"):
            result = advise(dict(storage=state, orders="Offline", gateway="Degraded"), "Healthy",[],True,True)
            self.assertEqual(result["title"],"More evidence needed")

    def test_history(self):
        fault = dict(zip(ORDER,next(iter(PATTERNS))))
        ok = dict.fromkeys(ORDER,"Healthy")
        frames = [dict(states=fault,time="2026-01-01T00:00:00"),dict(states=ok,time="2026-01-01T00:00:15")]
        case = dict(status="Recovered",frames=frames)
        result = advise(fault,"Healthy",[case,dict(case,status="Recording"),dict(case,truncated=True)],True,True)
        self.assertIn("recoveries: 1", result["history"])
        self.assertIn("18 seconds",result["action"])
