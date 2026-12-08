#!/usr/bin/env python3
"""Generate GBM prediction samples from calculated training statistics."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from datetime import date, timedelta
from pathlib import Path


DEFAULT_OUTPUT = Path("output/meta_predictions.csv")
DEFAULT_PATHS = 10_000
DEFAULT_SEED = 42


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate two months of GBM price prediction samples."
    )
    parser.add_argument("stats", type=Path, help="Statistics JSON")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Predictions CSV (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--paths",
        type=int,
        default=DEFAULT_PATHS,
        help=f"Number of prediction paths (default: {DEFAULT_PATHS})",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"Random seed (default: {DEFAULT_SEED})",
    )
    return parser.parse_args()


def prediction_dates() -> list[date]:
    current = date(2026, 11, 1)
    end = date(2026, 12, 31)
    dates: list[date] = []
    while current <= end:
        if current.weekday() < 5:
            dates.append(current)
        current += timedelta(days=1)
    return dates


def load_stats(stats_path: Path) -> tuple[float, float, float]:
    with stats_path.open() as stats_file:
        stats = json.load(stats_file)
    try:
        last_close = float(stats["last_close"])
        daily_mu = float(stats["daily_mu"])
        daily_sigma = float(stats["daily_sigma"])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(
            "Statistics JSON must contain numeric last_close, daily_mu, and daily_sigma."
        ) from error
    if last_close <= 0 or daily_sigma < 0:
        raise ValueError(
            "Statistics must contain a positive close and non-negative daily_sigma."
        )
    return last_close, daily_mu, daily_sigma


def generate_predictions(
    stats_path: Path, output_path: Path, path_count: int, seed: int
) -> int:
    if path_count < 1:
        raise ValueError("Path count must be at least one.")
    last_close, daily_mu, daily_sigma = load_stats(stats_path)
    dates = prediction_dates()
    rng = random.Random(seed)
    rows: list[dict[str, str | int | float]] = []

    for path in range(1, path_count + 1):
        for day_number, prediction_date in enumerate(dates, start=1):
            t_days = day_number
            z = rng.gauss(0.0, 1.0)
            w_t = math.sqrt(t_days) * z
            price = last_close * math.exp(
                (daily_mu - (daily_sigma**2 / 2)) * t_days
                + daily_sigma * w_t
            )
            rows.append(
                {
                    "path": path,
                    "date": prediction_date.isoformat(),
                    "t_days": t_days,
                    "z": z,
                    "w_t": w_t,
                    "predicted_close": price,
                }
            )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="") as output_file:
        writer = csv.DictWriter(
            output_file,
            fieldnames=[
                "path",
                "date",
                "t_days",
                "z",
                "w_t",
                "predicted_close",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main() -> None:
    args = parse_args()
    try:
        row_count = generate_predictions(
            args.stats, args.output, args.paths, args.seed
        )
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(f"Could not generate predictions: {error}") from error
    print(f"Saved {row_count} predictions to {args.output}")


if __name__ == "__main__":
    main()
