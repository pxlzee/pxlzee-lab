# CSV Summary (weekend mini-project)

Date: 2026-12-12

## Goal

Build a small, finished tool that gives a first look at any CSV file —
row count, missing values per column, and basic numeric stats — using
only the Python standard library, no pandas needed.

## What I did

- `csv_summary.py` reads a CSV with `csv.DictReader` (UTF-8, BOM-safe)
  and classifies each column as numeric or text.
- A column only counts as numeric when *every* present value parses as
  a number, so one stray label like `absent` turns the column into
  text instead of being silently dropped from the average.
- Missing (empty or whitespace-only) values are counted separately and
  never averaged in as zero.
- `test_csv_summary.py` covers numeric stats, missing values, mixed
  columns, fully empty columns, and the output format.

## How to run

```bash
python3 csv_summary.py sample.csv
python3 -m unittest -v
```

## Result

All 5 unit tests pass. On the included `sample.csv`:

```text
Rows: 4
- name: text, present=4, missing=0
- study_minutes: numeric, present=3, missing=1, min=30, max=60, mean=45.00
- score: numeric, present=4, missing=0, min=74, max=91, mean=83.75
```

## What I learned

The tricky part of "simple" data summaries is deciding what *not* to
compute. Treating missing values as zero or ignoring non-numeric labels
would produce confident-looking but wrong means, so the tool reports
the column type and missing count alongside every statistic.

## Next step

Add median and a `--json` output flag so other scripts can consume the
summary directly.
