Write a clean Python function for a Jupyter Notebook cell that takes a list of yfinance tickers, a specific execution backdate (string format), and a 'lookback_window' parameter (to scan for the swing low).

The function should:
1. Fetch historical daily data for the stocks ensuring enough data exists prior to the execution date to calculate the swing low.
2. Locate the minimum 'Low' price within the lookback window prior to the entry date. This is the Swing Low.
3. Calculate the structural risk unit: R = Entry Price (Open price on execution date) - Swing Low.
4. Output a clean pandas DataFrame summarizing: Ticker, Entry Price, Swing Low, Risk Unit (R), Stop-Loss Price (Entry - 1R), and Target Price (Entry + 2R).

Ensure the calculations are vectorized and handle any missing data or tickers that return empty DataFrames safely without crashing.