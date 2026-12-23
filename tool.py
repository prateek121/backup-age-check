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


def drill_findings(path, today, inventory):
    """Carry forward the drill's policy decisions for the same systems and UTC day."""
    with open(path, encoding="utf-8") as source:
        report = json.load(source)
    if not isinstance(report, dict) or report.get("as_of") != today.isoformat():
        raise ValueError("drill report must use the same UTC reference date")
    systems = report.get("systems")
    if not isinstance(systems, list) or not systems:
        raise ValueError("expected a nonempty drill report systems array")

    by_system = {}
    for item in systems:
        if not isinstance(item, dict):
            raise ValueError("expected a drill report object for each system")
        name = item.get("system")
        if not isinstance(name, str) or name not in inventory or name in by_system:
            raise ValueError("unknown or duplicate system in drill report")
        flags = item.get("flags")
        if not isinstance(flags, list) or any(
            not isinstance(flag, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", flag)
            for flag in flags
        ):
            raise ValueError("expected drill finding codes")
        for kind in ("snapshot", "restore"):
            stamp = item.get(kind + "_at", "")
            age = item.get(kind + "_age_days", -1)
            if "missing_" + kind in flags:
                if stamp is not None or age is not None:
                    raise ValueError("inconsistent missing evidence in drill report")
            else:
                if not isinstance(stamp, str) or type(age) is not int or age < 0:
                    raise ValueError("incomplete evidence in drill report")
                when = datetime.fromisoformat(stamp)
                if when.tzinfo is None or (today - when.astimezone(timezone.utc).date()).days != age:
                    raise ValueError("inconsistent evidence age in drill report")
        by_system[name] = flags
    return [{"system": name, "flags": by_system.get(name, ["missing_drill_record"])}
            for name in sorted(inventory) if name not in by_system or by_system[name]]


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
    expected = set()
    if args.expected is not None:
        for row in rows(args.expected, {key}):
            system = row[key]
            if system in expected:
                raise ValueError(f"duplicate expected system: {system}")
            expected.add(system)
        if not expected:
            raise ValueError("expected inventory is empty")
        report["missing"] = sorted(expected - seen)
    if args.drill_report is not None:
        report["drill_findings"] = drill_findings(args.drill_report, today, seen | expected)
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
    parser.add_argument("--drill-report", metavar="JSON",
                        help="also review restore-drill-report --format json for the same day")
    args = parser.parse_args()
    try:
        result = run(args)
    except (OSError, ValueError, OverflowError, csv.Error) as error:
        parser.exit(2, f"error: {error}\n")
    print(json.dumps(result, indent=2))
    return int(any(result.values()))


if __name__ == "__main__":
    sys.exit(main())
