"""
Backtest cohort trade outcome evaluator.

Usage:
    from backtest_cohort import evaluate_cohort

    cohort = [
        {'Ticker': 'AAPL', 'EntryDate': '2024-01-05', 'EntryPrice': 179.15, 'StopLoss': 175.00},
        {'Ticker': 'MSFT', 'EntryDate': '2024-01-10', 'EntryPrice': 374.00, 'StopLoss': 373.50},
    ]
    results = evaluate_cohort(cohort)
    print(results)
"""

import warnings
from typing import Union

import pandas as pd
import yfinance as yf

MAX_HOLDING_DAYS = 60
CALENDAR_DAY_BUFFER = 101  # ~65 trading days; covers 60 + holiday/weekend padding


def _normalize_input(cohort: Union[pd.DataFrame, list[dict]]) -> pd.DataFrame:
    if isinstance(cohort, list):
        cohort = pd.DataFrame(cohort)
    else:
        cohort = cohort.copy()

    required = {"Ticker", "EntryDate", "EntryPrice", "StopLoss"}
    missing = required - set(cohort.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    cohort["EntryDate"] = pd.to_datetime(cohort["EntryDate"], errors="raise")
    cohort["EntryPrice"] = cohort["EntryPrice"].astype("float64")
    cohort["StopLoss"] = cohort["StopLoss"].astype("float64")

    cohort["R"] = cohort["EntryPrice"] - cohort["StopLoss"]
    invalid_r = cohort[cohort["R"] <= 0]["Ticker"].tolist()
    if invalid_r:
        raise ValueError(
            f"R must be > 0 (EntryPrice > StopLoss). Offending tickers: {invalid_r}"
        )

    if "Target" not in cohort.columns:
        cohort["Target"] = cohort["EntryPrice"] + 2 * cohort["R"]
    else:
        cohort["Target"] = cohort["Target"].astype("float64")
        expected = cohort["EntryPrice"] + 2 * cohort["R"]
        inconsistent = cohort[abs(cohort["Target"] - expected) > 0.01]["Ticker"].tolist()
        if inconsistent:
            warnings.warn(
                f"Provided Target differs from EntryPrice+2R by >0.01 for: {inconsistent}. "
                "Using provided Target values."
            )

    return cohort.reset_index(drop=True)


def _fetch_price_data(trades_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    cache: dict[str, pd.DataFrame] = {}
    unique_tickers = trades_df["Ticker"].unique().tolist()

    # Group tickers that share the same fetch window (same min/max entry dates).
    # In most cohort use cases this is one group; worst case it's N groups.
    window_groups: dict[tuple, list[str]] = {}
    for ticker in unique_tickers:
        ticker_trades = trades_df[trades_df["Ticker"] == ticker]
        fetch_start = (ticker_trades["EntryDate"].min() + pd.Timedelta(days=1)).strftime(
            "%Y-%m-%d"
        )
        fetch_end = (
            ticker_trades["EntryDate"].max() + pd.Timedelta(days=CALENDAR_DAY_BUFFER)
        ).strftime("%Y-%m-%d")
        key = (fetch_start, fetch_end)
        window_groups.setdefault(key, []).append(ticker)

    for (fetch_start, fetch_end), tickers in window_groups.items():
        try:
            raw = yf.download(
                tickers,
                start=fetch_start,
                end=fetch_end,
                multi_level_index=True,
                auto_adjust=True,
                progress=False,
                threads=True,
            )
        except Exception as exc:
            warnings.warn(f"yfinance download failed for {tickers}: {exc}. Skipping.")
            for t in tickers:
                cache[t] = pd.DataFrame()
            continue

        if raw.empty:
            for t in tickers:
                cache[t] = pd.DataFrame()
            continue

        # Single-ticker download: yfinance may return flat columns instead of MultiIndex.
        if not isinstance(raw.columns, pd.MultiIndex):
            # Wrap into MultiIndex so extraction logic is uniform.
            if len(tickers) == 1:
                raw.columns = pd.MultiIndex.from_tuples(
                    [(col, tickers[0]) for col in raw.columns]
                )
            else:
                for t in tickers:
                    cache[t] = pd.DataFrame()
                continue

        for ticker in tickers:
            try:
                df = raw[["High", "Low", "Close"]].xs(ticker, axis=1, level=1)
                df = df.dropna(how="all")
                # Ensure index is tz-naive for comparison with EntryDate.
                if df.index.tz is not None:
                    df.index = df.index.tz_localize(None)
                cache[ticker] = df
            except KeyError:
                warnings.warn(
                    f"No data returned for ticker '{ticker}'. It may be invalid or delisted."
                )
                cache[ticker] = pd.DataFrame()

    return cache


def _evaluate_trade(row: pd.Series, price_cache: dict[str, pd.DataFrame]) -> dict:
    ticker_df = price_cache.get(row["Ticker"], pd.DataFrame())

    _no_data = {"Outcome": float("nan"), "DaysToResolution": pd.NA, "MAE": float("nan"), "MFE": float("nan")}

    if ticker_df.empty:
        return _no_data

    post_entry_start = row["EntryDate"] + pd.Timedelta(days=1)
    window = ticker_df[ticker_df.index >= post_entry_start].iloc[:MAX_HOLDING_DAYS]

    if window.empty:
        warnings.warn(
            f"{row['Ticker']} @ {row['EntryDate'].date()}: "
            "no trading days found after entry date."
        )
        return _no_data

    if len(window) < MAX_HOLDING_DAYS:
        warnings.warn(
            f"{row['Ticker']} @ {row['EntryDate'].date()}: "
            f"only {len(window)} trading days available (max is {MAX_HOLDING_DAYS})."
        )

    stop_loss = row["StopLoss"]
    target = row["Target"]
    entry_price = row["EntryPrice"]
    r = row["R"]

    min_low = float("inf")
    max_high = float("-inf")

    for i, (_, bar) in enumerate(window.iterrows()):
        min_low = min(min_low, bar["Low"])
        max_high = max(max_high, bar["High"])

        hit_stop = bar["Low"] <= stop_loss
        hit_target = bar["High"] >= target

        mae = round((min_low - entry_price) / r, 4)
        mfe = round((max_high - entry_price) / r, 4)

        if hit_stop:
            return {"Outcome": -1.0, "DaysToResolution": i + 1, "MAE": mae, "MFE": mfe}
        if hit_target:
            return {"Outcome": 2.0, "DaysToResolution": i + 1, "MAE": mae, "MFE": mfe}

    # Neither stop nor target hit — close at final day's close.
    close_price = window.iloc[-1]["Close"]
    fractional_r = round((close_price - entry_price) / r, 4)
    mae = round((min_low - entry_price) / r, 4)
    mfe = round((max_high - entry_price) / r, 4)
    return {"Outcome": fractional_r, "DaysToResolution": len(window), "MAE": mae, "MFE": mfe}


def evaluate_cohort(
    cohort: Union[pd.DataFrame, list[dict]],
) -> pd.DataFrame:
    """
    Evaluate trade outcomes for a cohort of stocks.

    Parameters
    ----------
    cohort : DataFrame or list of dicts
        Required fields: Ticker, EntryDate, EntryPrice, StopLoss.
        Optional: Target (derived as EntryPrice + 2*R if omitted).

    Returns
    -------
    pd.DataFrame
        Columns: Ticker, EntryDate, EntryPrice, R, StopLoss, Target,
                 Outcome (float R-multiple), DaysToResolution (int).

    Outcome values:
        -1.0       stop-loss hit
        +2.0       target hit
        fractional position closed at day-60 close (e.g. +0.45, -0.2)
        NaN        data unavailable for ticker
    """
    trades_df = _normalize_input(cohort)
    price_cache = _fetch_price_data(trades_df)
    results = [_evaluate_trade(row, price_cache) for _, row in trades_df.iterrows()]

    out = trades_df[["Ticker", "EntryDate", "EntryPrice", "R", "StopLoss", "Target"]].copy()
    out["Outcome"] = [r["Outcome"] for r in results]
    out["DaysToResolution"] = pd.array(
        [r["DaysToResolution"] for r in results], dtype="Int64"
    )
    out["MAE"] = [r["MAE"] for r in results]
    out["MFE"] = [r["MFE"] for r in results]

    return out.reset_index(drop=True)


def print_diagnostics(df: pd.DataFrame) -> None:
    """
    Print a text-based MAE/MFE diagnostic summary for the cohort.

    Interpretation guide
    --------------------
    MAE (Maximum Adverse Excursion): how far price moved against the entry before resolution.
      Expressed as a negative R-multiple (e.g. -0.30R means price fell 30% of R below entry).
    MFE (Maximum Favorable Excursion): how far price moved in favour of the entry before resolution.
      Expressed as a positive R-multiple (e.g. +1.50R means price rose 1.5× R above entry).

    Key diagnostic: median MAE of winning trades (+2R)
      - If winners barely pulled back (e.g. median MAE > -0.30R), the stop is set too wide —
        price never came close to it on winning trades, meaning risk is being wasted.
      - If winners frequently touch -0.80R or deeper before recovering, the stop is well-placed
        but entries may need tightening.
    """
    valid = df.dropna(subset=["Outcome", "MAE", "MFE"])
    if valid.empty:
        print("No valid trades to summarise.")
        return

    winners  = valid[valid["Outcome"] == 2.0]
    losers   = valid[valid["Outcome"] == -1.0]
    expired  = valid[(valid["Outcome"] != 2.0) & (valid["Outcome"] != -1.0)]
    n_total  = len(valid)

    sep = "─" * 58

    print(f"\n{'═' * 58}")
    print(f"  PATH EFFICIENCY DIAGNOSTICS  (MAE / MFE Analysis)")
    print(f"{'═' * 58}")
    print(f"  Cohort size : {n_total} trades")
    print(f"  Winners (+2R): {len(winners)}   Losers (-1R): {len(losers)}   Expired: {len(expired)}")
    print(sep)

    def _stats(series, label):
        if series.empty:
            print(f"  {label:<28}  (no data)")
            return
        print(f"  {label:<28}  "
              f"median={series.median():+.3f}R  "
              f"mean={series.mean():+.3f}R  "
              f"min={series.min():+.3f}R  "
              f"max={series.max():+.3f}R")

    print("\n  MAE (adverse excursion — lower is worse)")
    _stats(winners["MAE"],  "Winners  (+2R)")
    _stats(losers["MAE"],   "Losers   (-1R)")
    _stats(expired["MAE"],  "Expired  (day-60)")
    _stats(valid["MAE"],    "All trades")

    print("\n  MFE (favorable excursion — higher is better)")
    _stats(winners["MFE"],  "Winners  (+2R)")
    _stats(losers["MFE"],   "Losers   (-1R)")
    _stats(expired["MFE"],  "Expired  (day-60)")
    _stats(valid["MFE"],    "All trades")

    print(f"\n{sep}")
    print("  STOP-LOSS EFFICIENCY VERDICT")
    print(sep)

    if not winners.empty:
        med_mae_win = winners["MAE"].median()
        print(f"\n  Median MAE of winning trades : {med_mae_win:+.3f}R")
        if med_mae_win > -0.30:
            verdict = ("WIDE — winners never threatened the stop. "
                       "Consider tightening by 30–50% to improve R/R.")
        elif med_mae_win > -0.60:
            verdict = ("REASONABLE — winners pulled back moderately before running. "
                       "Stop placement appears efficient.")
        else:
            verdict = ("TIGHT — winners frequently dipped close to the stop before recovering. "
                       "Entries may need refinement or stop needs slight widening.")
        print(f"  Verdict  : {verdict}")

    if not losers.empty:
        med_mfe_lose = losers["MFE"].median()
        print(f"\n  Median MFE of losing trades  : {med_mfe_lose:+.3f}R")
        if med_mfe_lose > 1.0:
            verdict2 = ("Target may be too far — losers reached >1R of favourable "
                        "excursion before reversing. Consider a tighter target or trailing stop.")
        elif med_mfe_lose > 0.40:
            verdict2 = ("Losers showed meaningful early run-up before reversing. "
                        "A partial profit at 1R could improve expectancy.")
        else:
            verdict2 = ("Losers moved straight against entry — little to no early run-up. "
                        "Target placement looks appropriate.")
        print(f"  Verdict  : {verdict2}")

    print(f"\n{'═' * 58}\n")



SAMPLE_COHORT = [
    {"Ticker": "AAPL",  "EntryDate": "2024-01-05", "EntryPrice": 179.15, "StopLoss": 175.00},
    {"Ticker": "MSFT",  "EntryDate": "2024-01-10", "EntryPrice": 374.00, "StopLoss": 373.50},
    {"Ticker": "GOOGL", "EntryDate": "2024-01-02", "EntryPrice": 140.00, "StopLoss": 130.00},
]

print("Running sample cohort evaluation...\n")
result = evaluate_cohort(SAMPLE_COHORT)
pd.set_option("display.float_format", "{:.4f}".format)
print(result.to_string(index=False))
print_diagnostics(result)
