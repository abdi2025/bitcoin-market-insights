"""
Bitcoin Market Insights
-----------------------
Time-series analysis of daily Bitcoin price data: long-term trend,
volatility regimes, moving-average crossovers, drawdowns and yearly returns.

Run from the repository root:
    python src/analysis.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "btc_daily_raw.csv"
OUT = ROOT / "data" / "btc_daily_features.csv"
CHARTS = ROOT / "charts"
START = "2014-01-01"

BLUE, GREY, ORANGE, RED, GREEN = "#2a6f97", "#9aa5b1", "#e07a2f", "#c0392b", "#2e8b57"
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False,
                     "axes.spines.right": False, "font.size": 10})


def load() -> pd.DataFrame:
    df = pd.read_csv(RAW, parse_dates=["time"]).rename(columns={
        "time": "Date", "PriceUSD": "Price", "CapMrktCurUSD": "MarketCap",
        "TxCnt": "Transactions", "AdrActCnt": "ActiveAddresses"})
    df = (df.drop_duplicates("Date").set_index("Date").sort_index()
            .asfreq("D"))                      # make any missing days explicit
    gaps = int(df["Price"].isna().sum())
    df["Price"] = df["Price"].interpolate(limit=3)
    print(f"Filled {gaps} missing daily price(s) by interpolation")
    return df.loc[START:]


def features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["Return"] = df["Price"].pct_change()
    df["LogReturn"] = np.log(df["Price"]).diff()
    df["MA50"] = df["Price"].rolling(50).mean()
    df["MA200"] = df["Price"].rolling(200).mean()
    # 30-day rolling volatility, annualised (crypto trades 365 days a year)
    df["Vol30"] = df["LogReturn"].rolling(30).std() * np.sqrt(365)
    df["Peak"] = df["Price"].cummax()
    df["Drawdown"] = df["Price"] / df["Peak"] - 1
    above = (df["MA50"] > df["MA200"]).astype(int)
    df["Cross"] = above.diff().map({1: "Golden cross", -1: "Death cross"})
    df.loc[df["MA200"].isna(), "Cross"] = np.nan
    q = df["Vol30"].quantile([1 / 3, 2 / 3])
    df["VolRegime"] = pd.cut(df["Vol30"], [0, q.iloc[0], q.iloc[1], np.inf],
                             labels=["Low", "Medium", "High"])
    return df


def drawdown_table(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """Largest peak-to-trough falls, with recovery dates."""
    rows, in_dd = [], False
    for date, dd in df["Drawdown"].items():
        if dd < 0 and not in_dd:
            in_dd, peak_date, trough, trough_date = True, date - pd.Timedelta(days=1), dd, date
        elif in_dd and dd < trough:
            trough, trough_date = dd, date
        elif in_dd and dd == 0:
            rows.append((peak_date, trough_date, date, trough)); in_dd = False
    if in_dd:
        rows.append((peak_date, trough_date, pd.NaT, trough))
    t = pd.DataFrame(rows, columns=["Peak", "Trough", "Recovered", "MaxFall"])
    t = t.nsmallest(n, "MaxFall")
    t["DaysToRecover"] = (t["Recovered"] - t["Peak"]).dt.days
    return t


def yearly(df: pd.DataFrame) -> pd.DataFrame:
    y = df["Price"].resample("YE").last()
    first = df["Price"].iloc[0]
    out = pd.DataFrame({"Close": y.round(0)})
    out["Return_%"] = (y.pct_change().fillna(y.iloc[0] / first - 1) * 100).round(1)
    out["AvgVol_%"] = (df["Vol30"].resample("YE").mean() * 100).round(1)
    out.index = out.index.year
    return out


def charts(df: pd.DataFrame, dd: pd.DataFrame, yr: pd.DataFrame) -> None:
    CHARTS.mkdir(exist_ok=True)

    # 1. Price with moving averages and crossovers (log scale)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df.index, df["Price"], color=GREY, lw=1, label="Daily price")
    ax.plot(df.index, df["MA50"], color=BLUE, lw=1.4, label="50-day average")
    ax.plot(df.index, df["MA200"], color=ORANGE, lw=1.6, label="200-day average")
    for kind, col, mk in [("Golden cross", GREEN, "^"), ("Death cross", RED, "v")]:
        pts = df[df["Cross"] == kind]
        ax.scatter(pts.index, pts["MA200"], color=col, marker=mk, s=45, zorder=5,
                   label=f"{kind} ({len(pts)})")
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.set_title("Bitcoin price, 2014 to 2026 (log scale) with moving-average crossovers", loc="left")
    ax.legend(frameon=False, ncol=3, fontsize=9)
    fig.tight_layout(); fig.savefig(CHARTS / "01_price_trend.png"); plt.close(fig)

    # 2. Rolling volatility
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.fill_between(df.index, df["Vol30"] * 100, color=BLUE, alpha=0.35)
    ax.plot(df.index, df["Vol30"] * 100, color=BLUE, lw=0.8)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_title("30-day volatility (annualised): calmer as the market has matured", loc="left")
    fig.tight_layout(); fig.savefig(CHARTS / "02_volatility.png"); plt.close(fig)

    # 3. Drawdown from all-time high
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.fill_between(df.index, df["Drawdown"] * 100, 0, color=RED, alpha=0.35)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    worst = dd.iloc[0]
    ax.annotate(f"{worst['MaxFall']:.0%} ({worst['Trough']:%b %Y})",
                (worst["Trough"], worst["MaxFall"] * 100), xytext=(15, 5),
                textcoords="offset points", fontsize=9)
    ax.set_title("Distance below the previous all-time high", loc="left")
    fig.tight_layout(); fig.savefig(CHARTS / "03_drawdowns.png"); plt.close(fig)

    # 4. Yearly returns
    fig, ax = plt.subplots(figsize=(10, 4))
    colours = [GREEN if v >= 0 else RED for v in yr["Return_%"]]
    ax.bar(yr.index.astype(str), yr["Return_%"], color=colours)
    for x, v in enumerate(yr["Return_%"]):
        ax.text(x, v + (25 if v >= 0 else -60), f"{v:+.0f}%", ha="center", fontsize=8)
    ax.axhline(0, color="black", lw=0.6)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_title(f"Calendar-year return ({yr.index[-1]} runs to {df.index[-1]:%d %b})", loc="left")
    fig.tight_layout(); fig.savefig(CHARTS / "04_yearly_returns.png"); plt.close(fig)


def main() -> None:
    df = features(load())
    dd, yr = drawdown_table(df), yearly(df)
    charts(df, dd, yr)
    df.to_csv(OUT)

    print(f"Period: {df.index[0]:%d %b %Y} to {df.index[-1]:%d %b %Y} ({len(df):,} days)")
    print(f"Price: ${df['Price'].iloc[0]:,.0f} -> ${df['Price'].iloc[-1]:,.0f}")
    yrs = (df.index[-1] - df.index[0]).days / 365.25
    print(f"CAGR: {(df['Price'].iloc[-1] / df['Price'].iloc[0]) ** (1 / yrs) - 1:.1%}")
    print(f"Current drawdown: {df['Drawdown'].iloc[-1]:.1%}")
    print(f"Best day: {df['Return'].max():.1%} on {df['Return'].idxmax():%d %b %Y}")
    print(f"Worst day: {df['Return'].min():.1%} on {df['Return'].idxmin():%d %b %Y}")
    print(f"Days with a move over 10%: {(df['Return'].abs() > 0.10).sum()}")
    print("\nCrosses:\n", df["Cross"].value_counts())
    print("\nVol by 3-yr period:\n", (df["Vol30"].groupby(df.index.year // 3 * 3).mean() * 100).round(1))
    print("\nDrawdowns:\n", dd)
    print("\nYearly:\n", yr)


if __name__ == "__main__":
    main()
