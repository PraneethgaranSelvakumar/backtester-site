import pandas as pd
import streamlit as st

from config import TICKER, START_DATE, END_DATE, STARTING_CAPITAL
from site_utils import backtest, load_data
from strategies.rsi import RSIStrategy
from strategies.sma import SMAStrategy
from ui import HOLD, RULE, BUY, lines, show

st.html(
    '<div class="hero"><div class="kicker">A STUDENT BACKTESTING LAB</div>'
    "<h1>Can a simple rule beat <mark>doing nothing</mark>?</h1>"
    "<p>Two trading rules get the same money and the same ten years of prices. "
    "A third player buys on day one and then does nothing at all.</p></div>"
)

# ------------------------------------------------------------- guess first
with st.container(border=True, key="card_guess"):
    st.subheader("Guess before you look")
    st.write(f"{STARTING_CAPITAL:,} goes into {TICKER} (the S&P 500) from {START_DATE[:4]} "
             f"to {END_DATE[:4]}. Who ends up with the most?")
    guess = st.segmented_control(
        "Your guess", ["SMA crossover", "RSI", "Doing nothing"], key="guess")

    if guess:
        try:
            data = load_data(TICKER, START_DATE, END_DATE)
        except ValueError as error:
            st.error(str(error))
        else:
            sma = backtest(data, SMAStrategy(), "SMA crossover", STARTING_CAPITAL)
            rsi = backtest(data, RSIStrategy(), "RSI", STARTING_CAPITAL)
            race = pd.DataFrame({
                "SMA crossover": sma["values"],
                "RSI": rsi["values"],
                "Doing nothing": sma["hold_values"],
            })
            final = race.iloc[-1]
            winner = final.idxmax()
            if guess == winner:
                st.success(f"You got it. {winner} won.")
            else:
                st.warning(f"Not this time. {winner} won.")
            for column, name in zip(st.columns(3), race.columns):
                column.metric(name, f"{final[name]:,.0f}",
                              f"{(final[name] / STARTING_CAPITAL - 1) * 100:+.2f}%", border=True)
            show(lines(race, [RULE, BUY, HOLD], "Portfolio value", ",.0f"), 340)
            st.caption("No fees or taxes are counted, and this is one stock over one period.")

# ------------------------------------------------------------- where next
st.header("Where to next")
learn, try_it = st.columns(2)
with learn.container(border=True, key="card_learn", height="stretch"):
    st.subheader("1. Learn the rules")
    st.write("What each rule does, the formula, a worked example with real prices, "
             "and sliders so you can see the signals move.")
    st.page_link("views/1_Learn_strategies.py", label="Learn the strategies",
                 icon=":material/arrow_forward:")
with try_it.container(border=True, key="card_try", height="stretch"):
    st.subheader("2. Run your own")
    st.write("Pick any stock, dates and settings. Get the scores, the trade list "
             "and a link you can send to a friend.")
    st.page_link("views/2_Try_it.py", label="Try it on a stock", icon=":material/arrow_forward:")
