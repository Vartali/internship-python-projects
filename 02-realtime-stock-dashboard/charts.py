"""Interactive Plotly financial charts for the Stock Market Dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def build_price_and_volume_chart(
    df: pd.DataFrame,
    symbol: str,
    currency: str = "USD",
    show_sma: bool = True,
    show_bollinger: bool = False,
) -> go.Figure:
    """Create a candlestick chart with optional SMA/Bollinger overlays and Volume."""
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06,
        row_heights=[0.74, 0.26],
        subplot_titles=(f"{symbol} Price Action ({currency})", "Trading Volume"),
    )

    fig.add_trace(
        go.Candlestick(
            x=df["Timestamp"],
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name="Price (OHLC)",
        ),
        row=1,
        col=1,
    )

    if show_sma and "SMA_20" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["Timestamp"],
                y=df["SMA_20"],
                mode="lines",
                name="SMA 20",
                line=dict(color="#38bdf8", width=1.8),
            ),
            row=1,
            col=1,
        )
    if show_sma and "SMA_50" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["Timestamp"],
                y=df["SMA_50"],
                mode="lines",
                name="SMA 50",
                line=dict(color="#f59e0b", width=1.8),
            ),
            row=1,
            col=1,
        )

    if show_bollinger and {"BB_Upper", "BB_Lower"}.issubset(df.columns):
        fig.add_trace(
            go.Scatter(
                x=df["Timestamp"],
                y=df["BB_Upper"],
                mode="lines",
                name="Bollinger Upper",
                line=dict(color="rgba(168, 85, 247, 0.65)", width=1, dash="dot"),
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=df["Timestamp"],
                y=df["BB_Lower"],
                mode="lines",
                name="Bollinger Lower",
                line=dict(color="rgba(168, 85, 247, 0.65)", width=1, dash="dot"),
                fill="tonexty",
                fillcolor="rgba(168, 85, 247, 0.08)",
            ),
            row=1,
            col=1,
        )

    bar_colors = [
        "#22c55e" if close >= open_ else "#ef4444"
        for open_, close in zip(df["Open"], df["Close"])
    ]
    fig.add_trace(
        go.Bar(
            x=df["Timestamp"],
            y=df["Volume"],
            name="Volume",
            marker_color=bar_colors,
            opacity=0.75,
        ),
        row=2,
        col=1,
    )

    fig.update_layout(
        template="plotly_dark",
        height=560,
        xaxis_rangeslider_visible=False,
        margin=dict(l=20, r=20, t=45, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def build_rsi_chart(df: pd.DataFrame) -> go.Figure:
    """Create a 14-period RSI momentum oscillator chart."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["Timestamp"],
            y=df["RSI_14"],
            mode="lines",
            name="RSI (14)",
            line=dict(color="#a78bfa", width=2),
        )
    )
    fig.add_hline(y=70, line_dash="dash", line_color="#ef4444", annotation_text="Overbought (70)")
    fig.add_hline(y=30, line_dash="dash", line_color="#22c55e", annotation_text="Oversold (30)")
    fig.update_layout(
        title="Relative Strength Index (RSI 14)",
        template="plotly_dark",
        height=280,
        yaxis=dict(range=[0, 100]),
        margin=dict(l=20, r=20, t=45, b=20),
    )
    return fig


def build_macd_chart(df: pd.DataFrame) -> go.Figure:
    """Create a MACD & Signal crossover chart."""
    fig = go.Figure()
    histogram = df["MACD"] - df["MACD_Signal"]
    colors = ["#22c55e" if val >= 0 else "#ef4444" for val in histogram]

    fig.add_trace(go.Bar(x=df["Timestamp"], y=histogram, name="Histogram", marker_color=colors))
    fig.add_trace(
        go.Scatter(
            x=df["Timestamp"],
            y=df["MACD"],
            mode="lines",
            name="MACD",
            line=dict(color="#38bdf8", width=2),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["Timestamp"],
            y=df["MACD_Signal"],
            mode="lines",
            name="Signal",
            line=dict(color="#f97316", width=1.8),
        )
    )
    fig.update_layout(
        title="MACD (12, 26, 9)",
        template="plotly_dark",
        height=280,
        margin=dict(l=20, r=20, t=45, b=20),
    )
    return fig


def build_comparison_chart(series_map: dict[str, pd.DataFrame]) -> go.Figure:
    """Plot normalized percentage returns across multiple stocks."""
    fig = go.Figure()
    for sym, df in series_map.items():
        if df.empty:
            continue
        base = float(df["Close"].iloc[0])
        if base == 0:
            continue
        pct_perf = (df["Close"] / base - 1.0) * 100.0
        fig.add_trace(
            go.Scatter(
                x=df["Timestamp"],
                y=pct_perf,
                mode="lines",
                name=sym,
                line=dict(width=2),
            )
        )
    fig.update_layout(
        title="Normalized Performance Comparison (%)",
        yaxis_title="Return (%)",
        template="plotly_dark",
        height=440,
        margin=dict(l=20, r=20, t=45, b=20),
    )
    return fig
