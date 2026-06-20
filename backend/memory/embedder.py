"""
sentence-transformers로 거래 컨텍스트를 임베딩한다.
all-MiniLM-L6-v2: 384차원, 빠르고 오프라인 동작.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

_model = None


def _get_model():
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _model = SentenceTransformer("all-MiniLM-L6-v2")
        except ImportError:
            _model = "unavailable"
    return _model


def embed_text(text: str) -> list[float]:
    """텍스트 → 384차원 float list."""
    model = _get_model()
    if model == "unavailable":
        # fallback: 모든 값이 0인 더미 임베딩
        return [0.0] * 384
    embedding = model.encode(text, normalize_embeddings=True)
    return embedding.tolist()


def build_context_summary(trade: dict) -> str:
    """
    거래 데이터에서 임베딩할 텍스트를 생성한다.
    시장 상황 + 행동 + 감정 태그 + 메모를 자연어로 조합.
    """
    parts = []

    snapshot = trade.get("market_snapshot") or {}
    if isinstance(snapshot, dict):
        rsi = snapshot.get("rsi_14")
        price_5d = snapshot.get("price_change_5d")
        if rsi is not None:
            parts.append(f"RSI was {rsi:.0f}")
        if price_5d is not None:
            direction = "rising" if price_5d > 0 else "falling"
            parts.append(f"price was {direction} {abs(price_5d):.1%} over 5 days")
        news = snapshot.get("recent_news", [])
        if news:
            parts.append(f"recent news: {'; '.join(str(n) for n in news[:2])}")

    action = trade.get("action", "")
    ticker = trade.get("ticker", "")
    emotion = trade.get("emotion_tag", "")
    note = trade.get("user_note", "")

    summary = f"{ticker} {action}"
    if parts:
        summary += f" when {', '.join(parts)}"
    if emotion:
        summary += f". Felt {emotion}"
    if note:
        summary += f". Note: {note}"

    return summary
