"""Market data fetcher using Requests with automatic demo fallback."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np
import pandas as pd
import requests

YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"

POPULAR_TICKERS: dict[str, str] = {
    "AAPL": "Apple Inc.",
    "MSFT": "Microsoft Corp.",
    "GOOGL": "Alphabet Inc.",
    "AMZN": "Amazon.com Inc.",
    "TSLA": "Tesla Inc.",
    "NVDA": "NVIDIA Corp.",
    "RELIANCE.NS": "Reliance Industries (NSE)",
    "TCS.NS": "Tata Consultancy Services (NSE)",
}

RANGE_TO_INTERVAL: dict[str, str] = {
    "5d": "15m",
    "1mo": "1h",
    "3mo": "1d",
    "6mo": "1d",
    "1y": "1d",
}


@dataclass
class StockDataResult:
    """Container for fetched OHLCV dataframe and metadata."""

    symbol: str
    df: pd.DataFrame
    meta: dict[str, Any]
    is_live: bool
    source_note: str


def _parse_yahoo_payload(symbol: str, payload: dict[str, Any]) -> StockDataResult:
    chart = payload.get("chart") or {}
    results = chart.get("result") or []
    if not results:
        raise ValueError(f"No chart result returned for {symbol}")

    result = results[0]
    meta = result.get("meta") or {}
    timestamps = result.get("timestamp") or []
    quote = (result.get("indicators") or {}).get("quote", [{}])[0]

    if not timestamps or not quote:
        raise ValueError(f"Incomplete time-series data for {symbol}")

    df = pd.DataFrame(
        {
            "Timestamp": pd.to_datetime(timestamps, unit="s", utc=True).tz_convert(None),
            "Open": quote.get("open"),
            "High": quote.get("high"),
            "Low": quote.get("low"),
            "Close": quote.get("close"),
            "Volume": quote.get("volume"),
        }
    )
    df = df.dropna(subset=["Open", "High", "Low", "Close"]).reset_index(drop=True)
    df["Volume"] = df["Volume"].fillna(0).astype(float)

    if df.empty:
        raise ValueError(f"Empty OHLCV rows for {symbol}")

    return StockDataResult(
        symbol=symbol.upper(),
        df=df,
        meta={
            "currency": meta.get("currency", "USD"),
            "exchange": meta.get("exchangeName", "Market"),
            "short_name": meta.get("shortName", POPULAR_TICKERS.get(symbol.upper(), symbol.upper())),
            "previous_close": float(meta.get("chartPreviousClose", df["Close"].iloc[0])),
        },
        is_live=True,
        source_note="Live data fetched from Yahoo Finance API",
    )


def generate_demo_stock_data(symbol: str, range_str: str = "3mo") -> StockDataResult:
    """Generate realistic deterministic OHLCV data when offline or rate-limited."""
    points_map = {"5d": 80, "1mo": 120, "3mo": 66, "6mo": 130, "1y": 252}
    n_points = points_map.get(range_str, 66)
    seed = sum(ord(ch) for ch in symbol.upper())
    rng = np.random.default_rng(seed)

    base_price = 120.0 + (seed % 250)
    returns = rng.normal(loc=0.0008, scale=0.018, size=n_points)
    closes = base_price * np.cumprod(1 + returns)

    step = timedelta(hours=1 if range_str in {"5d", "1mo"} else 24)
    end_dt = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0, tzinfo=None)
    timestamps = [end_dt - step * (n_points - 1 - i) for i in range(n_points)]

    opens = np.concatenate([[base_price], closes[:-1]])
    spread = np.abs(rng.normal(loc=0.008, scale=0.004, size=n_points)) * closes
    highs = np.maximum(opens, closes) + spread
    lows = np.minimum(opens, closes) - spread
    volumes = rng.integers(low=800_000, high=6_500_000, size=n_points).astype(float)

    df = pd.DataFrame(
        {
            "Timestamp": pd.to_datetime(timestamps),
            "Open": np.round(opens, 2),
            "High": np.round(highs, 2),
            "Low": np.round(lows, 2),
            "Close": np.round(closes, 2),
            "Volume": volumes,
        }
    )

    currency = "INR" if symbol.upper().endswith((".NS", ".BO")) else "USD"
    return StockDataResult(
        symbol=symbol.upper(),
        df=df,
        meta={
            "currency": currency,
            "exchange": "Simulated Demo",
            "short_name": POPULAR_TICKERS.get(symbol.upper(), symbol.upper()),
            "previous_close": float(df["Close"].iloc[-2]) if len(df) > 1 else float(df["Close"].iloc[0]),
        },
        is_live=False,
        source_note="Offline/rate-limit fallback: displaying realistic simulated market data",
    )


def fetch_stock_data(
    symbol: str,
    range_str: str = "3mo",
    timeout: int = 8,
    allow_demo_fallback: bool = True,
) -> StockDataResult:
    """Fetch live OHLCV stock data via Requests, falling back cleanly if unreachable."""
    clean_symbol = symbol.strip().upper() or "AAPL"
    interval = RANGE_TO_INTERVAL.get(range_str, "1d")
    url = YAHOO_CHART_URL.format(symbol=clean_symbol)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StockDashboard/1.0",
        "Accept": "application/json",
    }

    try:
        response = requests.get(
            url,
            params={"range": range_str, "interval": interval},
            headers=headers,
            timeout=timeout,
        )
        response.raise_for_status()
        return _parse_yahoo_payload(clean_symbol, response.json())
    except Exception as exc:
        if not allow_demo_fallback:
            raise RuntimeError(f"Failed to fetch stock data for {clean_symbol}: {exc}") from exc
        return generate_demo_stock_data(clean_symbol, range_str=range_str)
