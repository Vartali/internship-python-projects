# Project 1: AI-Powered Customer Support Chatbot

An intelligent customer support & FAQ chatbot built with **Python**, **NLTK**, **Hugging Face Transformers** (optional QA fallback), **Flask**, and **SQLite**.

## Features
- **NLP Intent Classification**: Tokenization, stopword filtering, and WordNet lemmatization with **NLTK**, paired with TF-IDF cosine similarity.
- **Contextual Conversation Memory**: Tracks each user session's `last_intent` in **SQLite** so short follow-up questions (e.g., *"What if it arrived damaged?"* after asking about returns) are resolved accurately.
- **Transformers QA Fallback (Optional)**: Set `ENABLE_TRANSFORMERS=1` to enable a Hugging Face `question-answering` pipeline (`distilbert-base-cased-distilled-squad`) for out-of-pattern FAQ queries.
- **Interaction Logs & Analytics Dashboard**: Visit `/logs` to view total chats, average confidence, top intents, full interaction history, and export logs to CSV.

## Project Structure
- `app.py` — Flask server and REST API (`/api/chat`, `/api/logs`, `/api/logs/export`, `/logs`)
- `nlp_engine.py` — NLTK preprocessing, TF-IDF matching, contextual follow-up rules, and Transformers QA fallback
- `knowledge_base.py` — Customer support FAQ intents and contextual follow-up rules
- `database.py` — SQLite schema (`sessions`, `interaction_logs`), queries, analytics, and CSV export
- `templates/` & `static/` — Responsive web chat UI and logs dashboard
- `tests/test_chatbot.py` — Automated `pytest` suite

## How to Run (Windows)
1. Install dependencies (if not already installed):
   ```powershell
   pip install -r requirements.txt
   ```
2. Start the Flask app (or double-click `run.bat`):
   ```powershell
   python app.py
   ```
3. Open your browser to `http://127.0.0.1:5000`.
4. (Optional) Enable Hugging Face Transformers QA fallback:
   ```powershell
   $env:ENABLE_TRANSFORMERS = "1"
   python app.py
   ```

## How to Run Tests
```powershell
pytest
```
