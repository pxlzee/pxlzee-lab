#!/usr/bin/env python3
"""Summarize a CSV file using only the Python standard library.

For each column it reports how many values are present, how many are
missing (empty), and — when every present value parses as a number —
the min, max, and mean. Mixed columns are reported as text so a stray
label never silently disappears from the stats.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path


def summarize(rows: list[dict[str, str]], fieldnames: list[str]) -> dict:
    """Return a per-column summary for already-parsed CSV rows."""
    columns = {}
    for name in fieldnames:
        values = [(row.get(name) or "").strip() for row in rows]
        present = [v for v in values if v != ""]
        numbers: list[float] = []
        for value in present:
            try:
                numbers.append(float(value))
            except ValueError:
                numbers = []
                break
        entry = {
            "present": len(present),
            "missing": len(values) - len(present),
            "type": "numeric" if present and len(numbers) == len(present) else "text",
        }
        if entry["type"] == "numeric":
            entry["min"] = min(numbers)
            entry["max"] = max(numbers)
            entry["mean"] = sum(numbers) / len(numbers)
        columns[name] = entry
    return {"rows": len(rows), "columns": columns}


def load(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"{path} has no header row")
        return list(reader), list(reader.fieldnames)


def format_summary(summary: dict) -> str:
    lines = [f"Rows: {summary['rows']}"]
    for name, col in summary["columns"].items():
        line = (
            f"- {name}: {col['type']}, present={col['present']}, "
            f"missing={col['missing']}"
        )
        if col["type"] == "numeric":
            line += (
                f", min={col['min']:g}, max={col['max']:g}, "
                f"mean={col['mean']:.2f}"
            )
        lines.append(line)
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python3 csv_summary.py <file.csv>", file=sys.stderr)
        return 2
    try:
        rows, fieldnames = load(Path(argv[1]))
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(format_summary(summarize(rows, fieldnames)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
