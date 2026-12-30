import numpy as np


def total_return(values):
    return (values.iloc[-1] / values.iloc[0] - 1) * 100


def annualised_return(values):
    years = len(values) / 252          # about 252 trading days a year
    return ((values.iloc[-1] / values.iloc[0]) ** (1 / years) - 1) * 100


def sharpe_ratio(values, risk_free_rate=0.0):
    daily_returns = values.pct_change().dropna()
    excess = daily_returns - risk_free_rate / 252
    if excess.std() == 0:
        return 0.0
    return (excess.mean() / excess.std()) * np.sqrt(252)


def max_drawdown(values):
    running_peak = values.cummax()
    drawdown = (values - running_peak) / running_peak
    return drawdown.min() * 100


def trade_stats(data, signals):
    """Returns (number of completed trades, win rate %)."""
    entry_price = None
    profits = []
    for price, signal in zip(data["Close"], signals):
        if signal == 1 and entry_price is None:
            entry_price = price
        elif signal == -1 and entry_price is not None:
            profits.append(price - entry_price)
            entry_price = None
    if not profits:
        return 0, 0.0
    wins = sum(1 for p in profits if p > 0)
    return len(profits), wins / len(profits) * 100


def summary(values, data, signals, label):
    trades, win_rate = trade_stats(data, signals)
    return {
        "Strategy": label,
        "Total return %": round(total_return(values), 2),
        "Annualised return %": round(annualised_return(values), 2),
        "Sharpe ratio": round(sharpe_ratio(values), 2),
        "Max drawdown %": round(max_drawdown(values), 2),
        "Trades": trades,
        "Win rate %": round(win_rate, 1),
    }