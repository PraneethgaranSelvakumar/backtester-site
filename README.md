# Backtester

A small Python backtester with a website on top. It tests two trading strategies on historical stock prices and compares them with simply buying and holding.

I built it to learn how backtesting works and to see how simple rules compare with an index fund over ten years.

## What it does

- Downloads daily prices with yfinance
- Runs a strategy day by day and tracks the portfolio value
- Compares the result with buy and hold on the same stock and dates
- Reports total return, annualised return, Sharpe ratio, max drawdown, number of trades and win rate
- Saves an equity curve and a buy/sell chart for each command line run

## The website

Built with Streamlit. It has three pages:

- **Home.** Guess which of the two rules or buy and hold ended with the most, then see the answer.
- **Learn the strategies.** The SMA crossover and RSI explained: the rules, the formulas, worked examples on real SPY prices, sliders to move the settings and a short quiz.
- **Try it.** Pick a ticker, dates, starting capital and strategy settings, or use a one-click example. Shows who won, the key scores, interactive charts, the trade list and a CSV download. The page address holds your settings, so you can share a result.

It is for learning, not financial advice.

## Strategies

**SMA crossover.** Buy when the 20-day average price rises above the 50-day average. Sell when it falls back below.

**RSI.** Buy when the 14-day RSI drops below 30. Sell when it rises above 70. The RSI uses a simple rolling average of gains and losses, not Wilder's smoothing.

Both are long only: all the money is in the stock or all of it is in cash.

## Results

SPY, AAPL and MSFT, 1 January 2015 to 31 December 2024, starting with 10,000.

| Ticker | Strategy | Total return % | Sharpe | Max drawdown % | Trades | Win rate % |
|---|---|---|---|---|---|---|
| SPY | SMA | 115.03 | 0.74 | -28.89 | 23 | 60.9 |
| SPY | RSI | 111.78 | 0.61 | -28.32 | 26 | 84.6 |
| SPY | Buy and hold | 240.81 | 0.79 | -33.72 | | |
| AAPL | SMA | 273.66 | 0.77 | -29.09 | 28 | 53.6 |
| AAPL | RSI | 69.76 | 0.36 | -29.94 | 29 | 69.0 |
| AAPL | Buy and hold | 935.85 | 0.97 | -38.52 | | |
| MSFT | SMA | 178.77 | 0.60 | -43.50 | 26 | 50.0 |
| MSFT | RSI | 307.73 | 0.83 | -21.63 | 28 | 85.7 |
| MSFT | Buy and hold | 958.04 | 1.01 | -37.15 | | |

Buy and hold had the higher return and the higher Sharpe ratio in all six comparisons. The strategies had a smaller max drawdown in five of the six. The exception is MSFT with SMA, where the drawdown was larger than holding. RSI on MSFT cut the drawdown from -37.15% to -21.63% but earned about a third of the buy and hold return.

A high win rate did not mean a good result. RSI won 84.6% of its trades on SPY and still earned less than half of buy and hold, because it spends long stretches in cash.

![SPY SMA equity curve](results/SPY_SMAStrategy_equity.png)
![SPY SMA signals](results/SPY_SMAStrategy_signals.png)

## Run it

```bash
git clone https://github.com/PraneethgaranSelvakumar/backtester-site.git
cd backtester-site
pip install -r requirements.txt
streamlit run app.py
```

The command line version still works:

```bash
python3 main.py
```

Options:

```bash
python3 main.py --ticker AAPL --strategy rsi
python3 main.py --ticker MSFT --strategy sma --start 2018-01-01 --end 2023-12-31 --capital 5000
```

Charts are saved in `results/`. Defaults are set in `config.py`.

## Project layout

```
app.py         website entry point: shared look and top menu
home.py        website home page
views/         the Learn and Try it pages
ui.py          website styling and interactive charts
site_utils.py  price download, backtest and trade list helpers for the website
.streamlit/    colours, fonts and server settings
main.py        command line entry point
config.py      default ticker, dates, capital and strategy settings
engine.py      steps through the days and executes the signals
metrics.py     return, Sharpe, drawdown and trade statistics
plot.py        equity curve and signal charts
strategies/
  base.py      abstract Strategy class
  sma.py       SMA crossover
  rsi.py       RSI
```

Every strategy inherits from the abstract `Strategy` class and has to define `generate_signals`. The engine only needs that method, so a new strategy is one new file and one line in `main.py`.

## Limitations

- Trades happen at the same closing price the signal was calculated from. In practice you could not act on a close that has already happened, so results are slightly optimistic.
- No trading costs, taxes or slippage.
- One ten-year period and three stocks. AAPL and MSFT were among the best performers of that decade, so beating them is a hard test and picking them is biased.
- Sharpe ratio assumes a risk-free rate of zero. Annualised figures use 252 trading days.
- No out-of-sample testing. The strategy settings (20/50 and 14/30/70) are common defaults and were not tuned.

## Possible next steps

- Fill trades at the next day's price
- Add trading costs
- Test on more stocks and periods
- Add a third strategy
