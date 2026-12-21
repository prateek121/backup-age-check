# Backup Age Check

Check a backup inventory for overdue systems. Status 1 indicates a stale backup or a missing expected system.

## Use in CI or automation

From the repository root, run the bundled example:

```sh
python3 tool.py examples/backups.csv --max-days 2 --as-of 2025-02-04
```

Expected result:

```text
{"stale": [{"system": "accounts", "age_days": 3}]}
```

## Usage details

Review the age of the latest successful backup for each system in an exported inventory. The tool runs offline using Python 3.8+ and its standard library.

## Try it

```sh
python3 tool.py examples/backups.csv --max-days 2 --as-of 2025-02-04
```

The JSON report lists `accounts` with an age of 3 days. Ages equal to the threshold pass. Exit codes are 0 when every row passes, 1 for stale backups or missing expected systems, and 2 for invalid input or file errors.

## Input and scope

Supply UTF-8 CSV with unique headings including `system` and `last_success`. Use one row per system with a date in YYYY-MM-DD format. Duplicate systems, empty inventories, invalid dates and future dates are errors. Additional columns are ignored. The reference date defaults to today's UTC date. Age is measured in calendar days.

## Check for missing systems

A backup export can omit a system entirely. To catch omissions, supply a separate CSV from your asset inventory with a unique `system` column.

```sh
python3 tool.py examples/backups.csv --max-days 3 --as-of 2025-02-04 --expected examples/expected.csv
```

Both exported backups meet the age limit. The command still exits 1 and reports `{"stale": [], "missing": ["payroll"]}` because the export has no payroll row. Check the export scope and backup history before concluding that no backup exists.

Matching trims surrounding whitespace and preserves case. Empty lists and duplicate identifiers are errors. Extra systems in the export still receive age checks. Without `--expected`, the report contains only `stale`. Restore tests are still needed to verify recoverability.

## Renamed or replaced systems

Use a shared identifier when names can change or be reused. In this example, a replacement payroll VM inherited its predecessor’s name and the orders VM was renamed.

```sh
python3 tool.py examples/history.csv --expected examples/assets.csv --max-days 1 --as-of 2025-02-04 --id-column asset_id
```

Matching by name flags `orders` and overlooks the replacement. Matching by asset ID reports only `vm-201` as missing. The backup for `vm-302` still matches after the rename.

The selected column replaces `system` in both input files. Its values appear in `missing` and in the existing `system` field of stale records. Choose IDs that are unique across the inventory, persist through renames and change on replacement. Check ID mappings after migrations.

Run the regression suite with `python3 -m unittest -v`.
