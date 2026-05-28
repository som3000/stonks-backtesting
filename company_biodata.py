import os
import yfinance as yf

# 1. Create the 'data/' directory if it doesn't exist
output_folder = "data"
os.makedirs(output_folder, exist_ok=True)

print(f"Directory safely configured at: ./{output_folder}/")

# 2. Fetch Sobha Limited data from Yahoo Finance
name = "ONGC.NS"
sobha = yf.Ticker(name)

# =====================================================================
# FILE 1: Save Historical Stock Prices (CSV format for spreadsheets)
# =====================================================================
historical_data = sobha.history(period="6mo")
# Reset index so 'Date' becomes a readable column in the CSV
historical_csv_path = os.path.join(output_folder, "ongc_stock_prices.csv")
historical_data.reset_index().to_csv(historical_csv_path, index=False)
print(f"✓ Stock prices saved to: {historical_csv_path}")

# =====================================================================
# FILE 2: Save Financial Statements (CSV format)
# =====================================================================
financials_csv_path = os.path.join(output_folder, "ongc_financials.csv")
# Combines Income Statement, Balance Sheet, and Cash Flow vertically into one clean file
with open(financials_csv_path, "w", encoding="utf-8") as f:
    f.write("=== INCOME STATEMENT ===\n")
    sobha.financials.to_csv(f)
    f.write("\n\n=== BALANCE SHEET ===\n")
    sobha.balance_sheet.to_csv(f)
    f.write("\n\n=== CASH FLOW STATEMENT ===\n")
    sobha.cashflow.to_csv(f)
print(f"✓ Financial statements saved to: {financials_csv_path}")

# =====================================================================
# FILE 3: Save Profile & Valuation Summary (TXT format for easy reading)
# =====================================================================
info = sobha.info
profile_txt_path = os.path.join(output_folder, "ongc_profile_summary.txt")

with open(profile_txt_path, "w", encoding="utf-8") as f:
    f.write("==================================================\n")
    f.write(f"SOBHA LIMITED INVESTMENT PROFILE SUMMARY\n")
    f.write("==================================================\n\n")
    f.write(f"Company Official Name : {info.get('longName', 'N/A')}\n")
    f.write(f"Industry Sector       : {info.get('industry', 'N/A')}\n")
    f.write(f"Market Capitalization : INR {info.get('marketCap', 0):,}\n")
    f.write(f"Trailing P/E Ratio    : {info.get('trailingPE', 'N/A')}\n")
    f.write(f"Dividend Yield        : {info.get('dividendYield', 0) * 100}%\n")
    f.write(f"52-Week High Price    : INR {info.get('fiftyTwoWeekHigh', 'N/A')}\n")
    f.write(f"52-Week Low Price     : INR {info.get('fiftyTwoWeekLow', 'N/A')}\n\n")
    f.write("--- Business Summary ---\n")
    f.write(f"{info.get('longBusinessSummary', 'No summary available.')}\n")

print(f"✓ Text profile summary saved to: {profile_txt_path}")
print("\n[Success] All findings stored. Check your 'data/' folder.")
