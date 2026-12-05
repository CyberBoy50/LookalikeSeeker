"""Tests for the CLI: exit codes, JSON output, file input, rules."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from lookalikeseeker.cli import main


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestCheckCommand(unittest.TestCase):
    def test_findings_exit_1(self):
        code, out, _ = run(["check", "--brand", "fleetzone", "f1eetzone"])
        self.assertEqual(code, 1)
        self.assertIn("CRITICAL", out)

    def test_clean_exit_0(self):
        code, out, _ = run(["check", "--brand", "fleetzone", "bluesky"])
        self.assertEqual(code, 0)
        self.assertIn("LOW", out)

    def test_no_candidates_exit_2(self):
        code, _, err = run(["check", "--brand", "fleetzone"])
        self.assertEqual(code, 2)
        self.assertIn("no candidates", err)

    def test_missing_file_exit_2(self):
        code, _, _ = run(["check", "--brand", "fleetzone",
                          "--file", "/nonexistent/candidates.txt"])
        self.assertEqual(code, 2)

    def test_file_input(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
            fh.write("# comment\n\nf1eetzone\nbluesky\n")
            path = fh.name
        try:
            code, out, _ = run(["check", "--brand", "fleetzone", "--file", path])
            self.assertEqual(code, 1)
            self.assertIn("Candidates:      2", out)
        finally:
            os.unlink(path)

    def test_json_output(self):
        code, out, _ = run(["check", "--brand", "fleetzone",
                            "--format", "json", "f1eetzone", "bluesky"])
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["brand"], "fleetzone")
        self.assertEqual(payload["summary"]["by_verdict"]["CRITICAL"], 1)
        self.assertEqual(payload["results"][0]["candidate"], "f1eetzone")
        self.assertIn("LS-001", [s["rule"] for s in payload["results"][0]["signals"]])

    def test_fail_on_medium(self):
        code, _, _ = run(["check", "--brand", "fleetzone",
                          "--fail-on", "medium", "fletzome"])
        self.assertEqual(code, 1)

    def test_fail_on_critical_ignores_high(self):
        code, _, _ = run(["check", "--brand", "fleetzone",
                          "--fail-on", "critical", "fleetzone_official"])
        self.assertEqual(code, 0)

    def test_output_file(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as fh:
            path = fh.name
        try:
            code, out, _ = run(["check", "--brand", "fleetzone",
                                "--format", "json", "--output", path, "f1eetzone"])
            self.assertEqual(code, 1)
            self.assertEqual(out, "")
            with open(path, encoding="utf-8") as fh:
                payload = json.loads(fh.read())
            self.assertEqual(payload["results"][0]["verdict"], "CRITICAL")
        finally:
            os.unlink(path)


class TestVariantsCommand(unittest.TestCase):
    def test_variants_text(self):
        code, out, _ = run(["variants", "--brand", "fleetzone", "--limit", "10"])
        self.assertEqual(code, 1)  # CRITICAL variants exist, default fail-on high
        self.assertIn("Brand-Watch Variant List", out)

    def test_variants_json(self):
        code, out, _ = run(["variants", "--brand", "fleetzone",
                            "--format", "json", "--limit", "10"])
        payload = json.loads(out)
        self.assertEqual(len(payload["variants"]), 10)
        self.assertEqual(payload["variants"][0]["verdict"], "CRITICAL")

    def test_variants_bad_limit(self):
        code, _, _ = run(["variants", "--brand", "fleetzone", "--limit", "0"])
        self.assertEqual(code, 2)


class TestRulesAndVersion(unittest.TestCase):
    def test_rules_lists_all(self):
        code, out, _ = run(["rules"])
        self.assertEqual(code, 0)
        self.assertIn("LS-001", out)
        self.assertIn("LS-017", out)
        self.assertIn("Skeleton identity", out)

    def test_version(self):
        with self.assertRaises(SystemExit) as ctx:
            run(["--version"])
        self.assertEqual(ctx.exception.code, 0)

    def test_no_command_exit_2(self):
        with self.assertRaises(SystemExit) as ctx:
            run([])
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
