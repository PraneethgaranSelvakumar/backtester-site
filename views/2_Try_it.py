import datetime as dt

import pandas as pd
import streamlit as st

from config import (TICKER, START_DATE, END_DATE, STARTING_CAPITAL, SMA_SHORT, SMA_LONG,
                    RSI_PERIOD, RSI_OVERSOLD, RSI_OVERBOUGHT)
from site_utils import backtest, load_data, rsi_parts, sma_lines, trade_log
from strategies.rsi import RSIStrategy
from strategies.sma import SMAStrategy
from ui import HOLD, RULE, SELL, lines, price_chart, rsi_chart, show

SMA, RSI = "SMA crossover", "RSI"
FIRST_DAY, TODAY = dt.date(1970, 1, 1), dt.date.today()
DEFAULTS = {
    "ticker": TICKER, "choice": SMA,
    "start": dt.date.fromisoformat(START_DATE), "end": dt.date.fromisoformat(END_DATE),
    "capital": STARTING_CAPITAL, "short": SMA_SHORT, "long": SMA_LONG,
    "period": RSI_PERIOD, "oversold": RSI_OVERSOLD, "overbought": RSI_OVERBOUGHT,
}
# Smallest and largest value allowed for each number box.
LIMITS = {"capital": (1, 10**12), "short": (1, 500), "long": (2, 500),
          "period": (2, 200), "oversold": (1, 99), "overbought": (1, 99)}
PRESETS = {
    "S&P 500, ten years": {},
    "Apple with RSI": {"ticker": "AAPL", "choice": RSI},
    "2020 crash": {"start": dt.date(2019, 6, 1), "end": dt.date(2021, 6, 1)},
    "Microsoft, slow SMA": {"ticker": "MSFT", "short": 50, "long": 200},
}


def from_link():
    """Settings saved in the page address. Anything unreadable is ignored."""
    settings = {}
    for key, default in DEFAULTS.items():
        text = st.query_params.get(key)
        if text is None:
            continue
        try:
            if isinstance(default, dt.date):
                value = min(max(dt.date.fromisoformat(text), FIRST_DAY), TODAY)
            elif key in LIMITS:
                low, high = LIMITS[key]
                value = min(max(int(text), low), high)
            elif key == "choice":
                value = {SMA: SMA, RSI: RSI}[text]
            else:
                value = text[:12]
        except (ValueError, KeyError):
            continue
        settings[key] = value
    return settings


def use(settings):
    """Fill in the sidebar with these settings and run them."""
    full = {**DEFAULTS, **settings}
    for key, value in full.items():
        st.session_state[key] = value
    st.session_state["last_run"] = full


def run_clicked():
    st.session_state["last_run"] = {k: st.session_state.get(k, v) for k, v in DEFAULTS.items()}


# A shared link fills everything in on the first visit.
if "ticker" not in st.session_state:
    linked = from_link()
    if linked:
        use(linked)
    else:
        for key, value in DEFAULTS.items():
            st.session_state.setdefault(key, value)
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)

st.title("Try it")
st.write("Start with a one-click example, or set your own in the sidebar and press **Run**. On a phone, tap » to open it.")
for column, (name, preset) in zip(st.columns(len(PRESETS)), PRESETS.items()):
    column.button(name, on_click=use, args=(preset,), width="stretch")

with st.sidebar:
    st.text_input("Ticker", key="ticker", help="The short code for a stock, like SPY or AAPL.")
    choice = st.selectbox("Strategy", [SMA, RSI], key="choice")
    st.date_input("Start date", key="start", min_value=FIRST_DAY, max_value=TODAY)
    st.date_input("End date (not included)", key="end", min_value=FIRST_DAY, max_value=TODAY)

    def number(label, key, **extra):
        low, high = LIMITS[key]
        st.number_input(label, min_value=low, max_value=high, key=key, **extra)

    number("Starting capital", "capital", step=1000)
    if choice == SMA:
        number("Short window (days)", "short")
        number("Long window (days)", "long")
    else:
        number("RSI period (days)", "period")
        number("Oversold level (buy below)", "oversold")
        number("Overbought level (sell above)", "overbought")
    st.button("Run", type="primary", on_click=run_clicked, width="stretch")

settings = st.session_state.get("last_run")
if not settings:
    st.info("Nothing has run yet.")
    st.stop()

# Check the settings before downloading anything.
if settings["choice"] == SMA:
    if settings["short"] >= settings["long"]:
        st.error("The short window has to be smaller than the long window.")
        st.stop()
    strategy = SMAStrategy(short=settings["short"], long=settings["long"])
    days_needed = settings["long"] + 1
else:
    if settings["oversold"] >= settings["overbought"]:
        st.error("The oversold level has to be lower than the overbought level.")
        st.stop()
    strategy = RSIStrategy(period=settings["period"], oversold=settings["oversold"],
                           overbought=settings["overbought"])
    days_needed = settings["period"] + 2

