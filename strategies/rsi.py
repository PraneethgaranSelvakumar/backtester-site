import pandas as pd
from strategies.base import Strategy
from config import RSI_OVERBOUGHT, RSI_OVERSOLD, RSI_PERIOD

class RSIStrategy(Strategy):

    def __init__(self,period=RSI_PERIOD, oversold=RSI_OVERSOLD, overbought=RSI_OVERBOUGHT):
        self.period = period
        self.oversold = oversold
        self.overbought = overbought

    def generate_signals(self, data):
        close = data["Close"]

        delta = close.diff()

        gains = delta.clip(lower=0)
        losses = -delta.clip(upper=0)

        avg_gain = gains.rolling(window=self.period).mean()
        avg_loss = losses.rolling(window=self.period).mean()

        rs = avg_gain / avg_loss
        rsi = 100 - (100/(1+rs))

        signals = pd.Series(0, index=data.index)

        signals[(rsi < self.oversold)&(rsi.shift(1) >= self.oversold)] = 1
        signals[(rsi > self.overbought)&(rsi.shift(1) <= self.overbought)] = -1

        return signals