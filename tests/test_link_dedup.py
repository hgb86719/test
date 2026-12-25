import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.link_dedup import normalize_url


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "link_dedup.py"


def run_cli(*args, stdin=""):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=stdin, capture_output=True, text=True, check=True,
    )


class LinkDedupTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(
            normalize_url("HTTPS://User@EXAMPLE.Org:8443/Case#section"),
            "https://User@example.org:8443/Case",
        )

    def test_scoped_ipv6(self):
        result = run_cli(stdin="http://[FE80::1%25Eth0]:8080/")
        self.assertEqual(result.stdout, "http://[fe80::1%25Eth0]:8080/\n")

    def test_trailing_punctuation(self):
        result = run_cli(stdin="[article](http://EXAMPLE.org/Article_(A)).")
        self.assertEqual(result.stdout, "http://example.org/Article_(A)\n")

    def test_internal_punctuation(self):
        result = run_cli(stdin="https://a.org?q=x]y [b](https://b.org?q=x]y)")
        self.assertEqual(result.stdout, "https://a.org?q=x]y\nhttps://b.org?q=x]y\n")

        result = run_cli(stdin="<https://a.org/a)b> https://a.org/a)b "
                               "<https://a.org/?list=x,https://b.org> "
                               "https://a.org/?list=x;https://b.org")
        self.assertEqual(result.stdout, "https://a.org/a)b\n"
                                        "https://a.org/?list=x,https://b.org\n"
                                        "https://a.org/?list=x;https://b.org\n")

    def test_url_as_markdown_label(self):
        for line in ("[https://a.org](https://b.org)", "[https://a.org]:https://b.org",
                     "[https://a.org]|[https://b.org]"):
            with self.subTest(line=line):
                result = run_cli(stdin=line)
                self.assertEqual(result.stdout, "https://a.org\nhttps://b.org\n")

    def test_adjacent_links(self):
        result = run_cli(stdin="[a](https://a.org),[b](https://b.org)")
        self.assertEqual(result.stdout, "https://a.org\nhttps://b.org\n")

    def test_tracking_parameters(self):
        self.assertEqual(
            normalize_url("https://a.org?utm_source=x&q=A%20B&UTM_id=2&q=&utm_term"),
            "https://a.org?q=A%20B&q=",
        )
        self.assertEqual(normalize_url("https://a.org?utm_x=1"), "https://a.org")

    def test_stdin(self):
        result = run_cli(stdin="[link](https://B.org/X) <http://a.org>, ftp://c.org\n"
                               "https://b.org/X#again\n")
        self.assertEqual(result.stdout, "https://b.org/X\nhttp://a.org\n")
        self.assertEqual(result.stderr, "")

    def test_first_seen_order_and_counts_across_files(self):
        with TemporaryDirectory() as directory:
            first = Path(directory) / "first.md"
            second = Path(directory) / "second.txt"
            first.write_text("https://z.org?utm_id=3 http://b.org", encoding="utf-8")
            second.write_text("https://Z.org https://a.org http://b.org.", encoding="utf-8")
            result = run_cli("--count", str(first), str(second))
        self.assertEqual(result.stdout, "https://z.org\nhttp://b.org\nhttps://a.org\n")
        self.assertEqual(
            result.stderr, "total found: 5, unique kept: 3, duplicates removed: 2\n"
        )

    def test_empty_input(self):
        result = run_cli("--count")
        self.assertEqual(result.stdout, "")
        self.assertEqual(
            result.stderr, "total found: 0, unique kept: 0, duplicates removed: 0\n"
        )
