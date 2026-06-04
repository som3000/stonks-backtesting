import pandas as pd
import yfinance as yf


def compute_r_multiples(tickers, execution_date, lookback_window=20):
    """
    Computes structural R-Multiple risk parameters for a cohort of stocks.

    Entry Price : Open price on execution_date
    Swing Low   : minimum Low across the `lookback_window` trading days before entry
    R           : Entry Price - Swing Low

    Parameters
    ----------
    tickers : list[str]
        yfinance ticker symbols, e.g. ["HDFCBANK.NS", "ONGC.NS", "SOBHA.NS"]
    execution_date : str
        Entry date as "YYYY-MM-DD". Must be a trading day.
    lookback_window : int
        Number of trading days before execution_date to scan for the Swing Low.

    Returns
    -------
    pd.DataFrame
        Columns: Ticker | Entry Price | Swing Low | R | Stop-Loss | Target
        Tickers with missing data on execution_date or R ≤ 0 are silently dropped.
    """
    entry_date = pd.Timestamp(execution_date)

    # Buffer: ×3 converts trading days to calendar days with room for holidays
    fetch_start = entry_date - pd.DateOffset(days=lookback_window * 3)
    fetch_end = entry_date + pd.DateOffset(days=1)   # yfinance end is exclusive

    raw = yf.download(
        tickers,
        start=fetch_start.strftime("%Y-%m-%d"),
        end=fetch_end.strftime("%Y-%m-%d"),
        auto_adjust=True,
        progress=False,
    )

    _EMPTY = pd.DataFrame(
        columns=["Ticker", "Entry Price", "Swing Low", "R", "Stop-Loss", "Target"]
    )

    if raw.empty:
        return _EMPTY

    # yfinance returns flat columns for a single ticker; normalise to MultiIndex
    # so the rest of the logic is uniform regardless of cohort size.
    if not isinstance(raw.columns, pd.MultiIndex):
        label = tickers[0] if isinstance(tickers, list) else tickers
        raw.columns = pd.MultiIndex.from_tuples([(col, label) for col in raw.columns])

    opens = raw["Open"]   # shape: (dates, tickers)
    lows  = raw["Low"]    # shape: (dates, tickers)

    if entry_date not in opens.index:
        print(f"[warn] {execution_date} is not a trading day in the downloaded data.")
        return _EMPTY

    # ── Entry Price ────────────────────────────────────────────────────────────
    entry_prices = opens.loc[entry_date]                       # Series[ticker]

    # ── Swing Low ──────────────────────────────────────────────────────────────
    pre_entry_lows = lows.loc[lows.index < entry_date]         # exclude entry day
    swing_lows = pre_entry_lows.tail(lookback_window).min()    # Series[ticker]

    # ── Combine & derive ───────────────────────────────────────────────────────
    result = pd.DataFrame(
        {"Entry Price": entry_prices, "Swing Low": swing_lows}
    ).dropna()

    result["R"]         = result["Entry Price"] - result["Swing Low"]
    result["Stop-Loss"] = result["Entry Price"] - result["R"]
    result["Target"]    = result["Entry Price"] + 2 * result["R"]

    # An R ≤ 0 means entry is at or below the swing low — not a valid long setup
    result = result[result["R"] > 0].round(2)

    result.index.name = "Ticker"
    return result.reset_index()[
        ["Ticker", "Entry Price", "Swing Low", "R", "Stop-Loss", "Target"]
    ]
