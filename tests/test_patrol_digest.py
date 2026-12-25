import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CLI = Path(__file__).resolve().parents[1] / "tools" / "patrol_digest.py"


class PatrolDigestTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def report(self, name, text):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_cli(self, *args, check=True):
        return subprocess.run(
            [sys.executable, str(CLI), str(self.folder), *args],
            capture_output=True, encoding="utf-8", check=check,
        )

    def test_first_h1_and_filename_fallback(self):
        self.report("sub/one.md", "## Intro\n# First\n# Second")
        self.report("two.md", "## Subheading")
        result = self.run_cli().stdout
        self.assertIn("## First\n", result)
        self.assertIn("sub/one.md", result)
        self.assertNotIn("Second", result)
        self.assertIn("## two.md\n", result)

    def test_links_are_unique_per_report(self):
        self.report("a.md", "[a](https://a.org/x_(y)) <https://a.org/x_(y)> http://b.org.")
        self.report("b.md", "https://a.org/x_(y)")
        result = self.run_cli().stdout
        self.assertEqual(result.count("- <https://a.org/x_(y)>"), 2)
        self.assertEqual(result.count("- <http://b.org>"), 1)
        self.assertIn("Total links: 3", result)

    def test_ipv6_link(self):
        self.report("a.md", (
            "[local](http://[::1]:8080/report) https://a.org/doc[1]\n"
            "[lookup](https://user@[::1]/?ip=[2001:db8::1]) https://a.org/doc[1:2]"
        ))
        result = self.run_cli().stdout
        self.assertIn("- <http://[::1]:8080/report>", result)
        self.assertIn("- <https://user@[::1]/?ip=[2001:db8::1]>", result)
        self.assertIn("- <https://a.org/doc>", result)
        self.assertIn("Total links: 3", result)

    def test_autolinks_preserve_punctuation(self):
        self.report("a.md", "<https://a.org/a!> <https://a.org/a>")
        result = self.run_cli().stdout
        self.assertIn("- <https://a.org/a!>", result)
        self.assertIn("Total links: 2", result)

    def test_adjacent_markdown_destinations(self):
        self.report("a.md", "[search](https://a.org/?time=[12:30]&zone=UTC)[1](https://b.org)")
        result = self.run_cli().stdout
        self.assertIn("- <https://a.org/?time=[12:30]&zone=UTC>", result)
        self.assertIn("- <https://b.org>", result)
        self.assertIn("Total links: 2", result)

    def test_escaped_parentheses_in_destination(self):
        self.report("a.md", r"[source](https://a.org/a\)b\(c) <https://a.org/a)b(c>")
        result = self.run_cli().stdout
        self.assertIn("- <https://a.org/a)b(c>", result)
        self.assertIn("Total links: 1", result)

    def test_escape_autolink_delimiters(self):
        self.report("a.md", r"[source](https://a.org/\<tag\>/x) <https://a.org/%3Ctag%3E/x>")
        result = self.run_cli().stdout
        self.assertIn("- <https://a.org/%3Ctag%3E/x>", result)
        self.assertIn("Total links: 1", result)

    def test_findings(self):
        matches = ["干货", "缺口", "GaP", "FINDING", "Useful", "免费", "Free Credit gap"]
        self.report("one.md", "ordinary text\n- " + "\n".join(matches))
        result = self.run_cli().stdout
        self.assertNotIn("ordinary text", result)
        self.assertIn("\n".join(f"- {line}" for line in matches), result)
        self.assertIn("Total finding lines: 7", result)

    def test_date_filter_and_totals(self):
        self.report("2026-03-05/a.md", "gap https://a.org")
        self.report("sub/b-20260305.md", "useful\n免费")
        self.report("other.md", "2026-03-05 finding http://excluded.org")
        self.report("20260305.txt", "gap")
        result = self.run_cli("--date", "2026-03-05").stdout
        self.assertIn("2026-03-05/a.md", result)
        self.assertIn("sub/b-20260305.md", result)
        self.assertNotIn("other.md", result)
        self.assertTrue(result.endswith(
            "## Totals\n\n- Reports scanned: 3\n- Reports included: 2\n"
            "- Total links: 1\n- Total finding lines: 3\n"
        ))

    def test_output_file_is_skipped_on_repeat_runs(self):
        self.report("a.md", "干货")
        output = self.folder / "digest.md"
        expected = self.run_cli().stdout
        for _ in range(2):
            self.assertEqual(self.run_cli("--out", str(output)).stdout, "")
            self.assertEqual(output.read_text(encoding="utf-8"), expected)

    def test_protect_source_report(self):
        self.report("a.md", "# My report")
        path = self.folder / "a.md"
        result = self.run_cli("--out", str(path), check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(path.read_text(encoding="utf-8"), "# My report")

    def test_missing_folder(self):
        self.folder = self.folder / "missing"
        result = self.run_cli(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("folder does not exist", result.stderr)

    def test_invalid_date(self):
        result = self.run_cli("--date", "2026-02-30", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("YYYY-MM-DD", result.stderr)


if __name__ == "__main__":
    unittest.main()
