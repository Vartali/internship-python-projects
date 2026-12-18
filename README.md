# Internship Python Projects

Two complete, ready-to-run Python projects built for internship submission and portfolio demonstration.

## Included Projects

1. **[01-ai-powered-chatbot](./01-ai-powered-chatbot/README.md)** — *AI-Powered Chatbot*
   - **Stack:** Python, NLTK, Hugging Face Transformers (optional QA fallback), scikit-learn, Flask, SQLite
   - **Run:** `cd 01-ai-powered-chatbot` then `python app.py` (or double-click `run.bat`) -> `http://127.0.0.1:5000`

2. **[02-realtime-stock-dashboard](./02-realtime-stock-dashboard/README.md)** — *Real-Time Stock Market Dashboard*
   - **Stack:** Python, Pandas, Plotly, Requests API, Streamlit
   - **Run:** `cd 02-realtime-stock-dashboard` then `python -m streamlit run app.py` (or double-click `run.bat`) -> `http://localhost:8501`

## Quick Verification
Run tests inside each project directory using `pytest`:
```powershell
cd 01-ai-powered-chatbot
pytest
cd ..\02-realtime-stock-dashboard
pytest
```
