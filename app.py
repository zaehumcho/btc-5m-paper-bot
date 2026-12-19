
import streamlit as st
import requests
import pandas as pd
import numpy as np
import time
import math

st.set_page_config(
    page_title="BTC 5-Min Trader",
    page_icon="₿",
    layout="centered"
)

st.title("₿ BTC 5-Min Trader")
st.caption("Live market analysis • Paper trading only")

if "trades" not in st.session_state:
    st.session_state.trades = []

if "balance" not in st.session_state:
    st.session_state.balance = 100.0

if "last_market" not in st.session_state:
    st.session_state.last_market = None

@st.cache_data(ttl=10)
def get_btc():
    url = "https://api.binance.com/api/v3/klines"
    response = requests.get(
        url,
        params={
            "symbol": "BTCUSDT",
            "interval": "1m",
            "limit": 60
        },
        timeout=10
    )
    response.raise_for_status()
    data = response.json()

    df = pd.DataFrame(data, columns=[
        "time", "open", "high", "low", "close",
        "volume", "end", "quote", "trades",
        "buy", "buy_quote", "ignore"
    ])

    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col])

    return df

def analyze(df):
    close = df["close"]

    ema9 = close.ewm(span=9).mean()
    ema21 = close.ewm(span=21).mean()

    change = close.diff()
    gains = change.clip(lower=0)
    losses = -change.clip(upper=0)

    avg_gain = gains.ewm(
        alpha=1/14, adjust=False
    ).mean()

    avg_loss = losses.ewm(
        alpha=1/14, adjust=False
    ).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))

    momentum = close.iloc[-1] / close.iloc[-4] - 1

    score = 0

    if ema9.iloc[-1] > ema21.iloc[-1]:
        score += 1

    if rsi.iloc[-1] > 55:
        score += 1

    if momentum > 0:
        score += 1

    if ema9.iloc[-1] < ema21.iloc[-1]:
        score -= 1

    if rsi.iloc[-1] < 45:
        score -= 1

    if momentum < 0:
        score -= 1

    if score >= 3:
        signal = "UP"
    elif score <= -3:
        signal = "DOWN"
    else:
        signal = "NO TRADE"

    return signal, float(rsi.iloc[-1]), float(momentum)

st.sidebar.header("Paper trading settings")

stake = st.sidebar.number_input(
    "Simulated stake ($)",
    min_value=1.0,
    max_value=20.0,
    value=5.0
)

threshold = st.sidebar.slider(
    "Signal threshold",
    1, 3, 3
)

if st.button("Refresh BTC analysis", use_container_width=True):
    st.cache_data.clear()

try:
    df = get_btc()
    price = float(df["close"].iloc[-1])
    signal, rsi, momentum = analyze(df)

    st.metric(
        "BTC / USDT",
        f"${price:,.2f}"
    )

    st.metric("RSI", f"{rsi:.1f}")
    st.metric("1-minute momentum", f"{momentum*100:.3f}%")

    if signal == "UP":
        st.success("🟢 UP SIGNAL")
    elif signal == "DOWN":
        st.error("🔴 DOWN SIGNAL")
    else:
        st.warning("🟡 NO TRADE")

    st.subheader("BTC price chart")
    st.line_chart(df.set_index("time")["close"])

    st.subheader("Paper trading")

    st.metric(
        "Simulated balance",
        f"${st.session_state.balance:.2f}"
    )

    st.caption(
        "Signals are technical indicators, not validated probabilities."
    )

    st.info(
        "This version does not execute Polymarket trades "
        "or determine the official market settlement price."
    )

    st.subheader("Recent signals")

    if st.button("Record current signal"):
        now = pd.Timestamp.now(tz="UTC").isoformat()

        st.session_state.trades.append({
            "Time": now,
            "Signal": signal,
            "BTC Price": price,
            "RSI": round(rsi, 2)
        })

    if st.session_state.trades:
        st.dataframe(
            pd.DataFrame(st.session_state.trades),
            use_container_width=True
        )

except Exception as e:
    st.error(f"Market data unavailable: {e}")

st.caption(
    "Paper trading only. No real orders. "
    "Signals are not guaranteed to be profitable."
)
