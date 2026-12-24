import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from strategy import get_data_and_signal

st.set_page_config(page_title="NSE Algo Trading Bot", layout="wide")
st.title("ALGORITHMIC TRADE|NSE| Moving Average Crossover Bot|")
st.set_page_config(page_title="NSE Algo Trading Bot", layout="wide")
st.caption("Developed by:- AYUSH KUMAR DUBEY.")
# Sidebar controls
st.sidebar.header("Bot Settings")
ticker = st.sidebar.selectbox("Choose NSE Stock", ["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS"])
chart_type = st.sidebar.radio("Chart Style", ["Candlestick", "Plain Line"])
fast_sma = st.sidebar.slider("Fast SMA Window", min_value=3, max_value=20, value=5)
slow_sma = st.sidebar.slider("Slow SMA Window", min_value=10, max_value=50, value=15)
qty = st.sidebar.number_input("Shares per Trade", min_value=1, max_value=100, value=10)

# Fetch data
signal, df = get_data_and_signal(ticker=ticker, fast_window=fast_sma, slow_window=slow_sma)
df = df.copy()
df["Time_Label"] = df.index.strftime("%d %b %H:%M")

# Detect crossovers
df["Prev_Fast"] = df["SMA_Fast"].shift(1)
df["Prev_Slow"] = df["SMA_Slow"].shift(1)

buys = df[(df["Prev_Fast"] <= df["Prev_Slow"]) & (df["SMA_Fast"] > df["SMA_Slow"])]
sells = df[(df["Prev_Fast"] >= df["Prev_Slow"]) & (df["SMA_Fast"] < df["SMA_Slow"])]

# Calculate simulated profits
trades = []
buy_price = None
buy_time = None

for _, row in df.iterrows():
    if pd.isna(row["Prev_Fast"]) or pd.isna(row["Prev_Slow"]):
        continue

    is_buy = row["Prev_Fast"] <= row["Prev_Slow"] and row["SMA_Fast"] > row["SMA_Slow"]
    is_sell = row["Prev_Fast"] >= row["Prev_Slow"] and row["SMA_Fast"] < row["SMA_Slow"]

    if is_buy and buy_price is None:
        buy_price = float(row["Close"])
        buy_time = row["Time_Label"]
    elif is_sell and buy_price is not None:
        sell_price = float(row["Close"])
        profit = (sell_price - buy_price) * qty
        trades.append({
            "Buy Time": buy_time,
            "Buy Price (₹)": round(buy_price, 2),
            "Sell Time": row["Time_Label"],
            "Sell Price (₹)": round(sell_price, 2),
            "Profit / Loss (₹)": round(profit, 2)
        })
        buy_price = None

trades_df = pd.DataFrame(trades)
total_profit = trades_df["Profit / Loss (₹)"].sum() if not trades_df.empty else 0.0
winning_trades = len(trades_df[trades_df["Profit / Loss (₹)"] > 0]) if not trades_df.empty else 0
win_rate = (winning_trades / len(trades_df) * 100) if not trades_df.empty else 0.0

# Top KPI Cards
col1, col2, col3, col4 = st.columns(4)
col1.metric("Latest Price", f"₹{float(df['Close'].iloc[-1]):,.2f}")
col2.metric("Current Signal", signal)
col3.metric("Total Profit / Loss", f"₹{total_profit:,.2f}")
col4.metric("Win Rate", f"{win_rate:.1f}% ({winning_trades}/{len(trades_df)})")

# --- CHART (SWITCHES BETWEEN CANDLESTICK AND PLAIN LINE) ---
fig = go.Figure()

if chart_type == "Candlestick":
    fig.add_trace(go.Candlestick(
        x=df["Time_Label"],
        open=df["Open"],
        high=df["High"],
        low=df["Low"],
        close=df["Close"],
        name="Candles",
        increasing_line_color="#26a69a",
        decreasing_line_color="#ef5350"
    ))
    buy_y = buys["Low"] * 0.999
    sell_y = sells["High"] * 1.001
else:
    fig.add_trace(go.Scatter(
        x=df["Time_Label"],
        y=df["Close"],
        mode="lines",
        name="Stock Price",
        line=dict(color="#607d8b", width=2)
    ))
    buy_y = buys["Close"]
    sell_y = sells["Close"]

# Moving Average Lines
fig.add_trace(go.Scatter(
    x=df["Time_Label"], y=df["SMA_Fast"],
    mode="lines", name=f"Fast SMA ({fast_sma})",
    line=dict(color="#2962ff", width=1.8)
))
fig.add_trace(go.Scatter(
    x=df["Time_Label"], y=df["SMA_Slow"],
    mode="lines", name=f"Slow SMA ({slow_sma})",
    line=dict(color="#ff9800", width=1.8)
))

# BUY & SELL Signals
fig.add_trace(go.Scatter(
    x=buys["Time_Label"], y=buy_y,
    mode="markers", name="BUY Signal",
    marker=dict(symbol="triangle-up", size=13, color="#00c853", line=dict(width=1, color="black"))
))
fig.add_trace(go.Scatter(
    x=sells["Time_Label"], y=sell_y,
    mode="markers", name="SELL Signal",
    marker=dict(symbol="triangle-down", size=13, color="#d50000", line=dict(width=1, color="black"))
))

fig.update_layout(
    title=f"{ticker} - {chart_type} Chart & Crossover Signals",
    xaxis_title="Market Time (IST)",
    yaxis_title="Price (₹)",
    height=560,
    xaxis_rangeslider_visible=False,
    xaxis=dict(type="category", nticks=10),
    hovermode="x unified",
    margin=dict(l=20, r=20, t=50, b=20)
)

st.plotly_chart(fig, use_container_width=True)

# Trade History Table
st.subheader("Completed Trades & Profit Breakdown")
if not trades_df.empty:
    st.dataframe(trades_df, use_container_width=True)
else:
    st.info("No completed Buy → Sell pairs found for these SMA settings. Try adjusting the sliders on the left.")