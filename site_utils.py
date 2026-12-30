"""Helpers shared by the website pages."""
import streamlit as st
import pandas as pd
import yfinance as yf

from engine import run_backtest
from metrics import summary


@st.cache_data(ttl=3600, show_spinner="Downloading prices...")
def _download(ticker, start, end):
    data = yf.download(ticker, start=start, end=end, progress=False)
    if not data.empty:
        data.columns = data.columns.get_level_values(0)
        data = data.dropna(subset=["Close"])
    if data.empty:
        # Raising means the failed result is not cached, so you can retry.
        raise ValueError(
            f"No data found for {ticker}. Check the ticker and the dates. "
            "If they look right, Yahoo may be unavailable. Try again in a minute."
        )
    return data


def load_data(ticker, start, end):
    """Daily prices for one ticker. Raises ValueError with a readable message."""
    ticker = ticker.strip().upper()
    if not ticker:
        raise ValueError("Type a ticker, for example SPY.")
    if "," in ticker or " " in ticker:
        raise ValueError("Type one ticker only.")
    if start >= end:
        raise ValueError("The start date has to be before the end date.")
    return _download(ticker, str(start), str(end))


def sma_lines(close, short, long):
    """The two averages, worked out the same way as strategies/sma.py."""
    return close.rolling(window=short).mean(), close.rolling(window=long).mean()


def rsi_parts(close, period):
    """The steps of the RSI, worked out the same way as strategies/rsi.py."""
    delta = close.diff()
    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)
    avg_gain = gains.rolling(window=period).mean()
    avg_loss = losses.rolling(window=period).mean()
    rsi = 100 - (100 / (1 + avg_gain / avg_loss))
    return delta, gains, losses, avg_gain, avg_loss, rsi


def backtest(data, strategy, label, capital):
    """Runs the strategy and buy and hold with the existing engine."""
    signals = strategy.generate_signals(data)
    results = run_backtest(data, signals, starting_capital=capital)
    # Buy and hold: one buy on day one, never sell (same as main.py).
    hold_signals = signals * 0
    hold_signals.iloc[0] = 1
    hold = run_backtest(data, hold_signals, starting_capital=capital)
    return {
        "signals": signals,
        "values": results["Portfolio Value"],
        "hold_values": hold["Portfolio Value"],
        "row": summary(results["Portfolio Value"], data, signals, label),
        "hold_row": summary(hold["Portfolio Value"], data, hold_signals, "Buy and hold"),
    }


def trade_log(close, signals):
    """Each buy and the sell that closed it, plus the share of days spent holding."""
    trades, entry, days_in = [], None, 0
    for date, price, signal in zip(close.index, close, signals):
        if signal == 1 and entry is None:
            entry = (date, price)
        elif signal == -1 and entry is not None:
            trades.append((*entry, date, price, "Closed"))
            entry = None
        days_in += entry is not None
    if entry is not None:
        trades.append((*entry, close.index[-1], close.iloc[-1], "Still holding"))
    table = pd.DataFrame(trades, columns=["Bought", "Buy price", "Sold", "Sell price", "Status"])
    table["Result %"] = (table["Sell price"] / table["Buy price"] - 1) * 100
    return table, days_in / len(close) * 100
