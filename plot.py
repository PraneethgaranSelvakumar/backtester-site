import os
from matplotlib.figure import Figure

# Figure() is used instead of pyplot because Streamlit runs pages in threads,
# and pyplot is not safe there.


def plot_equity_curve(results, hold, label, ticker, folder="results", return_fig=False):
    """Strategy portfolio value vs buy-and-hold, over time.

    Saves a PNG and returns its path. With return_fig=True it saves nothing
    and returns the matplotlib figure.
    """
    fig = Figure(figsize=(12, 6))
    ax = fig.subplots()
    ax.plot(results.index, results["Portfolio Value"], label=label)
    ax.plot(hold.index, hold["Portfolio Value"], label="Buy and hold", linestyle="--")
    ax.set_title(f"{ticker}: {label} vs Buy and Hold")
    ax.set_xlabel("Date")
    ax.set_ylabel("Portfolio value")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()

    if return_fig:
        return fig
    return _save(fig, folder, f"{ticker}_{label}_equity.png")


def plot_signals(data, signals, label, ticker, folder="results", return_fig=False):
    """Price chart with buy and sell markers. return_fig works as above."""
    fig = Figure(figsize=(12, 6))
    ax = fig.subplots()
    ax.plot(data.index, data["Close"], label="Close price", color="grey", linewidth=1)
    add_markers(ax, data.index, data["Close"], signals)
    ax.set_title(f"{ticker}: {label} buy and sell signals")
    ax.set_xlabel("Date")
    ax.set_ylabel("Price")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()

    if return_fig:
        return fig
    return _save(fig, folder, f"{ticker}_{label}_signals.png")


def add_markers(ax, dates, values, signals):
    """Draws a triangle on `values` wherever there is a buy or sell signal."""
    buys = signals == 1
    sells = signals == -1
    ax.scatter(dates[buys], values[buys], marker="^", color="green", s=80, label="Buy", zorder=3)
    ax.scatter(dates[sells], values[sells], marker="v", color="red", s=80, label="Sell", zorder=3)


def _save(fig, folder, filename):
    os.makedirs(folder, exist_ok=True)
    path = f"{folder}/{filename}"
    fig.savefig(path, dpi=150)
    return path
