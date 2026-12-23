# Backup Age Check

Check a backup inventory for overdue systems. Optionally check expected systems and restore evidence. Exit 1 signals findings that need review.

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

The JSON report lists `accounts` with an age of 3 days. Ages equal to the threshold pass. Exit codes are 0 when every check passes, 1 for stale backups, missing systems or drill findings, and 2 for invalid input or file errors.

## Input and scope

Supply UTF-8 CSV with unique headings including `system` and `last_success`. Use one row per system with a date in YYYY-MM-DD format. Duplicate systems, empty inventories, invalid dates and future dates are errors. Additional columns are ignored. The reference date defaults to today's UTC date. Age is measured in calendar days.

## Check for missing systems

A backup export can omit a system entirely. To catch omissions, supply a separate CSV from your asset inventory with a unique `system` column.

```sh
python3 tool.py examples/backups.csv --max-days 3 --as-of 2025-02-04 --expected examples/expected.csv
```

Both exported backups meet the age limit. The command still exits 1 and reports `{"stale": [], "missing": ["payroll"]}` because the export has no payroll row. Check the export scope and backup history before concluding that no backup exists.

Matching trims surrounding whitespace and preserves case. Empty lists and duplicate identifiers are errors. Extra systems in the export still receive age checks. Only `--expected` adds the `missing` field. Restore tests are still needed to verify recoverability.

## Which fresh backups still need a restore drill?

Both synthetic systems had a successful backup yesterday. Only `billing` has a recorded restore check. Run the age check alone, then add the saved [Restore Manifest Check](https://github.com/prateek121/restore-manifest-check) report. Both commands work offline with the files in this checkout.

```sh
python3 tool.py examples/drill/backups.csv --expected examples/drill/expected.csv --max-days 2 --as-of 2026-04-10
python3 tool.py examples/drill/backups.csv --expected examples/drill/expected.csv --max-days 2 --as-of 2026-04-10 --drill-report examples/drill/report.json
```

The first check exits 0. The second exits 1 and names the system to investigate.

```json
{"stale": [], "missing": [], "drill_findings": [{"system": "docs", "flags": ["missing_restore"]}]}
```

Use `stale` and `missing` to investigate backup jobs. Use `drill_findings` to review the snapshot and restore flags from the supplied report. An expected or backed-up system absent from that report gets `missing_drill_record`. A missing record means the evidence is incomplete. It cannot tell you whether the restore would succeed.

### Reproduce the drill report

With `restore-manifest-check` installed in a Python 3.9+ virtual environment, regenerate the example with the following command. Exit 1 is expected for the missing check. Exit 2 means the input failed and the output should be discarded.

```sh
restore-drill-report examples/drill/systems.json examples/drill/snapshots.json examples/drill/billing-check.json --as-of 2026-04-10 --format json
```

With the repositories checked out side by side, substitute `python3 ../restore-manifest-check/drill_report.py` for `restore-drill-report`. For a real review, use a trusted report from the same UTC reference date. Use the same identifiers in its `system` field and the selected CSV column. Duplicate or out-of-scope drill identifiers and inconsistent evidence ages cause exit 2. The age check carries through the drill tool's policy decisions. It cannot authenticate the report or tie a past check to a particular backup. Keep inventories and results private.

## Renamed or replaced systems

Use a shared identifier when names can change or be reused. In this example, a replacement payroll VM inherited its predecessor’s name and the orders VM was renamed.

```sh
python3 tool.py examples/history.csv --expected examples/assets.csv --max-days 1 --as-of 2025-02-04 --id-column asset_id
```

Matching by name flags `orders` and overlooks the replacement. Matching by asset ID reports only `vm-201` as missing. The backup for `vm-302` still matches after the rename.

The selected column replaces `system` in both input files. Its values appear in `missing` and in the existing `system` field of stale records. Choose IDs that are unique across the inventory, persist through renames and change on replacement. Check ID mappings after migrations.

Run the regression suite with `python3 -m unittest -v`.
