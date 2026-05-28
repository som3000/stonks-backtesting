import numpy as np
import pandas as pd
import yfinance as yf


def run_backtest(ticker, start_date, end_date, short_window=20, long_window=50):
    """Runs a basic vectorized moving average crossover backtest."""
    # 1. Fetch historical OHLCV data
    df = yf.download(ticker, start=start_date, end=end_date)

    # Flatten MultiIndex columns if yfinance returns them
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    if df.empty:
        print(f"No data found for {ticker}")
        return None

    # Keep only what we need to prevent clutter
    df = df[["Close"]].copy()

    # 2. Feature Engineering: Calculate Rolling Moving Averages
    df["Signal_Short"] = df["Close"].rolling(window=short_window).mean()
    df["Signal_Long"] = df["Close"].rolling(window=long_window).mean()

    # Drop NaNs caused by the rolling lookback window
    df.dropna(inplace=True)

    # 3. Signal Generation (Vectorized)
    # 1 = Short-term price momentum is up (Buy). 0 = Neutral/Cash.
    df["Signal"] = np.where(df["Signal_Short"] > df["Signal_Long"], 1, 0)

    # CRITICAL STEP: Shift signals by 1 day to prevent lookahead bias.
    # You calculate today's signal at the closing bell; you execute tomorrow morning.
    df["Position"] = df["Signal"].shift(1)
    df.dropna(inplace=True)

    # 4. Accounting: Calculate Market & Strategy Returns
    df["Market_Returns"] = df["Close"].pct_change()
    df["Strategy_Returns"] = df["Market_Returns"] * df["Position"]
    df.dropna(inplace=True)

    # 5. Performance Metrics Metrics
    cum_market_return = (1 + df["Market_Returns"]).prod() - 1
    cum_strategy_return = (1 + df["Strategy_Returns"]).prod() - 1

    win_rate = len(df[df["Strategy_Returns"] > 0]) / len(df[df["Position"] != 0])

    # Calculate Sharpe Ratio (Annualized, assuming 252 trading days)
    daily_mean = df["Strategy_Returns"].mean()
    daily_std = df["Strategy_Returns"].std()
    sharpe_ratio = (
        (daily_mean / daily_std) * np.sqrt(252) if daily_std != 0 else 0
    )

    # Print out summary statistics
    print(f"=== Backtest Results for {ticker} ===")
    print(f"Period: {start_date} to {end_date}")
    print(f"Market Cumulative Return:   {cum_market_return:.2%}")
    print(f"Strategy Cumulative Return: {cum_strategy_return:.2%}")
    print(f"Strategy Win Rate (Days):   {win_rate:.2%}")
    print(f"Annualized Sharpe Ratio:    {sharpe_ratio:.2f}\n")

    return df


# --- Execution Block ---
if __name__ == "__main__":
    # Testing the engine on Apple stock (AAPL) over a multi-year period
    # Note: Dates are configured within our current 2026 timeline framework
    data = run_backtest(
        ticker="AAPL", start_date="2023-01-01", end_date="2026-01-01"
    )