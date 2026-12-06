# Backup Age Check

Check a backup inventory for overdue systems. Status 1 means at least one system exceeds the age limit.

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

The JSON report lists `accounts` with an age of 3 days. Ages equal to the threshold pass. Exit codes are 0 when every row passes, 1 when any backup is stale, and 2 for invalid input or file errors.

## Input and scope

Supply UTF-8 CSV with unique headings including `system` and `last_success`. Use one row per system with a date in YYYY-MM-DD format. Duplicate systems, empty inventories, invalid dates and future dates are errors. Additional columns are ignored. The reference date defaults to today's UTC date. Age is measured in calendar days.

Only systems in the export can be evaluated. Track completeness of the expected system list separately and perform restore tests to verify recoverability.

Run the regression suite with `python3 -m unittest -v`.
