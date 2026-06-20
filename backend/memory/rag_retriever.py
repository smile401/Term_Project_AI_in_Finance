"""
코사인 유사도 기반 RAG 검색.
SQLite에서 임베딩이 있는 거래를 로드하고, 쿼리와 가장 유사한 top-k를 반환.
"""
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.memory.memory_store import get_trades_with_embeddings
from backend.memory.embedder import embed_text


def cosine_similarity(a: list[float], b: list[float]) -> float:
    a, b = np.array(a), np.array(b)
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def retrieve_similar_memories(
    user_id: str,
    query_text: str,
    top_k: int = 3,
) -> list[dict]:
    """
    현재 상황(query_text)과 가장 유사한 과거 거래 top-k를 반환.

    에코챔버 방지: 반환된 결과의 패턴 평가는 PersonaSimulator 에이전트가 담당.
    여기서는 라벨 필터 없이 의미적 유사성만으로 검색한다.
    """
    trades = get_trades_with_embeddings(user_id)
    if not trades:
        return []

    query_embedding = embed_text(query_text)

    scored = []
    for trade in trades:
        emb = trade.get("embedding")
        if not emb or len(emb) != len(query_embedding):
            continue
        score = cosine_similarity(query_embedding, emb)
        scored.append((score, trade))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [t for _, t in scored[:top_k]]


def build_market_context_text(state: dict) -> str:
    """
    에이전트 파이프라인 출력(state)에서 RAG 쿼리용 텍스트를 생성.
    현재 시장 상황을 요약한 텍스트.
    """
    ticker = state.get("ticker", "")
    tech = state.get("technical_summary") or {}
    parts = [f"Analyzing {ticker}"]

    if tech and not tech.get("error"):
        rsi = tech.get("rsi_14", "")
        p5d = tech.get("price_change_5d", 0)
        direction = "falling" if p5d < 0 else "rising"
        parts.append(f"price {direction} {abs(p5d):.1%} in 5 days")
        parts.append(f"RSI {rsi}")

    if state.get("sentiment_report"):
        parts.append(state["sentiment_report"][:200])

    return ". ".join(parts)
