import unittest
from unittest.mock import patch
from docker_lab import parse_stats, preflight, run
import os


class LauncherTests(unittest.TestCase):
    def test_stats(self):
        ids = {"gateway":"0123456789abcdef", "orders":"f"*64}
        result = parse_stats("0123456789ab|0.20%|21MiB / 4GiB\ninvalid",ids)
        self.assertEqual(result,{"gateway":{"id":"0123456789ab","cpu":"0.20%","memory":"21MiB / 4GiB"}})

    @patch("docker_lab.shutil.which",return_value=None)
    def test_missing(self, which):
        with self.assertRaisesRegex(RuntimeError,"CLI missing"):
            preflight()

    @patch("docker_lab.shutil.which",return_value="docker")
    @patch("docker_lab.output",return_value="ssh://example.invalid")
    def test_remote(self, output, which):
        with self.assertRaisesRegex(RuntimeError,"local Docker"):
            preflight()

    @patch.dict(os.environ)
    @patch("docker_lab.preflight")
    @patch("docker_lab.subprocess.run")
    @patch("docker_lab.output",side_effect=["a"*64,"b"*64,"c"*64])
    @patch("services.call",return_value="Healthy")
    @patch("docker_lab.ContainerStats")
    @patch("cloudmedic.main")
    def test_start_stop(self, main, stats, call, output, cli, pre):
        cli.return_value.returncode=0
        run()
        main.assert_called_once_with(docker=True, stats=stats.return_value)
        self.assertEqual(call.call_count,3)
        self.assertEqual(cli.call_args.args[0][-1],"down")
