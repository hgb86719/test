import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CLI = Path(__file__).resolve().parents[1] / "tools" / "credit_tracker.py"


class CreditTrackerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cwd = Path(directory.name)
        self.data = self.cwd / "credits.json"

    def cli(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, str(CLI), *args],
            cwd=self.cwd,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, status, result.stderr or result.stdout)
        return result

    def test_add_update_list_remove(self):
        self.cli("add", "Trial", "--amount", "$5", "--expires", "2027-01-02")
        self.cli("add", "Trial", "--amount", "20 credits", "--expires", "2027-01-03",
                 "--note", "renewed")
        self.assertEqual(json.loads(self.data.read_text())["Trial"]["note"], "renewed")
        result = self.cli("list", "--today", "2027-01-01")
        self.assertEqual(result.stdout.splitlines()[1:], ["Trial\t20 credits\t2027-01-03\t2"])
        self.cli("remove", "Trial")
        self.assertNotIn("Trial", self.cli("list").stdout)

    def test_alternate_file(self):
        self.cli("--file", "other.json", "add", "Trial", "--amount", "$5",
                 "--expires", "2027-01-02")
        self.assertIn("Trial", self.cli("list", "--file", "other.json").stdout)
        self.assertFalse(self.data.exists())

    def add_deadlines(self):
        for name, expiry in [
            ("Later", "2027-01-09"),
            ("Boundary", "2027-01-08"),
            ("Expired", "2026-12-31"),
            ("Today", "2027-01-01"),
        ]:
            self.cli("add", name, "--amount", "$1", "--expires", expiry)

    def test_expiry_order_and_within(self):
        self.add_deadlines()
        args = ("--today", "2027-01-01", "list")
        rows = self.cli(*args).stdout.splitlines()[1:]
        self.assertEqual(rows, [
            "Expired\t$1\t2026-12-31\t-1",
            "Today\t$1\t2027-01-01\t0",
            "Boundary\t$1\t2027-01-08\t7",
            "Later\t$1\t2027-01-09\t8",
        ])
        filtered = self.cli(*args, "--within", "7").stdout.splitlines()[1:]
        self.assertEqual(filtered, rows[:3])

    def test_check_windows(self):
        self.add_deadlines()
        result = self.cli("check", "--today", "2027-01-01", status=1)
        warnings = result.stdout.splitlines()
        self.assertEqual(len(warnings), 3)
        for name, line in zip(["Expired", "Today", "Boundary"], warnings):
            self.assertIn(f"WARNING: {name}", line)
        args = ("--today", "2026-12-30", "check", "--days")
        self.assertEqual(self.cli(*args, "0").stdout.strip(), "OK")
        self.assertIn("Expired", self.cli(*args, "1", status=1).stdout)

    def test_missing_and_empty_file(self):
        self.assertEqual(self.cli("check").stdout.strip(), "OK")
        self.assertEqual(len(self.cli("list").stdout.splitlines()), 1)
        self.assertFalse(self.data.exists())
        for contents in ("", "  \n"):
            self.data.write_text(contents)
            self.assertEqual(self.cli("check").stdout.strip(), "OK")

    @unittest.skipUnless(sys.platform != "win32", "POSIX file permissions")
    def test_private_file_stays_private(self):
        self.data.touch(mode=0o600)
        self.cli("add", "Trial", "--amount", "$5", "--expires", "2027-01-02")
        self.assertEqual(self.data.stat().st_mode & 0o077, 0)

    @unittest.skipIf(sys.platform == "win32", "symlinks may require privileges")
    def test_update_through_symlink(self):
        self.data.symlink_to("target.json")
        self.cli("add", "Trial", "--amount", "$5", "--expires", "2027-01-02")
        self.assertTrue(self.data.is_symlink())
        self.assertIn("Trial", self.cli("--file", "target.json", "list").stdout)

    def test_malformed_file_is_a_check_error(self):
        self.data.write_text("{")
        result = self.cli("check", status=2)
        self.assertIn("credits.json", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_busy_file_rejects_second_writer(self):
        lock = self.cwd / ".credits.json.lock"
        lock.mkdir()
        args = ("add", "Trial", "--amount", "$5", "--expires", "2027-01-02")
        self.assertIn("busy", self.cli(*args, status=2).stderr)
        self.assertFalse(self.data.exists())
        lock.rmdir()
        self.cli(*args)
        self.assertFalse(lock.exists())

    def test_invalid_parent_cannot_redirect_edits(self):
        self.data.write_text("{}")
        self.cli("--file", "missing/../credits.json", "add", "Trial",
                 "--amount", "$5", "--expires", "2027-01-02", status=2)
        self.assertEqual(self.data.read_text(), "{}")

    def test_invalid_dates(self):
        result = self.cli("add", "Trial", "--amount", "$5", "--expires", "2027-02-29",
                          status=2)
        self.assertIn("invalid date", result.stderr)
        result = self.cli("check", "--today", "20270101", status=2)
        self.assertIn("YYYY-MM-DD", result.stderr)
        self.assertFalse(self.data.exists())
