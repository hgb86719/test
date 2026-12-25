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
