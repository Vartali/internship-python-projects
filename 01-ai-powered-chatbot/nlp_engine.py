"""NLP engine combining NLTK preprocessing, TF-IDF matching, context, and Transformers."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Any

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from knowledge_base import (
    CONTEXTUAL_FOLLOWUPS,
    FAQ_INTENTS,
    SUPPORT_KNOWLEDGE_DOCUMENT,
)

# Built-in fallback stopwords in case the NLTK stopwords corpus is not downloaded offline.
FALLBACK_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "am", "be", "been", "to",
    "of", "in", "on", "at", "for", "with", "and", "or", "i", "my", "me", "you",
    "your", "it", "this", "that", "do", "does", "did", "can", "will", "what",
}


@dataclass
class ChatReply:
    """Structured response produced by the NLP chatbot engine."""

    reply: str
    intent: str
    confidence: float
    engine: str
    follow_up_hint: str | None = None


class ChatbotNLPEngine:
    """Hybrid NLTK + TF-IDF + optional Hugging Face Transformers support engine."""

    def __init__(self, confidence_threshold: float = 0.28) -> None:
        self.confidence_threshold = confidence_threshold
        self._stop_words = self._load_stopwords()
        self._lemmatizer = self._load_lemmatizer()
        self._qa_pipeline: Any = None
        self._qa_attempted = False

        self._patterns: list[str] = []
        self._pattern_meta: list[dict[str, Any]] = []
        for intent_item in FAQ_INTENTS:
            for pattern in intent_item["patterns"]:  # type: ignore[index]
                self._patterns.append(self._preprocess(str(pattern)))
                self._pattern_meta.append(intent_item)

        self._vectorizer = TfidfVectorizer(ngram_range=(1, 2))
        self._pattern_matrix = self._vectorizer.fit_transform(self._patterns)

    @staticmethod
    def _load_stopwords() -> set[str]:
        try:
            return set(stopwords.words("english"))
        except LookupError:
            if os.getenv("NLTK_AUTO_DOWNLOAD", "0") == "1":
                try:
                    nltk.download("stopwords", quiet=True)
                    return set(stopwords.words("english"))
                except Exception:
                    pass
            return FALLBACK_STOPWORDS

    @staticmethod
    def _load_lemmatizer() -> WordNetLemmatizer | None:
        try:
            lemmatizer = WordNetLemmatizer()
            lemmatizer.lemmatize("orders")
            return lemmatizer
        except LookupError:
            if os.getenv("NLTK_AUTO_DOWNLOAD", "0") == "1":
                try:
                    nltk.download("wordnet", quiet=True)
                    nltk.download("omw-1.4", quiet=True)
                    lemmatizer = WordNetLemmatizer()
                    lemmatizer.lemmatize("orders")
                    return lemmatizer
                except Exception:
                    pass
            return None

    def _tokenize(self, text: str) -> list[str]:
        try:
            return nltk.word_tokenize(text)
        except LookupError:
            if os.getenv("NLTK_AUTO_DOWNLOAD", "0") == "1":
                try:
                    nltk.download("punkt_tab", quiet=True)
                    return nltk.word_tokenize(text)
                except Exception:
                    pass
            return re.findall(r"[a-z0-9']+", text.lower())

    def _preprocess(self, text: str) -> str:
        """Normalize, tokenize, remove stopwords, and lemmatize with NLTK."""
        cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", text.lower()).strip()
        tokens = self._tokenize(cleaned)
        processed: list[str] = []
        for token in tokens:
            if len(token) <= 1 and token not in {"i"}:
                continue
            if token in self._stop_words and token not in {"not", "no", "how", "when", "where"}:
                continue
            lemma = self._lemmatizer.lemmatize(token) if self._lemmatizer else token
            processed.append(lemma)
        return " ".join(processed) if processed else cleaned

    def _check_contextual_followup(
        self,
        raw_message: str,
        last_intent: str | None,
    ) -> ChatReply | None:
        """Resolve short follow-up questions using the session's previous intent."""
        if not last_intent or last_intent not in CONTEXTUAL_FOLLOWUPS:
            return None
        lowered = raw_message.lower()
        for rule in CONTEXTUAL_FOLLOWUPS[last_intent]:
            keywords: tuple[str, ...] = rule["keywords"]  # type: ignore[assignment]
            if any(kw in lowered for kw in keywords):
                return ChatReply(
                    reply=str(rule["response"]),
                    intent=str(rule["intent"]),
                    confidence=0.88,
                    engine="nltk_context",
                    follow_up_hint=None,
                )
        return None

    def _try_transformers_qa(self, question: str) -> ChatReply | None:
        """Optional Hugging Face Transformers extractive QA fallback on FAQ docs."""
        if os.getenv("ENABLE_TRANSFORMERS", "0") != "1":
            return None
        if not self._qa_attempted:
            self._qa_attempted = True
            try:
                from transformers import pipeline  # lazy import for fast startup

                self._qa_pipeline = pipeline(
                    "question-answering",
                    model=os.getenv("HF_QA_MODEL", "distilbert-base-cased-distilled-squad"),
                )
            except Exception:
                self._qa_pipeline = None

        if self._qa_pipeline is None:
            return None

        try:
            result = self._qa_pipeline(
                question=question,
                context=SUPPORT_KNOWLEDGE_DOCUMENT,
            )
            score = float(result.get("score", 0.0))
            answer = str(result.get("answer", "")).strip()
            if answer and score >= 0.2:
                return ChatReply(
                    reply=f"Based on our support FAQ: {answer}",
                    intent="transformers_qa",
                    confidence=score,
                    engine="transformers_qa",
                    follow_up_hint="Ask to speak with a human agent if you need more details.",
                )
        except Exception:
            return None
        return None

    def generate_reply(
        self,
        user_message: str,
        last_intent: str | None = None,
    ) -> ChatReply:
        """Return the best contextual NLP response for a user message."""
        cleaned_input = user_message.strip()
        if not cleaned_input:
            return ChatReply(
                reply="Please type a question so I can assist you.",
                intent="empty_input",
                confidence=1.0,
                engine="validation",
            )

        # 1. Try TF-IDF + NLTK intent matching first.
        normalized = self._preprocess(cleaned_input)
        query_vec = self._vectorizer.transform([normalized])
        similarities = cosine_similarity(query_vec, self._pattern_matrix).flatten()
        best_idx = int(similarities.argmax())
        best_score = float(similarities[best_idx])

        # 2. Check contextual follow-up if the user is continuing a previous topic
        #    and the new message isn't already a super-clear standalone intent.
        if best_score < 0.55:
            contextual = self._check_contextual_followup(cleaned_input, last_intent)
            if contextual is not None:
                return contextual

        if best_score >= self.confidence_threshold:
            matched = self._pattern_meta[best_idx]
            responses: list[str] = matched["responses"]
            return ChatReply(
                reply=responses[0],
                intent=str(matched["tag"]),
                confidence=best_score,
                engine="nltk_tfidf",
                follow_up_hint=matched.get("follow_up_hint"),
            )

        # 3. Optional Hugging Face Transformers QA fallback when enabled.
        transformer_reply = self._try_transformers_qa(cleaned_input)
        if transformer_reply is not None:
            return transformer_reply

        # 4. Graceful fallback when confidence is low.
        return ChatReply(
            reply=(
                "I'm not completely sure I understood that. I can help with order tracking, "
                "shipping times, returns, refunds, billing, password resets, and warranty claims. "
                "Could you rephrase, or ask to 'talk to a human'?"
            ),
            intent="fallback",
            confidence=best_score,
            engine="fallback",
            follow_up_hint="Try: 'Where is my order?' or 'What is your return policy?'",
        )
