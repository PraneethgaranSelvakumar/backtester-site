import pandas as pd
from strategies.base import Strategy 
from config import SMA_SHORT,SMA_LONG

class SMAStrategy(Strategy):

    def __init__(self, short=SMA_SHORT, long=SMA_LONG):
        self.short = short
        self.long = long
    
    def generate_signals(self, data):
        close = data["Close"]

        short_sma = close.rolling(window=self.short).mean()
        long_sma = close.rolling(window=self.long).mean()

        position = (short_sma > long_sma).astype(int)

        change = position.diff()

        signals = pd.Series(0, index=data.index)
        signals[change == 1] = 1
        signals[change == -1] = -1

        return signals
