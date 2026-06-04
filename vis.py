import altair as alt
import pandas as pd

# Ensure Altair prints interactive charts natively inside your notebook
alt.renderers.enable("mimetype")

# =====================================================================
# 1. CONNECT THE PIPELINE (Reconcile Column Names)
# =====================================================================
# Inputs from your Chartink scan parameters
EXECUTION_DATE = "2024-01-15"
MY_CHARTINK_GROUP = ["AAPL", "MSFT", "GOOGL", "AMD", "NVDA"]

print("[*] STEP 1: Computing structural R parameters via past swing lows...")
# Call your Phase 1 function
initial_parameters_df = compute_r_multiples(
    tickers=MY_CHARTINK_GROUP,
    execution_date=EXECUTION_DATE,
    lookback_window=20,
)

# Bridge the column schema to match what your Evaluator engine expects
cohort_input = initial_parameters_df.rename(
    columns={"Entry Price": "EntryPrice", "Stop-Loss": "StopLoss"}
)
cohort_input["EntryDate"] = EXECUTION_DATE

print("[*] STEP 2: Executing daily forward tracking loop (Max 60 Days)...")
# Call your Phase 2/3 function
backtest_results = evaluate_cohort(cohort_input)

# Calculate Overall Strategy Expectancy metric for our chart text
valid_trades = backtest_results.dropna(subset=["Outcome"])
strategy_expectancy = valid_trades["Outcome"].mean()


# =====================================================================
# 2. VISUAL INFERENCE 1: MAE vs MFE Risk Efficiency Matrix
# =====================================================================
# This plot answers: "Is our structural stop loss (-1R) set too wide or too tight?"
scatter_chart = (
    alt.Chart(backtest_results)
    .mark_circle(size=120, opacity=0.8)
    .encode(
        x=alt.X(
            "MAE:Q",
            title="Maximum Adverse Excursion (Max Drawdown in R-Units)",
            scale=alt.Scale(domain=[-1.2, 0.1]),
        ),
        y=alt.Y(
            "MFE:Q",
            title="Maximum Favorable Excursion (Max Peak in R-Units)",
            scale=alt.Scale(domain=[-0.1, 2.5]),
        ),
        color=alt.Color(
            "Outcome:N",
            title="Trade Outcome",
            scale=alt.Scale(
                domain=[-1.0, 2.0], range=["#d62728", "#2ca02c"]
            ),  # Red for Losers, Green for Winners
        ),
        tooltip=["Ticker", "Outcome", "DaysToResolution", "MAE", "MFE"],
    )
    .properties(
        width=340,
        height=350,
        title="Path Efficiency Matrix (Where do trades reverse?)",
    )
)

# Add a vertical reference guide line at -1R (The Stop Loss Barrier)
stop_line = (
    alt.Chart(pd.DataFrame({"x": [-1.0]}))
    .mark_rule(color="red", strokeDash=[4, 4])
    .encode(x="x:Q")
)


# =====================================================================
# 3. VISUAL INFERENCE 2: Capital Velocity & Time-To-Resolution
# =====================================================================
# This plot answers: "How long does our capital stay locked up before hitting targets?"
velocity_chart = (
    alt.Chart(backtest_results)
    .mark_bar(opacity=0.75)
    .encode(
        x=alt.X(
            "DaysToResolution:Q",
            bin=alt.Bin(maxbins=15),
            title="Trading Days to Close Position",
        ),
        y=alt.Y("count():Q", title="Number of Stocks"),
        color=alt.Color(
            "Outcome:N",
            scale=alt.Scale(domain=[-1.0, 2.0], range=["#d62728", "#2ca02c"]),
        ),
    )
    .properties(
        width=340,
        height=350,
        title=f"Capital Velocity (Strategy Expectancy: {strategy_expectancy:+.2f}R)",
    )
)

# =====================================================================
# 4. DISPLAY INTUITIVE SIDE-BY-SIDE INFERENCE DASHBOARD
# =====================================================================
dashboard = alt.hconcat(scatter_chart + stop_line, velocity_chart).resolve_scale(
    color="shared"
)
dashboard.display()