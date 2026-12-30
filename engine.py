import pandas as pd

def run_backtest(data,signals, starting_capital=10000):
    capital = starting_capital
    position = 0 #Number of shares held
    portfolio_values = []

    for i in range(len(data)):
        price = data["Close"].iloc[i]
        signal = signals.iloc[i]

        if signal == 1 and position == 0 : #buy
            position = capital / price
            capital = 0

        elif signal == -1 and position > 0 : #sell
            capital = position*price
            position = 0
        
        # total value = cash + value of shareholders
        portfolio_value = capital + (position * price)
        portfolio_values.append(portfolio_value)

    return pd.DataFrame({"Portfolio Value": portfolio_values}, index=data.index)
