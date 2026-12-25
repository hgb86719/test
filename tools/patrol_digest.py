"""Summarize Markdown patrol reports using only the standard library."""

import argparse
from datetime import date
from pathlib import Path
import re
import sys


H1 = re.compile(r"^ {0,3}#[ \t]+(.+?)\s*$", re.MULTILINE)
URL = re.compile(r"""https?://[^\s<>"'“”‘’\x60\[\]，。；！？（）]+""", re.IGNORECASE)
FINDING = re.compile(r"干货|缺口|gap|finding|useful|免费|free credit", re.IGNORECASE)


def source_links(text):
    links = {}
    for match in URL.finditer(text):
        url = match.group().rstrip(".,;:!?")
        # Remove Markdown closing delimiters but keep balanced URL parentheses.
        extra = url.count(")") - url.count("(")
        if extra > 0:
            trailing = len(url) - len(url.rstrip(")"))
            url = url[:len(url) - min(extra, trailing)]
        links[url] = None
    return list(links)


def digest(folder, day=None, output=None):
    lines = ["# Patrol digest", ""]
    scanned = included = total_links = total_findings = 0
    for path in sorted(folder.rglob("*.md")):
        if not path.is_file() or path.resolve() == output:
            continue
        scanned += 1
        if day and day not in str(path) and day.replace("-", "") not in str(path):
            continue

        included += 1
        text = path.read_text(encoding="utf-8-sig")
        heading = H1.search(text)
        title = re.sub(r"[ \t]+#+$", "", heading[1]) if heading else path.name
        findings = [line.strip() for line in text.splitlines() if FINDING.search(line)]
        links = source_links(text)
        total_findings += len(findings)
        total_links += len(links)

        lines.extend([f"## {title}", "", f"File: `{path.relative_to(folder)}`", ""])
        lines.extend(["### Findings and gaps", ""])
        for finding in findings:
            content = re.sub(r"^[-*+]\s+", "", finding)
            lines.append(f"- {content}")
        lines.extend(["", "### Source links", ""])
        lines.extend(f"- <{url}>" for url in links)
        lines.append("")

    lines.extend([
        "## Totals",
        "",
        f"- Reports scanned: {scanned}",
        f"- Reports included: {included}",
        f"- Total links: {total_links}",
        f"- Total finding lines: {total_findings}",
    ])
    return "\n".join(lines) + "\n"


def parse_date(value):
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError("expected a valid date in YYYY-MM-DD format")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--date", type=parse_date, metavar="YYYY-MM-DD",
                        help="match dates in report paths (YYYY-MM-DD or YYYYMMDD)")
    parser.add_argument("--out", type=Path, metavar="FILE", help="write here instead of stdout")
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error(f"folder does not exist or is not a directory: {args.folder}")

    try:
        output = args.out.resolve() if args.out else None
        markdown = digest(args.folder, args.date, output)
        if output:
            output.write_text(markdown, encoding="utf-8")
        else:
            sys.stdout.write(markdown)
    except (OSError, UnicodeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
