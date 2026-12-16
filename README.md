# 📈 Bitcoin Market Insights

**How has Bitcoin behaved over 12 years, and has it become less risky?** This project analyses 4,526 days of Bitcoin price data, from January 2014 to May 2026. It looks at the long-term trend, volatility, moving-average signals, crashes and recoveries, and yearly returns.

**Tools:** Python · pandas · NumPy · Matplotlib · time-series analysis

---

## Key findings

| # | Finding |
|---|---------|
| 1 | **Huge long-term growth.** The price rose from about $752 to $76,620, a compound annual growth rate of **45%**. The all-time high in the data is **$124,824** (6 Oct 2025). |
| 2 | **Volatility has fallen by about a third.** Average annualised volatility dropped from **65%** (2014–2017) to **45%** (2023–2026). Days with moves over 10% fell from 45 to just 4. |
| 3 | **Crashes are deep but recovered.** The three worst falls were -84% (2017–18), -81% (2014–15) and -77% (2021–22). Each took around 2.3 to 3 years to reach a new high. |
| 4 | **It's in a drawdown now.** At the end of the data, the price was **39% below** its October 2025 peak. |
| 5 | **Moving-average crossovers are noisy.** There were 11 "golden crosses" (50-day average rising above the 200-day) and 11 "death crosses". Several reversed within weeks, so they work better as trend context than as trading signals. |
| 6 | **The most extreme day** was **-37.5% on 12 March 2020**, the COVID market crash. |

![Price trend](charts/01_price_trend.png)
![Volatility](charts/02_volatility.png)
![Drawdowns](charts/03_drawdowns.png)
![Yearly returns](charts/04_yearly_returns.png)

---

## Method

1. **Prepare:** parse dates, remove duplicates, set a daily frequency so any missing days are visible, and fill short gaps by interpolation.
2. **Engineer features:** daily and log returns, 50- and 200-day moving averages, 30-day annualised volatility (using √365, since crypto trades every day), running peak and drawdown.
3. **Detect events:** golden and death crosses, and the largest peak-to-trough drawdowns with the date each one recovered.
4. **Summarise:** calendar-year returns and average volatility, plus volatility regimes (low, medium and high terciles).

All engineered features are saved to `data/btc_daily_features.csv` for further analysis or a Power BI or Tableau dashboard.

## Project structure

```
bitcoin-market-insights/
├── data/
│   ├── btc_daily_raw.csv        # Daily price, market cap, transactions and active addresses
│   └── btc_daily_features.csv   # Output: returns, moving averages, volatility, drawdowns
├── charts/                      # Output: four PNG charts
└── src/analysis.py              # Full analysis
```

## How to run

```bash
pip install pandas numpy matplotlib
python src/analysis.py
```

## Data source

[Coin Metrics Community Network Data](https://github.com/coinmetrics/data), daily BTC reference rate in USD. This is a portfolio analysis, not financial advice.

---

*By **Ali Abdi**, Junior Data Analyst · [LinkedIn](https://www.linkedin.com/in/ali-abdi-3115bb1ba)*
