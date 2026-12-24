from unittest.mock import patch
import unittest, subprocess
from docker_lab import project_ids
class Fix(unittest.TestCase):
 @patch("docker_lab.subprocess.check_output")
 def test_retry(self,run):
    run.side_effect=[subprocess.TimeoutExpired("docker",30),"abc\n"]
    self.assertEqual(project_ids(),"abc")
    self.assertEqual([x.kwargs["timeout"] for x in run.call_args_list],[30,60])
    self.assertIn("--all",run.call_args.args[0])
    self.assertEqual(run.call_args.args[0][:2],("docker","ps"))
 @patch("docker_lab.subprocess.check_output")
 def test_fail_closed(self,run):
    run.side_effect=subprocess.TimeoutExpired("docker",60)
    with self.assertRaisesRegex(RuntimeError,"Restart Docker Desktop"):
        project_ids()
 @patch("docker_lab.subprocess.check_output",return_value="ab")
 def test_scoped(self,run):
    project_ids("orders")
    self.assertIn("label=com.docker.compose.project=cloudmedic-v12",run.call_args.args[0])
    self.assertIn("label=com.docker.compose.service=orders",run.call_args.args[0])
