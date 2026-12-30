import argparse
import yfinance as yf

from config import TICKER, START_DATE, END_DATE, STARTING_CAPITAL
from engine import run_backtest
from metrics import summary
from plot import plot_equity_curve, plot_signals
from strategies.sma import SMAStrategy
from strategies.rsi import RSIStrategy

STRATEGIES = {
    "sma": SMAStrategy,
    "rsi": RSIStrategy,
}


def parse_args():
    parser = argparse.ArgumentParser(description="Simple strategy backtester")
    parser.add_argument("--ticker", default=TICKER, help="stock ticker, e.g. SPY")
    parser.add_argument("--strategy", default="sma", choices=STRATEGIES.keys())
    parser.add_argument("--start", default=START_DATE)
    parser.add_argument("--end", default=END_DATE)
    parser.add_argument("--capital", type=float, default=STARTING_CAPITAL)
    return parser.parse_args()


def main():
    args = parse_args()

    # 1. Get the data
    data = yf.download(args.ticker, start=args.start, end=args.end, progress=False)
    if data.empty:
        raise SystemExit(f"No data found for {args.ticker}. Check the ticker and dates.")
    data.columns = data.columns.get_level_values(0)

    # 2. Build the chosen strategy and generate signals
    strategy = STRATEGIES[args.strategy]()
    label = type(strategy).__name__
    signals = strategy.generate_signals(data)

    # 3. Run the engine for the strategy
    results = run_backtest(data, signals, starting_capital=args.capital)

    # 4. Buy-and-hold: same engine, one buy on day one, never sell
    hold_signals = signals * 0
    hold_signals.iloc[0] = 1
    hold = run_backtest(data, hold_signals, starting_capital=args.capital)

    # 5. Metrics for both
    rows = [
        summary(results["Portfolio Value"], data, signals, label),
        summary(hold["Portfolio Value"], data, hold_signals, "Buy and hold"),
    ]

    print(f"\n{args.ticker}  {args.start} to {args.end}  starting capital {args.capital:,.0f}")
    for row in rows:
        print()
        for key, value in row.items():
            print(f"{key:<22}{value}")

    # 6. Charts
    equity_path = plot_equity_curve(results, hold, label, args.ticker)
    signals_path = plot_signals(data, signals, label, args.ticker)
    print(f"\nSaved charts:\n  {equity_path}\n  {signals_path}")


if __name__ == "__main__":
    main()