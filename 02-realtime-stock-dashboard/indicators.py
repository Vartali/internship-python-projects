"""Financial indicator calculations built with Pandas."""

from __future__ import annotations

from typing import Any

import pandas as pd


def add_financial_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of the OHLCV dataframe enriched with technical indicators."""
    enriched = df.copy()
    close = enriched["Close"].astype(float)

    enriched["SMA_20"] = close.rolling(window=20, min_periods=1).mean()
    enriched["SMA_50"] = close.rolling(window=50, min_periods=1).mean()

    rolling_std_20 = close.rolling(window=20, min_periods=1).std().fillna(0.0)
    enriched["BB_Upper"] = enriched["SMA_20"] + 2.0 * rolling_std_20
    enriched["BB_Lower"] = enriched["SMA_20"] - 2.0 * rolling_std_20

    enriched["EMA_12"] = close.ewm(span=12, adjust=False).mean()
    enriched["EMA_26"] = close.ewm(span=26, adjust=False).mean()
    enriched["MACD"] = enriched["EMA_12"] - enriched["EMA_26"]
    enriched["MACD_Signal"] = enriched["MACD"].ewm(span=9, adjust=False).mean()

    delta = close.diff().fillna(0.0)
    gains = delta.clip(lower=0.0)
    losses = (-delta).clip(lower=0.0)
    avg_gain = gains.ewm(alpha=1 / 14, min_periods=1, adjust=False).mean()
    avg_loss = losses.ewm(alpha=1 / 14, min_periods=1, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, float("nan"))
    enriched["RSI_14"] = (100.0 - (100.0 / (1.0 + rs))).fillna(50.0)

    enriched["Daily_Return_Pct"] = close.pct_change().fillna(0.0) * 100.0
    return enriched


def compute_summary_metrics(df: pd.DataFrame) -> dict[str, Any]:
    """Compute headline KPI values from an indicator-enriched dataframe."""
    if df.empty:
        return {
            "latest_price": 0.0,
            "price_change": 0.0,
            "pct_change": 0.0,
            "period_high": 0.0,
            "period_low": 0.0,
            "avg_volume": 0.0,
            "latest_rsi": 50.0,
            "trend_signal": "Neutral",
        }

    latest_price = float(df["Close"].iloc[-1])
    prev_price = float(df["Close"].iloc[-2]) if len(df) > 1 else latest_price
    price_change = latest_price - prev_price
    pct_change = (price_change / prev_price * 100.0) if prev_price else 0.0

    latest_rsi = float(df["RSI_14"].iloc[-1]) if "RSI_14" in df.columns else 50.0
    if latest_rsi >= 70:
        trend_signal = "Overbought"
    elif latest_rsi <= 30:
        trend_signal = "Oversold"
    elif "SMA_20" in df.columns and latest_price > float(df["SMA_20"].iloc[-1]):
        trend_signal = "Bullish"
    else:
        trend_signal = "Bearish"

    return {
        "latest_price": round(latest_price, 2),
        "price_change": round(price_change, 2),
        "pct_change": round(pct_change, 2),
        "period_high": round(float(df["High"].max()), 2),
        "period_low": round(float(df["Low"].min()), 2),
        "avg_volume": float(df["Volume"].mean()),
        "latest_rsi": round(latest_rsi, 2),
        "trend_signal": trend_signal,
    }
