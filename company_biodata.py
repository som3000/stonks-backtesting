import os
import yfinance as yf

def download_stock_research(ticker_symbol):
    """
    Downloads stock prices, basic profile info, and financials for a ticker,
    and organizes them into a dedicated company folder inside data/.
    """
    print(f"\nProcessing data for: {ticker_symbol}...")
    
    # 1. Initialize the yfinance Ticker object
    ticker = yf.Ticker(ticker_symbol)
    
    # 2. Extract company info safely to determine the clean folder name
    info = ticker.info
    company_name = info.get('longName', ticker_symbol)
    
    # Clean the company name to avoid invalid folder characters (like commas or periods)
    clean_folder_name = "".join(c for c in company_name if c.isalnum() or c in (' ', '_')).strip()
    
    # 3. Create the targeted path: data/Company_Name/
    target_directory = os.path.join("data", clean_folder_name)
    os.makedirs(target_directory, exist_ok=True)
    
    # =====================================================================
    # FILE 1: Stock Prices (CSV)
    # =====================================================================
    historical_data = ticker.history(period="6mo")
    historical_data.index = historical_data.index.date # Strip timezones
    price_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
    clean_prices = historical_data[price_cols]
    
    price_path = os.path.join(target_directory, "stock_prices.csv")
    clean_prices.to_csv(price_path, index_label="Date")
    print(f"  ✓ Saved stock prices to: {price_path}")
    
    # =====================================================================
    # FILE 2: Profile Summary (TXT)
    # =====================================================================
    summary_path = os.path.join(target_directory, "summary.txt")
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(f"==================================================\n")
        f.write(f"{company_name.upper()} PROFILE & VALUATION\n")
        f.write(f"==================================================\n\n")
        f.write(f"Ticker Symbol         : {ticker_symbol}\n")
        f.write(f"Industry Sector       : {info.get('industry', 'N/A')}\n")
        f.write(f"Market Capitalization : INR {info.get('marketCap', 0):,}\n")
        f.write(f"Trailing P/E Ratio    : {info.get('trailingPE', 'N/A')}\n")
        f.write(f"52-Week High Price    : INR {info.get('fiftyTwoWeekHigh', 'N/A')}\n")
        f.write(f"52-Week Low Price     : INR {info.get('fiftyTwoWeekLow', 'N/A')}\n\n")
        f.write("--- Business Summary ---\n")
        f.write(f"{info.get('longBusinessSummary', 'No summary available.')}\n")
    print(f"  ✓ Saved company text summary to: {summary_path}")
    
    # =====================================================================
    # FILE 3: Financial Statements (CSV)
    # =====================================================================
    financials_path = os.path.join(target_directory, "financials.csv")
    with open(financials_path, "w", encoding="utf-8") as f:
        f.write("=== INCOME STATEMENT ===\n")
        ticker.financials.to_csv(f)
        f.write("\n\n=== BALANCE SHEET ===\n")
        ticker.balance_sheet.to_csv(f)
        f.write("\n\n=== CASH FLOW STATEMENT ===\n")
        ticker.cashflow.to_csv(f)
    print(f"  ✓ Saved consolidated financial reports to: {financials_path}")
    
    print(f"[Done] Research files organized successfully inside '{target_directory}'\n")

# =====================================================================
# Execution: Run the function for any stock by changing or adding tickers
# =====================================================================
if __name__ == "__main__":
    # You can pass any tickers you want to fetch into this list
    my_stocks = ["HDFCBANK.NS"]
    
    for stock in my_stocks:
        try:
            download_stock_research(stock)
        except Exception as e:
            print(f"❌ Failed to download data for {stock}. Error: {e}")
