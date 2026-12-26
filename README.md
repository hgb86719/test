# Patrol digest

## Usage

Run with Python 3.7+ and the standard library.

```sh
python3 tools/patrol_digest.py <folder> [--date YYYY-MM-DD] [--out FILE]
```

For example, to summarize reports dated March 5, 2026, run

```sh
python3 tools/patrol_digest.py reports --date 2026-03-05 --out digest.md
```

The CLI recursively scans UTF-8 `.md` files. The optional date matches
`2026-03-05` or `20260305` anywhere in the path. Omit `--out` to print
the digest to stdout. The totals count reports before and after filtering
and sum each report’s unique links and matching lines.

# Deduplicate links

Run with Python 3.7+ from the repository root. The tool uses only the standard library.

```sh
python3 tools/link_dedup.py notes.md links.txt
printf '%s\n' 'https://EXAMPLE.org?utm_source=mail https://example.org#top' | python3 tools/link_dedup.py --count
```

The tool reads UTF-8 files in argument order or stdin when given no files.
It lowercases HTTP(S) schemes and hosts, strips trailing punctuation, and removes
fragments and `utm_*` parameters. It prints each distinct URL once, one per line
in first-seen order. With `--count`, it reports total matches, unique URLs, and
duplicates removed on stderr.

# Credit tracker

Track free credits with Python 3.7+ and the standard library. Run these examples
from the repository root. Single quotes keep the shell from expanding dollar amounts.

```sh
python3 tools/credit_tracker.py add Devin --amount '$200' --expires 2027-01-24
python3 tools/credit_tracker.py add Hyperset --amount '100 credits' --expires 2027-01-03
python3 tools/credit_tracker.py add Boson --amount '$10' --expires 2027-12-25
python3 tools/credit_tracker.py list
python3 tools/credit_tracker.py --today 2027-01-01 list --within 7
python3 tools/credit_tracker.py check --days 14
python3 tools/credit_tracker.py remove Boson
```

The tracker uses `credits.json` in the current directory. Pass `--file PATH`
to choose another file. Repeat `add` with the same name to replace an entry.
Use `--note TEXT` to store a note.

`list` sorts by expiry and shows negative days for expired credits. Both
`--within` and `check` include expired credits and the last day of the window.
`check` defaults to 7 days, prints one warning per due entry and exits 1,
or prints `OK` and exits 0. Use `--today YYYY-MM-DD` to override the local date.

Errors exit 2. If another edit is in progress, retry after it finishes.
After a crash, verify no writer is running before moving the leftover
lock directory (by default `.credits.json.lock`) aside.

Run the tests with `python3 -m unittest discover -s tests -v`.
