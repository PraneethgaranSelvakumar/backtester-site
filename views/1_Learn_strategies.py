import inspect

import pandas as pd
import streamlit as st

from config import (TICKER, START_DATE, END_DATE, SMA_SHORT, SMA_LONG,
                    RSI_PERIOD, RSI_OVERSOLD, RSI_OVERBOUGHT)
from site_utils import load_data, sma_lines, rsi_parts
from strategies.rsi import RSIStrategy
from strategies.sma import SMAStrategy
from ui import price_chart, rsi_chart

# The charts show a shorter slice so the markers are easy to see.
CHART_START, CHART_END = "2020-01-01", "2022-12-31"

st.title("Learn the strategies")
st.write(
    "Two rules: SMA crossover and RSI. Both are long only. "
    "That means all your money is either in the stock or sitting in cash. Pick a tab."
)

data = None
try:
    data = load_data(TICKER, START_DATE, END_DATE)
except ValueError as error:
    st.warning(f"The examples and charts need price data, and it did not load. {error}")


def first_buy(signals):
    """Date of the first buy inside the charted years."""
    buys = signals.loc[CHART_START:CHART_END]
    return buys[buys == 1].index[0]


sma_tab, rsi_tab, limits_tab = st.tabs(["1. SMA crossover", "2. RSI", "3. Limitations"])

# ---------------------------------------------------------------- SMA
with sma_tab:
    st.header("SMA crossover")

    st.subheader("What it is")
    st.write(
        "SMA means simple moving average. It is the average closing price of the last N days. "
        f"You use two of them. The {SMA_SHORT}-day one follows the price closely. "
        f"The {SMA_LONG}-day one moves slowly. "
        "When the fast one is on top, recent prices are higher than older ones, so the trend is up."
    )

    st.subheader("Buy and sell rule")
    st.markdown(
        f"- **Buy** when the {SMA_SHORT}-day average goes above the {SMA_LONG}-day average.\n"
        f"- **Sell** when it stops being above it."
    )

    st.subheader("Formula")
    st.latex(r"SMA_N(t) = \frac{P_t + P_{t-1} + \dots + P_{t-N+1}}{N}")
    st.write("P is the closing price and t is today. This is the code from `strategies/sma.py`:")
    st.code(inspect.getsource(SMAStrategy.generate_signals), language="python")
    st.write(
        f"One detail. Before day {SMA_LONG} there is no long average, so the code counts it as "
        "\"not above\". If the short average is already on top the first day both exist, that counts as a buy."
    )

    if data is not None:
        close = data["Close"]
        signals = SMAStrategy().generate_signals(data)
        short_sma, long_sma = sma_lines(close, SMA_SHORT, SMA_LONG)

        st.subheader("Worked example")
        day = first_buy(signals)
        i = close.index.get_loc(day)
        st.write(f"Real {TICKER} prices. Here are the two averages around one buy signal:")
        st.table(pd.DataFrame(
            {
                "Close": [f"{close.iloc[j]:.2f}" for j in (i - 1, i)],
                f"{SMA_SHORT}-day average": [f"{short_sma.iloc[j]:.2f}" for j in (i - 1, i)],
                f"{SMA_LONG}-day average": [f"{long_sma.iloc[j]:.2f}" for j in (i - 1, i)],
                "Short above long?": ["yes" if short_sma.iloc[j] > long_sma.iloc[j] else "no" for j in (i - 1, i)],
            },
            index=[str(close.index[j].date()) for j in (i - 1, i)],
        ))
        total = close.iloc[i - SMA_SHORT + 1: i + 1].sum()
        st.write(
            f"The {SMA_SHORT}-day average on {day.date()} is the last {SMA_SHORT} closes added up "
            f"({total:,.2f}) divided by {SMA_SHORT}, which is {total / SMA_SHORT:.2f}. "
            "The answer flipped from no to yes, so the strategy buys."
        )

        st.subheader("Play with it")
        st.write("Move the sliders. Shorter averages react faster and give more signals.")
        left, right = st.columns(2)
        short = left.slider("Short average (days)", 5, 45, SMA_SHORT)
        long = right.slider("Long average (days)", 50, 200, SMA_LONG, step=5)
        view = slice(CHART_START, CHART_END)
        mine = SMAStrategy(short=short, long=long).generate_signals(data).loc[view]
        fast, slow = sma_lines(close, short, long)
        st.metric("Signals from 2020 to 2022", int((mine != 0).sum()), border=True)
        price_chart(close.loc[view], mine, {f"{short}-day average": fast.loc[view],
                                            f"{long}-day average": slow.loc[view]})

        st.subheader("Check yourself")
        answer = st.radio("The short average drops below the long average. What does the rule do?",
                          ["Buy", "Sell", "Nothing"], index=None, key="sma_quiz")
        if answer == "Sell":
            st.success("Right. The trend has turned down, so it goes to cash.")
        elif answer:
            st.error("Not quite. Look at the buy and sell rule again.")

    # ---------------------------------------------------------------- RSI

