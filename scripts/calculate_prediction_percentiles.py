#!/usr/bin/env python3
"""Summarize generated price paths with percentiles and expected values."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path


DEFAULT_OUTPUT = Path("output/meta_prediction_summary.csv")
PERCENTILES = (10, 20, 30, 40, 50, 60, 70, 80, 90)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Calculate prediction percentiles and expected price paths."
    )
    parser.add_argument("stats", type=Path, help="Statistics JSON")
    parser.add_argument("generations", type=Path, help="Generated predictions CSV")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Summary CSV (default: {DEFAULT_OUTPUT})",
    )
    return parser.parse_args()


def load_stats(stats_path: Path) -> tuple[float, float]:
    with stats_path.open() as stats_file:
        stats = json.load(stats_file)
    try:
        s0 = float(stats["last_close"])
        daily_mu = float(stats["daily_mu"])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(
            "Statistics JSON must contain numeric last_close and daily_mu."
        ) from error
    if s0 <= 0 or not math.isfinite(s0) or not math.isfinite(daily_mu):
        raise ValueError("Statistics must contain a positive finite close and finite mu.")
    return s0, daily_mu


def percentile(values: list[float], percentile_value: int) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile_value / 100
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] + fraction * (ordered[upper] - ordered[lower])


def read_generations(generations_path: Path) -> dict[str, tuple[int, list[float]]]:
    grouped: dict[str, tuple[int, list[float]]] = {}
    with generations_path.open(newline="") as generations_file:
        reader = csv.DictReader(generations_file)
        required = {"path", "date", "t_days", "predicted_close"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError(
                "Generation CSV must contain path, date, t_days, and "
                "predicted_close columns."
            )
        for row in reader:
            try:
                date = row["date"]
                t_days = int(float(row["t_days"]))
                predicted_close = float(row["predicted_close"])
            except ValueError as error:
                raise ValueError(f"Invalid generation row for {row.get('date')}.") from error
            if t_days < 1 or not math.isfinite(predicted_close) or predicted_close <= 0:
                raise ValueError(f"Invalid prediction for {date}.")
            existing = grouped.get(date)
            if existing is None:
                grouped[date] = (t_days, [predicted_close])
            else:
                existing_t_days, values = existing
                if existing_t_days != t_days:
                    raise ValueError(f"Inconsistent t_days values for {date}.")
                values.append(predicted_close)
    if not grouped:
        raise ValueError("Generation CSV contains no predictions.")
    return grouped


def calculate_summary(
    stats_path: Path, generations_path: Path, output_path: Path
) -> int:
    s0, daily_mu = load_stats(stats_path)
    grouped = read_generations(generations_path)
    rows: list[dict[str, str | int | float]] = []
    for path in [f"p{percentile}" for percentile in PERCENTILES] + ["expected"]:
        for date, (t_days, values) in sorted(grouped.items()):
            if path == "expected":
                predicted_close = s0 * math.exp(daily_mu * t_days)
            else:
                predicted_close = percentile(
                    values, int(path.removeprefix("p"))
                )
            rows.append(
                {
                    "path": path,
                    "date": date,
                    "t_days": t_days,
                    "z": "",
                    "w_t": "",
                    "predicted_close": predicted_close,
                }
            )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["path", "date", "t_days", "z", "w_t", "predicted_close"]
    with output_path.open("w", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main() -> None:
    args = parse_args()
    try:
        row_count = calculate_summary(args.stats, args.generations, args.output)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(f"Could not calculate prediction summary: {error}") from error
    print(f"Saved {row_count} prediction summaries to {args.output}")


if __name__ == "__main__":
    main()
