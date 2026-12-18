"""Streamlit Real-Time Stock Market Dashboard."""

from __future__ import annotations

import time

import streamlit as st

from charts import (
    build_comparison_chart,
    build_macd_chart,
    build_price_and_volume_chart,
    build_rsi_chart,
)
from indicators import add_financial_indicators, compute_summary_metrics
from stock_api import POPULAR_TICKERS, fetch_stock_data

st.set_page_config(
    page_title="Real-Time Stock Market Dashboard",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Real-Time Stock Market Dashboard")
st.caption("Built with Python, Pandas, Plotly, Requests API & Streamlit")

with st.sidebar:
    st.header("Market Controls")
    preset_symbol = st.selectbox(
        "Select Popular Stock",
        options=list(POPULAR_TICKERS.keys()),
        format_func=lambda s: f"{s} — {POPULAR_TICKERS[s]}",
    )
    custom_symbol = st.text_input(
        "Or Enter Custom Ticker",
        value="",
        placeholder="e.g. META, NFLX, INFY.NS",
    ).strip().upper()
    active_symbol = custom_symbol or preset_symbol

    range_str = st.selectbox(
        "Timeframe",
        options=["5d", "1mo", "3mo", "6mo", "1y"],
        index=2,
    )

    st.subheader("Technical Indicators")
    show_sma = st.checkbox("Show SMA 20 & SMA 50", value=True)
    show_bollinger = st.checkbox("Show Bollinger Bands", value=False)
    show_rsi = st.checkbox("Show RSI (14)", value=True)
    show_macd = st.checkbox("Show MACD", value=True)

    st.subheader("Live Refresh")
    auto_refresh = st.checkbox("Auto-refresh every 30s", value=False)
    if st.button("Refresh Now", use_container_width=True):
        st.rerun()

result = fetch_stock_data(active_symbol, range_str=range_str)
enriched_df = add_financial_indicators(result.df)
kpis = compute_summary_metrics(enriched_df)

currency = result.meta.get("currency", "USD")
company_name = result.meta.get("short_name", active_symbol)
exchange = result.meta.get("exchange", "Market")

if result.is_live:
    st.success(f"**{company_name} ({result.symbol})** • {exchange} • {result.source_note}")
else:
    st.warning(f"**{company_name} ({result.symbol})** • {result.source_note}")

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric(
    label=f"Latest Price ({currency})",
    value=f"{kpis['latest_price']:,.2f}",
    delta=f"{kpis['price_change']:+.2f} ({kpis['pct_change']:+.2f}%)",
)
col2.metric("Period High", f"{kpis['period_high']:,.2f}")
col3.metric("Period Low", f"{kpis['period_low']:,.2f}")
col4.metric("RSI (14)", f"{kpis['latest_rsi']:.1f}", delta=kpis["trend_signal"])
col5.metric("Avg Volume", f"{kpis['avg_volume']:,.0f}")

tab_overview, tab_compare, tab_data = st.tabs(
    ["📊 Price & Indicators", "⚖️ Multi-Stock Comparison", "📄 Market Data & CSV"]
)

with tab_overview:
    price_fig = build_price_and_volume_chart(
        enriched_df,
        symbol=result.symbol,
        currency=currency,
        show_sma=show_sma,
        show_bollinger=show_bollinger,
    )
    st.plotly_chart(price_fig, use_container_width=True)

    if show_rsi or show_macd:
        left_col, right_col = st.columns(2)
        if show_rsi:
            with left_col:
                st.plotly_chart(build_rsi_chart(enriched_df), use_container_width=True)
        if show_macd:
            target_col = right_col if show_rsi else left_col
            with target_col:
                st.plotly_chart(build_macd_chart(enriched_df), use_container_width=True)

with tab_compare:
    compare_symbols = st.multiselect(
        "Compare Normalized Returns (%)",
        options=list(POPULAR_TICKERS.keys()),
        default=["AAPL", "MSFT", "NVDA"],
    )
    if compare_symbols:
        series_map = {
            sym: fetch_stock_data(sym, range_str=range_str).df
            for sym in compare_symbols
        }
        st.plotly_chart(build_comparison_chart(series_map), use_container_width=True)
    else:
        st.info("Select at least one stock symbol to view the comparison chart.")

with tab_data:
    st.dataframe(enriched_df.tail(100), use_container_width=True)
    csv_bytes = enriched_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label=f"Download {result.symbol} Market Data (CSV)",
        data=csv_bytes,
        file_name=f"{result.symbol}_{range_str}_indicators.csv",
        mime="text/csv",
    )

if auto_refresh:
    time.sleep(30)
    st.rerun()
