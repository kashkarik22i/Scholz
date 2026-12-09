# Scholz

Scripts for estimating parameters for the Black-Scholes/Scholz model and
generating Meta stock price samples.

## Current status

- Daily log returns are prepared from Meta (`META`) daily closing prices.
- Model parameters are calculated from daily log returns for:
  - Meta's full available price history.
  - Meta's five-year training window starting on 2021-11-01.
- 10,000 weekday prediction paths are generated for November and December 2026
  from each training window.
- Prediction summaries are generated for the 10%, 20%, 30%, 40%, 50%, 60%,
  70%, 80%, and 90% percentiles, plus the theoretical expected value path.

## Setup

Create a virtual environment and install the project dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate the environment with:

```powershell
.\.venv\Scripts\Activate.ps1
```

## Scripts

### Download Meta daily closing prices

With the virtual environment activated, run:

```bash
python scripts/download_meta_prices.py
```

This downloads the complete available daily history for Meta Platforms (`META`)
from Yahoo Finance and writes the date and unadjusted close price to
`output/meta_daily_close.csv`. The output directory is created automatically,
and generated CSV files are ignored by Git.

Options:

```bash
python scripts/download_meta_prices.py --help
python scripts/download_meta_prices.py --period 1y
python scripts/download_meta_prices.py --ticker AAPL --period 5y --output output/apple_daily_close.csv
```

The Yahoo Finance request requires an internet connection.

To refresh the source data before preparing new training files:

```bash
python scripts/download_meta_prices.py --period max
```

### Prepare training data

Prepare daily log returns for an inclusive date range. For example, create the
full-history and five-year training files:

```bash
python scripts/prepare_training_data.py \
  --start 2012-05-21 \
  --end 2026-10-31 \
  --output output/meta_training_data_all.csv
python scripts/prepare_training_data.py \
  --start 2021-11-01 \
  --end 2026-10-31 \
  --output output/meta_training_data_5y.csv
```

The script reads `output/meta_daily_close.csv`. Each output row contains the
trading date, the closing price, and the log return:

```text
log_return = ln(current_close / previous_close)
```

The previous available trading day is used for the first row in the requested
range, so the October 1 return uses the last available close before October
1 when necessary. Use `--input` and `--output` to select different CSV paths.
The current generated files are:

- `output/meta_training_data_all.csv`: all available downloaded history through October 2026.
- `output/meta_training_data_5y.csv`: 2021-11-01 through 2026-10-30.

For example:

```bash
python scripts/prepare_training_data.py --help
python scripts/prepare_training_data.py \
  --start 2026-10-01 --end 2026-10-31 \
  --input output/meta_daily_close.csv \
  --output output/meta_training_data_october.csv
```

### Calculate prediction statistics

Calculate the daily sample mean and variance, skewness, kurtosis, daily GBM
parameters, and annualized reference values:

```bash
python scripts/calculate_stats.py \
  output/meta_training_data_all.csv \
  --output output/meta_training_data_all_stats.json
python scripts/calculate_stats.py \
  output/meta_training_data_5y.csv \
  --output output/meta_training_data_5y_stats.json
```

Since the training values are log returns, their daily mean is the GBM
log-return drift `daily_mu - daily_sigma^2 / 2`. The daily parameters used for
prediction are:

```text
daily_sigma = daily_sample_std
daily_mu = daily_log_return_mean + daily_sigma^2 / 2
```

Annualized reference values are also included using 252 trading days.
The statistics are written as JSON and include `daily_mu` and `daily_sigma`,
which are the parameters used by the prediction script. They also include
unbiased sample skewness (`daily_skewness`) and unbiased Fisher excess
kurtosis (`daily_excess_kurtosis`). A normal distribution has skewness 0 and
excess kurtosis 0.

### Generate prediction samples

Generate 10,000 weekday paths for November and December 2026 using each
statistics file:

```bash
python scripts/generate_predictions.py \
  output/meta_training_data_all_stats.json \
  --output output/meta_predictions_all.csv
python scripts/generate_predictions.py \
  output/meta_training_data_5y_stats.json \
  --output output/meta_predictions_5y.csv
```

Each prediction file contains 10,000 paths across the weekdays in November and
December, along with an integer `path`, `Z`, `W_t`, and the predicted close.
The generator uses `t_days` and the daily parameters from the stats file. The
default random seed is 42; use `--seed` to generate a different reproducible
sample.

To inspect all available options:

```bash
python scripts/generate_predictions.py --help
```

The generated prediction files are:

- `output/meta_predictions_all.csv`: predictions using all available training history.
- `output/meta_predictions_5y.csv`: predictions using the five-year training window.

### Calculate prediction percentiles

Calculate percentiles from each generated path file and compute the expected
value path:

```text
E[S_t] = S_0 * exp(daily_mu * t_days)
```

Run:

```bash
python scripts/calculate_prediction_percentiles.py \
  output/meta_training_data_all_stats.json \
  output/meta_predictions_all.csv \
  --output output/meta_prediction_summary_all.csv
python scripts/calculate_prediction_percentiles.py \
  output/meta_training_data_5y_stats.json \
  output/meta_predictions_5y.csv \
  --output output/meta_prediction_summary_5y.csv
```

Each summary uses the same long format as the generated paths: one row per
date and path. The `path` values are `p10` through `p90` and `expected`, with
the percentile or expected price stored in `predicted_close`.

## Adding scripts

Place standalone scripts in `scripts/`, add any new dependencies to
`requirements.txt`, and document the command and output here.
