"""Print distinct HTTP and HTTPS links in first-seen order."""

import argparse
import re
import sys
from urllib.parse import unquote_plus, urlsplit, urlunsplit


URL_START = re.compile(r"\bhttps?://", re.IGNORECASE)
TRAILING = re.compile(r"""[.,;:!?'*”’)}\]]*(?:[\s<>"`]|$)""")
CLOSERS = {")": "(", "]": "[", "}": "{"}


def extract_urls(line):
    position = 0
    while True:
        match = URL_START.search(line, position)
        if not match:
            break
        position = match.end()
        prefix = line[max(0, match.start() - 2):match.start()]
        angle_link = prefix.endswith("<")
        markdown_link = prefix == "]("
        bracketed = prefix.endswith("[")
        in_query = False
        stack = []
        while position < len(line):
            char = line[position]
            if char.isspace() or char in '<>"`':
                break
            if char in "?#":
                in_query = True
            if char in ",;" and not (angle_link or markdown_link or in_query):
                if URL_START.match(line, position + 1):
                    break
            if char in CLOSERS:
                if stack and stack[-1] == CLOSERS[char]:
                    stack.pop()
                elif (markdown_link and char == ")") or (bracketed and char == "]"):
                    break
                elif not angle_link and line.startswith(("](", "]["), position):
                    break
                elif not angle_link and TRAILING.match(line, position + 1):
                    break
            elif char in "([{":
                stack.append(char)
            position += 1
        yield line[match.start():position]


def normalize_url(raw):
    try:
        parts = urlsplit(raw.rstrip(".,;:!?'*”’"))
    except ValueError:
        return None
    if not parts.hostname:
        return None

    userinfo, separator, host_port = parts.netloc.rpartition("@")
    if host_port.startswith("["):
        # IPv6 zone identifiers can name case-sensitive network interfaces.
        address, percent, zone = host_port.partition("%")
        host_port = address.lower() + percent + zone
    else:
        host_port = host_port.lower()
    netloc = userinfo + separator + host_port
    # Decode only keys so retained parameters keep their original encoding.
    query = "&".join(
        field for field in parts.query.split("&")
        if not unquote_plus(field.partition("=")[0]).lower().startswith("utm_")
    )
    return urlunsplit((parts.scheme.lower(), netloc, parts.path, query, ""))


def input_lines(paths):
    if not paths:
        yield from sys.stdin
    for path in paths:
        with open(path, encoding="utf-8") as source:
            yield from source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", help="UTF-8 input files (default: stdin)")
    parser.add_argument("--count", action="store_true", help="print totals to stderr")
    args = parser.parse_args()

    seen = set()
    total = 0
    try:
        for line in input_lines(args.files):
            for raw in extract_urls(line):
                url = normalize_url(raw)
                if not url:
                    continue
                total += 1
                if url not in seen:
                    seen.add(url)
                    print(url)
    except (OSError, UnicodeError) as error:
        parser.error(str(error))

    if args.count:
        unique = len(seen)
        print(f"total found: {total}, unique kept: {unique}, "
              f"duplicates removed: {total - unique}", file=sys.stderr)


if __name__ == "__main__":
    main()
