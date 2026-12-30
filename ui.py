"""The look of the website: styling, the footer and the interactive charts."""
import altair as alt
import pandas as pd
import streamlit as st

INK = "#17203A"
RULE = "#2438E8"      # the strategy
HOLD = "#C2500A"      # buy and hold
BUY = "#0B7A4B"
SELL = "#B42318"
FADED = "#7A8099"

CSS = """
<style>
.stApp {
  background-image: linear-gradient(#17203a0a 1px, transparent 1px),
                    linear-gradient(90deg, #17203a0a 1px, transparent 1px);
  background-size: 28px 28px;
}
.block-container { max-width: 1100px; }
.hero { padding: 1.5rem 0 .5rem; }
.hero .kicker { font-family: 'JetBrains Mono', monospace; color: #2438E8; font-weight: 600; }
.hero h1 { font-size: clamp(2.3rem, 6vw, 4.4rem); line-height: 1.05; margin: .4rem 0 1rem; }
.hero mark { background: linear-gradient(transparent 62%, #FFD84D 62%); color: inherit; }
.hero p { font-size: 1.2rem; max-width: 40rem; }
[data-testid="stMetric"], [class*="st-key-card"] { background: #FFFFFF; }
[class*="st-key-card"] { box-shadow: 5px 5px 0 #17203A; border: 2px solid #17203A; }
.foot { margin-top: 3rem; border-top: 2px solid #17203A; padding-top: .8rem;
        font-size: .9rem; color: #4A516B; }
</style>
"""


def apply_style():
    st.html(CSS)


def footer():
    st.html(
        '<div class="foot">Made for learning, not financial advice. '
        "Prices come from Yahoo Finance. Past results don't tell you what happens next.</div>"
    )


def _finish(chart, height):
    return (chart.properties(height=height)
            .configure(background="#FFFFFF", padding=14)
            .configure_axis(labelColor=INK, titleColor=INK, gridColor="#ECE8DC")
            .configure_legend(labelColor=INK, orient="top", title=None)
            .configure_axisY(minExtent=44)
            .configure_view(stroke=None))


def lines(frame, colors, y_title, fmt=",.2f"):
    """One line per column of `frame`, with a hover readout. Returns an unfinished chart."""
    wide = frame.rename_axis("Date").reset_index()
    names = list(frame.columns)
    long = wide.melt("Date", var_name="Series", value_name="Value")
    hover = alt.selection_point(fields=["Date"], nearest=True, on="pointerover",
                                empty=False, clear="pointerout")
    # Always show the year: years alone for long ranges, month and year for short ones.
    date_format = "%Y" if (frame.index[-1] - frame.index[0]).days > 1500 else "%b %Y"
    line = alt.Chart(long).mark_line(strokeWidth=1.8).encode(
        x=alt.X("Date:T", title=None,
                axis=alt.Axis(format=date_format, tickCount=6, labelOverlap=True)),
        y=alt.Y("Value:Q", title=y_title, scale=alt.Scale(zero=False)),
        color=alt.Color("Series:N", scale=alt.Scale(domain=names, range=colors)),
    )
    ruler = alt.Chart(wide).mark_rule(color=FADED).encode(
        x="Date:T",
        opacity=alt.condition(hover, alt.value(0.7), alt.value(0)),
        tooltip=[alt.Tooltip("Date:T", format="%d %b %Y")]
        + [alt.Tooltip(f"{name}:Q", format=fmt) for name in names],
    ).add_params(hover)
    return alt.layer(line, ruler)


def markers(values, signals):
    """Triangles on `values` where there is a buy (up) or sell (down) signal."""
    points = pd.DataFrame({"Date": values.index, "Value": values.values,
                           "Signal": signals.reindex(values.index).values})
    points = points[points["Signal"] != 0]
    points = points.assign(Action=points["Signal"].map({1: "Buy", -1: "Sell"}))
    return alt.Chart(points).mark_point(filled=True, size=90, opacity=1).encode(
        x="Date:T",
        y="Value:Q",
        shape=alt.Shape("Action:N", legend=None,
                        scale=alt.Scale(domain=["Buy", "Sell"], range=["triangle-up", "triangle-down"])),
        fill=alt.condition(alt.datum.Action == "Buy", alt.value(BUY), alt.value(SELL)),
        tooltip=["Action:N", alt.Tooltip("Date:T", format="%d %b %Y"),
                 alt.Tooltip("Value:Q", format=",.2f")],
    )


def show(chart, height=360):
    st.altair_chart(_finish(chart, height), width="stretch", theme=None)


def price_chart(close, signals, extra=None):
    """Close price, any extra lines (the averages) and the buy/sell triangles."""
    frame = pd.DataFrame({"Close": close})
    colors = [FADED]
    for (name, series), color in zip((extra or {}).items(), [RULE, HOLD]):
        frame[name] = series
        colors.append(color)
    show(alt.layer(lines(frame, colors, "Price"), markers(close, signals)))
    st.caption("▲ green is a buy signal. ▼ red is a sell signal. Hover to read any day.")


def rsi_chart(rsi, signals, oversold, overbought):
    levels = alt.Chart(pd.DataFrame({"y": [oversold, overbought]})).mark_rule(
        strokeDash=[6, 4], color=INK).encode(y="y:Q")
    rsi = rsi.dropna()
    show(alt.layer(lines(rsi.to_frame("RSI"), [RULE], "RSI"), levels, markers(rsi, signals)), 240)
