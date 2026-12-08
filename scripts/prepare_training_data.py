#!/usr/bin/env python3
"""Prepare date-ranged log returns from a daily closing-price CSV."""

from __future__ import annotations

import argparse
import csv
import math
from datetime import date
from pathlib import Path


DEFAULT_INPUT = Path("output/meta_daily_close.csv")
DEFAULT_OUTPUT = Path("output/meta_training_data.csv")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Calculate daily log returns for an inclusive date range."
    )
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help=f"Input close-price CSV (default: {DEFAULT_INPUT})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Training-data CSV (default: {DEFAULT_OUTPUT})",
    )
    return parser.parse_args()


def prepare_training_data(
    input_path: Path, output_path: Path, start: date, end: date
) -> int:
    if start > end:
        raise ValueError("Start date must not be after end date.")

    with input_path.open(newline="") as input_file:
        reader = csv.DictReader(input_file)
        if reader.fieldnames is None or "date" not in reader.fieldnames:
            raise ValueError("Input CSV must contain a 'date' column.")
        if "Close" not in reader.fieldnames:
            raise ValueError("Input CSV must contain a 'Close' column.")

        rows: list[tuple[date, float]] = []
        for row in reader:
            trading_date = date.fromisoformat(row["date"][:10])
            close = float(row["Close"])
            if not math.isfinite(close) or close <= 0:
                raise ValueError(f"Close price must be positive on {trading_date}.")
            rows.append((trading_date, close))

    rows.sort()
    if len({trading_date for trading_date, _ in rows}) != len(rows):
        raise ValueError("Input CSV contains duplicate dates.")

    prepared_rows: list[dict[str, str]] = []
    for (previous_date, previous_close), (trading_date, close) in zip(
        rows, rows[1:]
    ):
        if trading_date < start or trading_date > end:
            continue
        prepared_rows.append(
            {
                "date": trading_date.isoformat(),
                "Close": f"{close:.12g}",
                "log_return": f"{math.log(close / previous_close):.12g}",
            }
        )

    if not prepared_rows:
        raise ValueError(f"No price data falls within {start} through {end}.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="") as output_file:
        writer = csv.DictWriter(
            output_file, fieldnames=["date", "Close", "log_return"]
        )
        writer.writeheader()
        writer.writerows(prepared_rows)

    return len(prepared_rows)


def main() -> None:
    args = parse_args()
    try:
        row_count = prepare_training_data(
            args.input, args.output, args.start, args.end
        )
    except (OSError, ValueError) as error:
        raise SystemExit(f"Could not prepare training data: {error}") from error
    print(f"Saved {row_count} rows to {args.output}")


if __name__ == "__main__":
    main()