label = settings["choice"]
ticker = settings["ticker"].strip().upper()
try:
    with st.spinner("Running the backtest..."):
        data = load_data(ticker, settings["start"], settings["end"])
except ValueError as error:
    st.error(str(error))
    st.stop()

if len(data) < days_needed:
    st.error(
        f"The date range is too short. These settings need at least {days_needed} trading days "
        f"and this range has {len(data)}. Pick a longer range or smaller windows."
    )
    st.stop()

# Put the settings in the address bar so the result can be shared.
st.query_params.from_dict({k: str(v) for k, v in settings.items()})

out = backtest(data, strategy, label, settings["capital"])
row, hold_row, signals = out["row"], out["hold_row"], out["signals"]
trades, time_in = trade_log(data["Close"], signals)
final, hold_final = out["values"].iloc[-1], out["hold_values"].iloc[-1]

st.header(f"{ticker}: {label} vs buy and hold")
st.caption(f"{data.index[0].date()} to {data.index[-1].date()}, {len(data)} trading days. "
           "Prices are adjusted for splits and dividends.")

gap = final - hold_final
if not (signals == 1).any():
    st.warning("This strategy never bought in this period, so the money stayed in cash.")
elif gap > 0:
    st.success(f"**The rule won.** It finished {gap:,.0f} ahead of buy and hold.")
else:
    st.warning(f"**Doing nothing won.** Buy and hold finished {-gap:,.0f} ahead of the rule.")

cards = st.columns(4)
cards[0].metric("Final value", f"{final:,.0f}", f"{gap:+,.0f} vs holding", border=True)
cards[1].metric("Total return", f"{row['Total return %']:.2f}%",
                f"{row['Total return %'] - hold_row['Total return %']:+.2f} points", border=True)
cards[2].metric("Worst fall", f"{row['Max drawdown %']:.2f}%",
                f"{row['Max drawdown %'] - hold_row['Max drawdown %']:+.2f} points", border=True,
                help="Max drawdown: the biggest drop from a high point. Closer to zero is better.")
cards[3].metric("Time in the stock", f"{time_in:.0f}%", border=True,
                help="Share of days the money was in the stock and not in cash.")

equity_tab, signal_tab, fall_tab, score_tab, trade_tab = st.tabs(
    ["Equity curve", "Signals", "Falls", "All scores", "Trades"])

values = pd.DataFrame({label: out["values"], "Buy and hold": out["hold_values"]})

with equity_tab:
    st.write("What your money would have been worth on each day.")
    show(lines(values, [RULE, HOLD], "Portfolio value", ",.0f"), 400)

with signal_tab:
    st.write("A buy while already holding, or a sell while in cash, does nothing.")
    if label == SMA:
        fast, slow = sma_lines(data["Close"], settings["short"], settings["long"])
        price_chart(data["Close"], signals, {f"{settings['short']}-day average": fast,
                                             f"{settings['long']}-day average": slow})
    else:
        price_chart(data["Close"], signals)
        rsi_chart(rsi_parts(data["Close"], settings["period"])[-1], signals,
                  settings["oversold"], settings["overbought"])

with fall_tab:
    st.write("How far below its own best value each one was. Lower means a bigger fall.")
    show(lines((values / values.cummax() - 1) * 100, [RULE, HOLD], "Below the high, %"), 340)

with score_tab:
    table = {}
    for scores in (row, hold_row):
        column = {}
        for key, value in scores.items():
            if key == "Strategy":
                continue
            if key == "Trades":
                column[key] = str(value)
            elif key == "Win rate %":
                # With no finished trades there is no win rate to show.
                column[key] = f"{value:.1f}" if scores["Trades"] else "n/a"
            else:
                column[key] = f"{value:.2f}"
        table[scores["Strategy"]] = column
    st.table(pd.DataFrame(table))
    st.caption("Sharpe ratio is return compared with how bumpy the ride was. Higher is better. "
               "Trades counts finished buy-then-sell pairs, so buy and hold has none.")

with trade_tab:
    if trades.empty:
        st.write("No trades in this period.")
    else:
        st.dataframe(trades, hide_index=True, column_config={
            "Bought": st.column_config.DateColumn(format="YYYY-MM-DD"),
            "Sold": st.column_config.DateColumn(format="YYYY-MM-DD"),
            "Buy price": st.column_config.NumberColumn(format="%.2f"),
            "Sell price": st.column_config.NumberColumn(format="%.2f"),
            "Result %": st.column_config.NumberColumn(format="%+.2f"),
        })
    daily = values.assign(Close=data["Close"], Signal=signals).rename_axis("Date")
    st.download_button("Download every day as CSV", daily.to_csv(),
                       file_name=f"{ticker}_backtest.csv", mime="text/csv", on_click="ignore",
                       icon=":material/download:")

st.info("Want to send this to someone? Copy the address in your browser. It holds your settings.")
