import yfinance as yf
import pandas as pd

def get_data_and_signal(ticker="RELIANCE.NS", fast_window=5, slow_window=15, interval="5m", period="5d"):
    # 1. Download stock price data from Yahoo Finance
    df = yf.download(ticker, interval=interval, period=period, progress=False)

    # If download failed or not enough data, do nothing
    if df.empty or len(df) < slow_window + 2:
        return "HOLD", df

    # Fix column format if yfinance returns nested columns
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    # 2. Calculate the two Moving Averages
    df["SMA_Fast"] = df["Close"].rolling(window=fast_window).mean()
    df["SMA_Slow"] = df["Close"].rolling(window=slow_window).mean()

    # 3. Look at the last two candles to detect a crossover
    yesterday = df.iloc[-2]  # Previous candle
    today = df.iloc[-1]      # Latest candle

    # Fast line was BELOW slow line, and now it is ABOVE -> BUY
    if yesterday["SMA_Fast"] <= yesterday["SMA_Slow"] and today["SMA_Fast"] > today["SMA_Slow"]:
        return "BUY", df

    # Fast line was ABOVE slow line, and now it is BELOW -> SELL
    elif yesterday["SMA_Fast"] >= yesterday["SMA_Slow"] and today["SMA_Fast"] < today["SMA_Slow"]:
        return "SELL", df

    #No crossover happened ->hold(do nothing)
    else:
        return "HOLD", df