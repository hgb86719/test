## Deduplicate links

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
