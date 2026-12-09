#!/usr/bin/env python3
"""Calculate return statistics and annualized parameters for GBM predictions."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path


DEFAULT_OUTPUT = Path("output/meta_training_data_all_stats.json")
TRADING_DAYS_PER_YEAR = 252


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Calculate daily and annualized log-return statistics."
    )
    parser.add_argument("input", type=Path, help="Training-data CSV")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Statistics JSON (default: {DEFAULT_OUTPUT})",
    )
    return parser.parse_args()


def read_training_data(input_path: Path) -> tuple[list[float], str, float]:
    with input_path.open(newline="") as input_file:
        reader = csv.DictReader(input_file)
        if reader.fieldnames is None or "date" not in reader.fieldnames:
            raise ValueError("Input CSV must contain a 'date' column.")
        if "Close" not in reader.fieldnames or "log_return" not in reader.fieldnames:
            raise ValueError("Input CSV must contain 'Close' and 'log_return' columns.")

        returns: list[float] = []
        last_date = ""
        last_close = 0.0
        for row in reader:
            try:
                close = float(row["Close"])
                log_return = float(row["log_return"])
            except ValueError as error:
                raise ValueError(f"Invalid numeric value on {row['date']}.") from error
            if not math.isfinite(close) or close <= 0:
                raise ValueError(f"Close price must be positive on {row['date']}.")
            if not math.isfinite(log_return):
                raise ValueError(f"Log return must be finite on {row['date']}.")
            returns.append(log_return)
            last_date = row["date"]
            last_close = close

    if len(returns) < 4:
        raise ValueError("At least four log returns are required.")
    return returns, last_date, last_close


def calculate_stats(input_path: Path) -> dict[str, float | int | str]:
    returns, last_date, last_close = read_training_data(input_path)
    count = len(returns)
    daily_mean = math.fsum(returns) / count
    daily_variance = math.fsum(
        (log_return - daily_mean) ** 2 for log_return in returns
    ) / (count - 1)
    daily_std = math.sqrt(daily_variance)
    central_second = math.fsum(
        (log_return - daily_mean) ** 2 for log_return in returns
    ) / count
    central_third = math.fsum(
        (log_return - daily_mean) ** 3 for log_return in returns
    ) / count
    central_fourth = math.fsum(
        (log_return - daily_mean) ** 4 for log_return in returns
    ) / count
    daily_skewness = (
        math.sqrt(count * (count - 1))
        / (count - 2)
        * central_third
        / central_second ** 1.5
    )
    daily_excess_kurtosis = (
        (count - 1)
        / ((count - 2) * (count - 3))
        * ((count + 1) * (central_fourth / central_second**2 - 3) + 6)
    )
    daily_mu = daily_mean + (daily_std**2 / 2)
    yearly_log_return_mean = TRADING_DAYS_PER_YEAR * daily_mean
    yearly_std = math.sqrt(TRADING_DAYS_PER_YEAR) * daily_std
    yearly_mu = TRADING_DAYS_PER_YEAR * daily_mu

    return {
        "input": str(input_path),
        "observations": count,
        "last_date": last_date,
        "last_close": last_close,
        "daily_mean": daily_mean,
        "daily_log_return_mean": daily_mean,
        "daily_sample_variance": daily_variance,
        "daily_sample_std": daily_std,
        "daily_skewness": daily_skewness,
        "daily_excess_kurtosis": daily_excess_kurtosis,
        "daily_mu": daily_mu,
        "daily_sigma": daily_std,
        "yearly_log_return_mean": yearly_log_return_mean,
        "yearly_std": yearly_std,
        "yearly_mu": yearly_mu,
        "yearly_sigma": yearly_std,
        "trading_days_per_year": TRADING_DAYS_PER_YEAR,
    }


def main() -> None:
    args = parse_args()
    try:
        stats = calculate_stats(args.input)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w") as output_file:
            json.dump(stats, output_file, indent=2)
            output_file.write("\n")
    except (OSError, ValueError) as error:
        raise SystemExit(f"Could not calculate statistics: {error}") from error
    print(f"Saved statistics to {args.output}")


if __name__ == "__main__":
    main()
