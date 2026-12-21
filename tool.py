"""Report systems whose last successful backup exceeds a calendar-day threshold."""

import argparse
import json
import sys
import csv
import re
from datetime import date, datetime, timezone


def rows(path, required):
    with open(path, encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        header = reader.fieldnames or []
        if len(set(header)) != len(header) or not required.issubset(header):
            raise ValueError(f"{path}: expected unique columns including {sorted(required)}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path}:{reader.line_num}: inconsistent column count")
            if any(not row[key].strip() for key in required):
                raise ValueError(f"{path}:{reader.line_num}: empty required field")
            yield {key: row[key].strip() for key in required}


def parse_date(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(f"expected YYYY-MM-DD, got {value!r}")
    return date.fromisoformat(value)


def run(args):
    today = parse_date(args.as_of) if args.as_of is not None else datetime.now(timezone.utc).date()
    if args.max_days < 0:
        raise ValueError("--max-days must be nonnegative")
    key = args.id_column
    if not key.strip() or key == "last_success":
        raise ValueError("choose a nonempty identifier column other than last_success")
    stale = []
    seen = set()
    for row in rows(args.input, {key, "last_success"}):
        system = row[key]
        if system in seen:
            raise ValueError(f"duplicate system: {system}")
        seen.add(system)
        age = (today - parse_date(row["last_success"])).days
        if age < 0:
            raise ValueError(f"{system}: last success is in the future")
        if age > args.max_days:
            stale.append({"system": system, "age_days": age})
    if not seen:
        raise ValueError("backup inventory is empty")
    report = {"stale": sorted(stale, key=lambda item: item["system"])}
    if args.expected is not None:
        expected = set()
        for row in rows(args.expected, {key}):
            system = row[key]
            if system in expected:
                raise ValueError(f"duplicate expected system: {system}")
            expected.add(system)
        if not expected:
            raise ValueError("expected inventory is empty")
        report["missing"] = sorted(expected - seen)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("--max-days", type=int, required=True)
    parser.add_argument("--as-of", metavar="YYYY-MM-DD")
    parser.add_argument("--expected", metavar="CSV",
                        help="also report systems absent from the backup export")
    parser.add_argument("--id-column", default="system", metavar="NAME",
                        help="identifier column in both inventories (default: system)")
    args = parser.parse_args()
    try:
        result = run(args)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"error: {error}\n")
    print(json.dumps(result, indent=2))
    return int(any(result.values()))


if __name__ == "__main__":
    sys.exit(main())
