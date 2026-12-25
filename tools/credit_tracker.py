"""Track free credits by name and expiry date."""

import argparse
import json
import sys
from contextlib import contextmanager
from datetime import date
from pathlib import Path


def parse_date(value):
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() == value:
            return parsed
    except ValueError:
        pass
    raise argparse.ArgumentTypeError(f"invalid date {value!r}, expected YYYY-MM-DD")


def parse_args():
    # Suppress defaults so options after a command don't reset earlier ones.
    common = argparse.ArgumentParser(add_help=False, argument_default=argparse.SUPPRESS)
    common.add_argument("--file", type=Path, metavar="PATH", help="default: credits.json")
    common.add_argument("--today", type=parse_date, metavar="YYYY-MM-DD")
    parser = argparse.ArgumentParser(description=__doc__, parents=[common])
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", parents=[common], help="add or update a credit")
    add.add_argument("name")
    add.add_argument("--amount", required=True)
    add.add_argument("--expires", type=parse_date, required=True, metavar="YYYY-MM-DD")
    add.add_argument("--note", default="")

    listing = commands.add_parser("list", parents=[common], help="list by expiry date")
    listing.add_argument("--within", type=int, metavar="DAYS")

    remove = commands.add_parser("remove", parents=[common], help="remove a credit")
    remove.add_argument("name")

    check = commands.add_parser("check", parents=[common], help="warn about due credits")
    check.add_argument("--days", type=int, default=7, help="warning window (default: 7)")
    defaults = argparse.Namespace(file=Path("credits.json"), today=date.today())
    return parser.parse_args(namespace=defaults)


def load_credits(path):
    try:
        content = path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return {}
    credits = json.loads(content) if content else {}
    if not isinstance(credits, dict):
        raise ValueError("expected a JSON object keyed by credit name")
    for name, entry in credits.items():
        if not isinstance(entry, dict) or not all(
            isinstance(entry.get(key), str) for key in ("amount", "expires")
        ):
            raise ValueError(f"invalid credit entry for {name!r}")
        parse_date(entry["expires"])
    return credits


@contextmanager
def edit_credits(path):
    # Reserve the staging directory before reading so writers can't lose edits.
    directory = path.with_name(f".{path.name}.lock")
    try:
        directory.mkdir(mode=0o700)
    except FileExistsError:
        raise ValueError(f"credit file busy, check {directory} and retry") from None

    temporary = directory / "pending.json"
    try:
        credits = load_credits(path)
        yield credits
        content = json.dumps(credits, indent=2, ensure_ascii=False)
        temporary.touch(mode=0o600)
        temporary.write_text(content + "\n", encoding="utf-8")
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()
        directory.rmdir()


def report(credits, today, limit, checking):
    warned = False
    if not checking:
        print("Name\tAmount\tExpiry\tDays left")
    for name in sorted(credits, key=lambda key: credits[key]["expires"]):
        entry = credits[name]
        expiry = entry["expires"]
        remaining = (date.fromisoformat(expiry) - today).days
        if limit is not None and remaining > limit:
            continue
        if checking:
            print(f"WARNING: {name} expires {expiry} ({remaining} days left)")
            warned = True
        else:
            print(name, entry["amount"], expiry, remaining, sep="\t")
    if checking and not warned:
        print("OK")
    return int(warned)


def main():
    args = parse_args()
    try:
        if args.command == "list":
            return report(load_credits(args.file), args.today, args.within, checking=False)
        if args.command == "check":
            return report(load_credits(args.file), args.today, args.days, checking=True)
        # Keep the original path for filesystem validation unless following a link.
        path = args.file.resolve() if args.file.is_symlink() else args.file
        with edit_credits(path) as credits:
            if args.command == "add":
                credits[args.name] = {
                    "amount": args.amount,
                    "expires": args.expires.isoformat(),
                    "note": args.note,
                }
            elif args.name in credits:
                del credits[args.name]
            else:
                raise ValueError(f"unknown credit {args.name!r}")
    except (OSError, RuntimeError, ValueError, argparse.ArgumentTypeError) as error:
        print(f"{args.file}: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