with rsi_tab:
    st.header("RSI")

    st.subheader("What it is")
    st.write(
        "RSI means relative strength index. It is a number from 0 to 100. "
        f"It compares how much the price went up with how much it went down over the last {RSI_PERIOD} days. "
        "A low number means it has mostly been falling. A high number means it has mostly been rising. "
        "The bet is that a big move one way will partly reverse."
    )

    st.subheader("Buy and sell rule")
    st.markdown(
        f"- **Buy** when the RSI drops below {RSI_OVERSOLD} (oversold).\n"
        f"- **Sell** when the RSI rises above {RSI_OVERBOUGHT} (overbought).\n"
        "- It only counts on the day the line is crossed. A buy while you already hold the stock does nothing. So does a sell while you are in cash. "
        "The chart shows every signal, so you will see several sells in a row."
    )

    st.subheader("Formula")
    st.latex(r"RS = \frac{\text{average gain over N days}}{\text{average loss over N days}}")
    st.latex(r"RSI = 100 - \frac{100}{1 + RS}")
    st.info(
        "The averages here are simple rolling averages. They are not Wilder's smoothing, "
        "which many charting sites use. So these RSI values can differ from the ones you see elsewhere."
    )
    st.write("This is the code from `strategies/rsi.py`:")
    st.code(inspect.getsource(RSIStrategy.generate_signals), language="python")

    if data is not None:
        close = data["Close"]
        signals = RSIStrategy().generate_signals(data)
        delta, gains, losses, avg_gain, avg_loss, rsi = rsi_parts(close, RSI_PERIOD)

        st.subheader("Worked example")
        day = first_buy(signals)
        i = close.index.get_loc(day)
        window = slice(i - RSI_PERIOD + 1, i + 1)
        st.write(f"Real {TICKER} prices. These are the {RSI_PERIOD} days up to the buy on {day.date()}:")
        st.dataframe(pd.DataFrame(
            {
                "Date": [str(d.date()) for d in close.index[window]],
                "Close": close.iloc[window].round(2).values,
                "Change": delta.iloc[window].round(2).values,
                "Gain": gains.iloc[window].round(2).values,
                "Loss": losses.iloc[window].abs().round(2).values,
            }
        ), hide_index=True, height=35 * (RSI_PERIOD + 1) + 3)  # tall enough for every row
        st.markdown(
            f"1. Average gain = {gains.iloc[window].sum():.2f} / {RSI_PERIOD} = {avg_gain.iloc[i]:.3f}\n"
            f"2. Average loss = {losses.iloc[window].sum():.2f} / {RSI_PERIOD} = {avg_loss.iloc[i]:.3f}\n"
            f"3. RS = {avg_gain.iloc[i]:.3f} / {avg_loss.iloc[i]:.3f} = {avg_gain.iloc[i] / avg_loss.iloc[i]:.3f}\n"
            f"4. RSI = 100 - 100 / (1 + {avg_gain.iloc[i] / avg_loss.iloc[i]:.3f}) = **{rsi.iloc[i]:.2f}**"
        )
        st.write(
            f"The day before, the RSI was {rsi.iloc[i - 1]:.2f}. Now it is {rsi.iloc[i]:.2f}. "
            f"It crossed below {RSI_OVERSOLD}, so the strategy buys."
        )

        st.subheader("Play with it")
        st.write("Move the levels. Stricter levels mean fewer signals.")
        left, right = st.columns(2)
        low = left.slider("Oversold (buy below)", 10, 45, RSI_OVERSOLD)
        high = right.slider("Overbought (sell above)", 55, 90, RSI_OVERBOUGHT)
        view = slice(CHART_START, CHART_END)
        mine = RSIStrategy(oversold=low, overbought=high).generate_signals(data).loc[view]
        st.metric("Signals from 2020 to 2022", int((mine != 0).sum()), border=True)
        price_chart(close.loc[view], mine)
        rsi_chart(rsi.loc[view], mine, low, high)

        st.subheader("Check yourself")
        answer = st.radio("The RSI falls from 35 to 25, with the usual 30 and 70 levels. What does the rule do?",
                          ["Buy", "Sell", "Nothing"], index=None, key="rsi_quiz")
        if answer == "Buy":
            st.success("Right. It crossed below 30, so it bets on a bounce.")
        elif answer:
            st.error("Not quite. Look at the buy and sell rule again.")

    # ---------------------------------------------------------------- Limitations

with limits_tab:
    st.header("Limitations")
    st.markdown(
        "- **Same-day execution.** The trade happens at the same closing price used to work out the signal. "
        "In real life you can't trade at a close that already happened, so this is a bit generous.\n"
        "- **No trading costs.** No fees, taxes or slippage.\n"
        "- **One period.** The examples use one stretch of time. Other years can look very different.\n"
        "- **No out-of-sample testing.** The settings were never checked on data kept aside for that. "
        "If you keep changing them until the result looks good, you are just fitting the past."
    )
    st.page_link("views/2_Try_it.py", label="Now try it on any stock", icon=":material/arrow_forward:")
