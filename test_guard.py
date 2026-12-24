from guard import Guard
import unittest
from unittest.mock import patch, Mock
from tempfile import TemporaryDirectory
from pathlib import Path


class GuardTest(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cid="a"*64
        self.g=Guard("cloudmedic-v12",{"storage":self.cid},Path(tmp.name)/"trial.csv")
        self.g.stop.wait=Mock(return_value=False)
        self.g.healthy=Mock(return_value=True)

    @patch("guard.subprocess.run")
    def test_restart(self,run):
        self.g.inspect=Mock(side_effect=["running","exited","exited","running"])
        self.g.watch("storage")
        self.assertEqual(self.g.state["phase"],"Recovered")
        self.assertEqual(run.call_args.args[0],["docker","start",self.cid])
        self.assertEqual(run.call_count,1)
        self.assertIn("Recovered",self.g.path.read_text())

    @patch("guard.subprocess.run")
    def test_changed(self,run):
        self.g.inspect=Mock(side_effect=["running","exited","running"])
        self.g.watch("storage")
        run.assert_not_called()
        self.assertEqual(self.g.state["phase"],"Skipped")

    @patch("guard.subprocess.run")
    def test_cancel(self,run):
        self.g.inspect=Mock(return_value="running")
        self.g.stop.set()
        self.g.watch("storage")
        run.assert_not_called()
        self.assertEqual(self.g.state["phase"],"Cancelled")

    @patch("guard.subprocess.run")
    @patch("guard.subprocess.check_output")
    def test_identity(self,check,run):
        for val in ["b"*64+"|cloudmedic-v12|storage|running",self.cid+"|other|storage|running",self.cid+"|cloudmedic-v12|orders|running"]:
            check.return_value=val
            self.g.watch("storage")
            self.assertEqual(self.g.state["phase"],"Unverified")
        run.assert_not_called()

    @patch("guard.subprocess.run")
    def test_health_verification(self,run):
        self.g.inspect=Mock(side_effect=["running","exited","exited","running","running"])
        self.g.healthy=Mock(side_effect=[True,False,True])
        self.g.watch("storage")
        self.assertEqual(self.g.healthy.call_count,3)
        self.assertEqual(self.g.state["phase"],"Recovered")
