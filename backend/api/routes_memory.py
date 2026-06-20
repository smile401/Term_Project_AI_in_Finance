from flask import Blueprint, request, jsonify
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.memory.memory_store import (
    insert_trade, get_trades, get_trade, update_trade, delete_trade
)
from backend.memory.embedder import embed_text, build_context_summary
from backend.tools.finnhub_tools import get_candles_by_date
from backend.tools.technical_tools import build_technical_summary
from backend.tools.price_history import get_price_history, get_price_on
from datetime import datetime, timedelta

bp = Blueprint("memory", __name__)


def _build_market_snapshot(ticker: str, trade_date: str) -> dict:
    """거래일 당시 시장 스냅샷 생성 (Finnhub → mock fallback)."""
    try:
        candles = get_candles_by_date(ticker, trade_date, days=30)
        tech = build_technical_summary(candles)
        if tech and tech.get("rsi_14") is not None:
            return {
                "rsi_14": tech.get("rsi_14"),
                "price_change_5d": tech.get("price_change_5d"),
                "price_change_20d": tech.get("price_change_20d"),
                "volume_ratio_5_20": tech.get("volume_ratio_5_20"),
                "latest_close": tech.get("latest_close"),
            }
    except Exception:
        pass
    # Finnhub candles 미지원 종목 → mock price history로 대체
    try:
        end_dt = datetime.strptime(trade_date, "%Y-%m-%d")
        start_dt = end_dt - timedelta(days=30)
        prices = get_price_history(ticker, start_dt.strftime("%Y-%m-%d"), trade_date)
        if len(prices) >= 5:
            closes = [p["close"] for p in prices]
            latest = closes[-1]
            c5  = closes[-6] if len(closes) >= 6 else closes[0]
            c20 = closes[-21] if len(closes) >= 21 else closes[0]
            return {
                "rsi_14": None,
                "price_change_5d": round((latest - c5) / c5, 4) if c5 else None,
                "price_change_20d": round((latest - c20) / c20, 4) if c20 else None,
                "volume_ratio_5_20": None,
                "latest_close": latest,
                "source": "mock",
            }
    except Exception:
        pass
    return {}


def _calc_forward_return(ticker: str, trade_date: str, days: int = 30) -> float | None:
    """30일 선행 수익률 계산 (과거 거래 한정)."""
    try:
        future_date = (datetime.strptime(trade_date, "%Y-%m-%d") + timedelta(days=days)).strftime("%Y-%m-%d")
        today = datetime.now().strftime("%Y-%m-%d")
        if future_date > today:
            return None  # 아직 미래
        candles_entry = get_candles_by_date(ticker, trade_date, days=2)
        candles_exit = get_candles_by_date(ticker, future_date, days=2)
        entry_price = (candles_entry.get("c") or [None])[-1]
        exit_price = (candles_exit.get("c") or [None])[-1]
        if entry_price and exit_price and entry_price > 0:
            return round((exit_price - entry_price) / entry_price, 4)
    except Exception:
        pass
    return None


@bp.route("/api/trades", methods=["GET"])
def list_trades():
    user_id = request.args.get("user_id", "default")
    trades = get_trades(user_id)
    # embedding 필드는 응답에서 제외 (크기 절약)
    for t in trades:
        t.pop("embedding", None)
    return jsonify({"trades": trades, "count": len(trades)})


@bp.route("/api/trades", methods=["POST"])
def create_trade():
    data = request.json or {}
    required = ["ticker", "action", "trade_date", "price"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    ticker = data["ticker"].upper().strip()
    trade_date = data["trade_date"]

    # 시장 스냅샷 자동 생성
    snapshot = _build_market_snapshot(ticker, trade_date)
    data["market_snapshot"] = snapshot

    # 선행 수익률 계산 (가능하면)
    data["forward_return"] = _calc_forward_return(ticker, trade_date)

    # context_summary 생성 + 임베딩
    data["ticker"] = ticker
    summary = build_context_summary(data)
    data["context_summary"] = summary
    data["embedding"] = embed_text(summary)

    trade_id = insert_trade(data)
    return jsonify({"id": trade_id, "message": "Trade saved"}), 201


@bp.route("/api/trades/bulk", methods=["POST"])
def bulk_create_trades():
    """JSON 배열로 여러 거래 일괄 업로드."""
    data = request.json or {}
    trades = data.get("trades", [])
    if not trades:
        return jsonify({"error": "trades array required"}), 400

    created_ids = []
    errors = []
    for i, trade in enumerate(trades):
        try:
            ticker = trade.get("ticker", "").upper().strip()
            trade_date = trade.get("trade_date", "")
            trade["ticker"] = ticker
            trade["market_snapshot"] = _build_market_snapshot(ticker, trade_date)
            trade["forward_return"] = _calc_forward_return(ticker, trade_date)
            summary = build_context_summary(trade)
            trade["context_summary"] = summary
            trade["embedding"] = embed_text(summary)
            tid = insert_trade(trade)
            created_ids.append(tid)
        except Exception as e:
            errors.append({"index": i, "error": str(e)})

    return jsonify({"created": len(created_ids), "ids": created_ids, "errors": errors})


@bp.route("/api/trades/<trade_id>", methods=["GET"])
def get_one_trade(trade_id):
    trade = get_trade(trade_id)
    if not trade:
        return jsonify({"error": "Not found"}), 404
    trade.pop("embedding", None)
    return jsonify(trade)


@bp.route("/api/trades/<trade_id>", methods=["PUT"])
def update_one_trade(trade_id):
    data = request.json or {}
    ok = update_trade(trade_id, data)
    if not ok:
        return jsonify({"error": "No valid fields to update"}), 400
    return jsonify({"message": "Updated"})


@bp.route("/api/trades/<trade_id>", methods=["DELETE"])
def delete_one_trade(trade_id):
    delete_trade(trade_id)
    return jsonify({"message": "Deleted"})


@bp.route("/api/trades/stats", methods=["GET"])
def trade_stats():
    user_id = request.args.get("user_id", "default")
    trades = get_trades(user_id)

    action_counts = {"BUY": 0, "SELL": 0, "HOLD": 0}
    emotion_counts = {}
    tickers = {}
    returns = []

    for t in trades:
        action_counts[t.get("action", "HOLD")] = action_counts.get(t.get("action", "HOLD"), 0) + 1
        em = t.get("emotion_tag") or "untagged"
        emotion_counts[em] = emotion_counts.get(em, 0) + 1
        ticker = t.get("ticker", "")
        tickers[ticker] = tickers.get(ticker, 0) + 1
        if t.get("forward_return") is not None:
            returns.append(t["forward_return"])

    avg_return = round(sum(returns) / len(returns), 4) if returns else None

    return jsonify({
        "total_trades": len(trades),
        "action_distribution": action_counts,
        "emotion_distribution": emotion_counts,
        "ticker_distribution": tickers,
        "avg_forward_return_30d": avg_return,
    })
