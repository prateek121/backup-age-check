# Contributor guide

Check a backup inventory for overdue systems. Status 1 means at least one system exceeds the age limit.

Run `python3 -m unittest discover -v` from the repository root. The README’s first command exercises the public CLI with synthetic data and exits 1. Preserve the documented exit codes and output formats when changing the CLI. Use synthetic fixtures in tests.
