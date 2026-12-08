#!/usr/bin/env python3
"""Download daily closing prices for a stock symbol from Yahoo Finance."""

from __future__ import annotations

import argparse
from pathlib import Path

import yfinance as yf


DEFAULT_TICKER = "META"
DEFAULT_OUTPUT = Path("output/meta_daily_close.csv")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download daily closing prices from Yahoo Finance."
    )
    parser.add_argument(
        "--ticker",
        default=DEFAULT_TICKER,
        help=f"Yahoo Finance ticker symbol (default: {DEFAULT_TICKER})",
    )
    parser.add_argument(
        "--period",
        default="max",
        help="Yahoo Finance history period, for example 1y or max (default: max)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"CSV output path (default: {DEFAULT_OUTPUT})",
    )
    return parser.parse_args()


def download_daily_close(ticker: str, period: str):
    history = yf.Ticker(ticker).history(
        period=period,
        interval="1d",
        auto_adjust=False,
    )
    if history.empty:
        raise RuntimeError(f"No price data was returned for ticker {ticker!r}.")
    if "Close" not in history:
        raise RuntimeError(f"Yahoo Finance returned no Close column for {ticker!r}.")

    return history[["Close"]].rename_axis("date").reset_index()


def main() -> None:
    args = parse_args()
    ticker = args.ticker.strip().upper()
    if not ticker:
        raise SystemExit("Ticker must not be empty.")

    prices = download_daily_close(ticker, args.period)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    prices.to_csv(args.output, index=False, date_format="%Y-%m-%d")
    print(f"Saved {len(prices)} daily prices for {ticker} to {args.output}")


if __name__ == "__main__":
    main()
