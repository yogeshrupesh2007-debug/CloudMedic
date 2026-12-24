from replay import Recorder
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest


class HistoryTest(unittest.TestCase):
    def test_reopen(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"replay.sqlite3"
            r = Recorder(path)
            for state in ("Healthy","Offline","Offline","Healthy"):
                r.capture({"storage":state}, "Healthy", [15,68])
            r.close()
            r = Recorder(path)
            self.assertEqual(r.items[0]["status"],"Recovered")
            self.assertEqual(len(r.items[0]["frames"]),3)
            r.close()

    def test_worker(self):
        r = Recorder(":memory:")
        self.addCleanup(r.close)
        for _ in range(32):
            for worker in ("Healthy","Offline","Healthy"):
                r.capture({},worker,[])
        self.assertEqual(len(r.items),30)
        self.assertEqual(r.db.execute("select count(*) from incidents").fetchone()[0],30)
