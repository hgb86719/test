"""Print distinct HTTP and HTTPS links in first-seen order."""

import argparse
import re
import sys
from urllib.parse import unquote_plus, urlsplit, urlunsplit


URL = re.compile(r"""\bhttps?://[^\s<>"`]+""", re.IGNORECASE)
CLOSERS = {")": "(", "]": "[", "}": "{"}


def strip_punctuation(url):
    # Keep balanced delimiters in paths and IPv6 hosts.
    excess = {end: url.count(end) - url.count(start) for end, start in CLOSERS.items()}
    length = len(url)
    while length:
        char = url[length - 1]
        if excess.get(char, 0) > 0:
            excess[char] -= 1
        elif char not in ".,;:!?'*”’":
            break
        length -= 1
    return url[:length]


def normalize_url(raw):
    try:
        parts = urlsplit(strip_punctuation(raw))
    except ValueError:
        return None
    if not parts.hostname:
        return None

    userinfo, separator, host_port = parts.netloc.rpartition("@")
    netloc = userinfo + separator + host_port.lower()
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
            for match in URL.finditer(line):
                url = normalize_url(match.group())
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
