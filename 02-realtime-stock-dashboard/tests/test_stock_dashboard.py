"""Automated tests for the Real-Time Stock Market Dashboard modules."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from charts import (
    build_comparison_chart,
    build_macd_chart,
    build_price_and_volume_chart,
    build_rsi_chart,
)
from indicators import add_financial_indicators, compute_summary_metrics
from stock_api import fetch_stock_data, generate_demo_stock_data


def test_demo_fallback_when_network_fails() -> None:
    with patch("stock_api.requests.get", side_effect=OSError("offline")):
        result = fetch_stock_data("AAPL", range_str="3mo")

    assert result.symbol == "AAPL"
    assert result.is_live is False
    assert len(result.df) > 20
    assert {"Timestamp", "Open", "High", "Low", "Close", "Volume"}.issubset(result.df.columns)


def test_live_yahoo_payload_parsing() -> None:
    sample_payload = {
        "chart": {
            "result": [
                {
                    "meta": {
                        "currency": "USD",
                        "exchangeName": "NMS",
                        "shortName": "Apple Inc.",
                        "chartPreviousClose": 180.0,
                    },
                    "timestamp": [1710000000, 1710086400, 1710172800],
                    "indicators": {
                        "quote": [
                            {
                                "open": [180.0, 182.0, 184.0],
                                "high": [183.0, 185.0, 186.0],
                                "low": [179.5, 181.0, 183.0],
                                "close": [182.0, 184.5, 185.0],
                                "volume": [1000000, 1200000, 1100000],
                            }
                        ]
                    },
                }
            ]
        }
    }

    class DummyResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return sample_payload

    with patch("stock_api.requests.get", return_value=DummyResponse()):
        result = fetch_stock_data("AAPL", range_str="5d")

    assert result.is_live is True
    assert len(result.df) == 3
    assert result.meta["short_name"] == "Apple Inc."


def test_indicators_and_charts_build_cleanly() -> None:
    demo = generate_demo_stock_data("TSLA", range_str="6mo")
    enriched = add_financial_indicators(demo.df)
    kpis = compute_summary_metrics(enriched)

    for col in ("SMA_20", "SMA_50", "BB_Upper", "BB_Lower", "MACD", "MACD_Signal", "RSI_14"):
        assert col in enriched.columns

    assert 0.0 <= kpis["latest_rsi"] <= 100.0
    assert kpis["period_high"] >= kpis["period_low"]

    price_fig = build_price_and_volume_chart(enriched, "TSLA", show_sma=True, show_bollinger=True)
    rsi_fig = build_rsi_chart(enriched)
    macd_fig = build_macd_chart(enriched)
    comp_fig = build_comparison_chart({"TSLA": demo.df, "MSFT": generate_demo_stock_data("MSFT").df})

    assert len(price_fig.data) >= 5
    assert len(rsi_fig.data) == 1
    assert len(macd_fig.data) == 3
    assert len(comp_fig.data) == 2
