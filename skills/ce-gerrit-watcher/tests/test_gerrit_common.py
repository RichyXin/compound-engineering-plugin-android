import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPTS = Path(__file__).parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location("gerrit_common", SCRIPTS / "gerrit_common.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GerritCommonTest(unittest.TestCase):
    @patch.object(MODULE.subprocess, "run")
    def test_ssh_query_retries_once_after_connection_failure(self, run):
        run.side_effect = [
            subprocess.CalledProcessError(255, ["ssh"], stderr="Connection reset"),
            subprocess.CompletedProcess(["ssh"], 0, '{"number":1}\n', ""),
        ]

        result = MODULE.ssh_query(
            {"host": "git.example", "port": 29418, "user": "reviewer"},
            "gerrit query status:open --format JSON",
        )

        self.assertEqual([{"number": 1}], result)
        self.assertEqual(2, run.call_count)
        command = run.call_args.args[0]
        self.assertIn("ConnectTimeout=10", command)
        self.assertIn("ServerAliveInterval=10", command)


if __name__ == "__main__":
    unittest.main()
