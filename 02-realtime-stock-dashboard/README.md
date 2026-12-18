# Project 2: Real-Time Stock Market Dashboard

An interactive financial market tracking dashboard built with **Python**, **Pandas**, **Plotly**, **Requests**, and **Streamlit**.

## Features
- **Live Market Data via Requests**: Fetches OHLCV price & volume history from the Yahoo Finance chart endpoint (no API key required), with automatic simulated market fallback if offline or rate-limited.
- **Technical Indicators (Pandas)**: Calculates `SMA 20`, `SMA 50`, `Bollinger Bands`, `MACD (12, 26, 9)`, `RSI (14)`, and daily percentage returns.
- **Interactive Visualizations (Plotly)**: Candlestick + Volume subplots, RSI momentum chart with Overbought/Oversold lines, MACD histogram, and multi-stock normalized performance comparison.
- **CSV Export**: Inspect and download enriched stock data directly from the dashboard.

## Project Structure
- `app.py` — Streamlit web dashboard UI
- `stock_api.py` — `requests`-based market API client and offline demo fallback
- `indicators.py` — Pandas technical indicator calculations and KPI summary metrics
- `charts.py` — Plotly candlestick, RSI, MACD, and multi-stock comparison charts
- `tests/test_stock_dashboard.py` — Automated `pytest` suite

## How to Run (Windows)
1. Install dependencies (if not already installed):
   ```powershell
   pip install -r requirements.txt
   ```
2. Launch Streamlit (or double-click `run.bat`):
   ```powershell
   python -m streamlit run app.py
   ```
3. Open the local URL shown in the terminal (usually `http://localhost:8501`).

## How to Run Tests
```powershell
pytest
```
