# SKILL.md - Quantitative Skills Matrix

## Core Capabilities

### 1. Structural R-Multiple Math
- Ingests an arbitrary list of tickers and fetches historical price data starting from a specific backdate.
- Identifies local swing minimums to compute the dynamic risk unit $R$ per asset.
- Evaluates forward daily high/low channels to determine precisely which boundary ($-1R$ vs $+2R$) was breached first.

### 2. Path Efficiency & Volatility Metrics
- Computes Maximum Adverse Excursion (MAE) and Maximum Favorable Excursion (MFE) during a trade's lifetime.
- Runs cohort statistics: Win Rate (Precision), Profit Factor, Strategy Expectancy, and Average Capital Velocity (R-units earned per day).

### 3. Vega-Lite Group Visualizations
- Compiles interactive Altair line charts, box plots, and survival curves tracking the decay or acceleration of a portfolio cohort.