import contextlib
import io
from pathlib import Path
import runpy
import subprocess
import unittest
from unittest.mock import patch


teardown = runpy.run_path(str(Path(__file__).resolve().parents[1] / "bin/kubernetes"))["teardown"]


class TeardownTests(unittest.TestCase):
    def test_inventory_supports_helm_3_and_4_before_removing_releases_and_volumes(self):
        calls = []

        def run(*args, **kwargs):
            calls.append((args, kwargs))
            if args[:2] == ("helm", "list"):
                self.assertNotIn("--all", args)
                for status in ("deployed", "failed", "pending", "uninstalled",
                               "superseded", "uninstalling"):
                    self.assertIn(f"--{status}", args)
                # Inherit stderr so inventory errors are visible to the user.
                self.assertNotIn("capture_output", kwargs)
                self.assertNotIn("stderr", kwargs)
                return subprocess.CompletedProcess(args, 0, '[{"name":"test-app"}]')
            return subprocess.CompletedProcess(args, 0)

        with patch.dict(teardown.__globals__, run=run), contextlib.redirect_stdout(io.StringIO()):
            teardown([{"release": "test-app"}], "test-context", shared=True, volumes=True)

        self.assertEqual([args[:2] for args, _ in calls[:2]],
                         [("helm", "list"), ("helm", "list")])
        self.assertEqual(calls[2][0][:3], ("helm", "uninstall", "test-app"))
        self.assertEqual(calls[-1][0][0], "kubectl")
        self.assertIn("data-postgres-0", calls[-1][0])
        self.assertIn("data-azurite-0", calls[-1][0])
        for args, _ in calls:
            self.assertEqual(args[args.index("--kube-context") + 1] if "--kube-context" in args
                             else args[args.index("--context") + 1], "test-context")

    def test_inventory_failure_stops_before_any_deletions(self):
        calls = []

        def run(*args, **kwargs):
            calls.append(args)
            if len(calls) == 2:
                raise subprocess.CalledProcessError(1, args)
            return subprocess.CompletedProcess(args, 0, '[{"name":"test-app"}]')

        with patch.dict(teardown.__globals__, run=run), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(subprocess.CalledProcessError):
                teardown([{"release": "test-app"}], "test-context", shared=True, volumes=True)
        self.assertTrue(all(args[:2] == ("helm", "list") for args in calls))


if __name__ == "__main__":
    unittest.main()
