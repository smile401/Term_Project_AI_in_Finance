"""
가격 히스토리 + 거래/상담 핀 API
"""
from flask import Blueprint, request, jsonify
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.tools.price_history import get_price_history, calc_backtest_after_advice
from backend.memory.memory_store import get_trades, get_consultations

bp = Blueprint("chart", __name__)


@bp.route("/api/price-history", methods=["GET"])
def price_history():
    """
    특정 종목의 일별 가격 + 거래 핀 + 상담 핀을 반환.
    GET /api/price-history?ticker=AAPL&user_id=default
    """
    ticker  = request.args.get("ticker", "").upper().strip()
    user_id = request.args.get("user_id", "default")
    if not ticker:
        return jsonify({"error": "ticker required"}), 400

    from datetime import date
    from backend.tools.price_history import _cache_path, _load_cache
    today = date.today().strftime("%Y-%m-%d")

    # 캐시 신선도 강제 확인: 마지막 행이 2일 이상 오래됐으면 삭제 후 재조회
    cached = _load_cache(ticker, today)
    if cached and cached[-1]["date"] < (
        (__import__("datetime").date.today() - __import__("datetime").timedelta(days=2)).strftime("%Y-%m-%d")
    ):
        path = _cache_path(ticker)
        if os.path.exists(path):
            os.remove(path)

    prices = get_price_history(ticker, end_date=today)

    # 해당 종목 거래 핀
    trades = [t for t in get_trades(user_id) if t["ticker"] == ticker]
    trade_pins = [
        {
            "date":    t["trade_date"],
            "action":  t["action"],
            "price":   t["price"],
            "qty":     t.get("quantity"),
            "note":    t.get("user_note", ""),
            "entry_price": t.get("entry_price"),
        }
        for t in trades
    ]

    # 해당 종목 상담 핀
    consultations = [c for c in get_consultations(user_id) if c.get("ticker") == ticker]
    consult_pins = []
    for c in consultations:
        p = c.get("persona_output") or {}
        advice = {}
        if isinstance(p, dict):
            advice = {
                "target_entry_price": p.get("target_entry_price"),
                "stop_loss":          p.get("stop_loss"),
                "take_profit":        p.get("take_profit"),
                "outcome_pct":        p.get("outcome_pct"),
            }
        # 상담 날짜의 실제 가격
        price_on_date = next((r["close"] for r in prices if r["date"] == c["analysis_date"]), None)
        consult_pins.append({
            "date":         c["analysis_date"],
            "signal":       c.get("final_signal", "HOLD"),
            "query":        c.get("query", ""),
            "summary":      c.get("signal_summary", ""),
            "price_on_date": price_on_date,
            "advice":       advice,
            "id":           c["id"],
        })

    return jsonify({
        "ticker":       ticker,
        "prices":       prices,
        "trade_pins":   trade_pins,
        "consult_pins": consult_pins,
    })


@bp.route("/api/cache/clear", methods=["POST"])
def clear_cache():
    """
    가격 캐시 + Finnhub 캐시 전체 삭제.
    특정 ticker 지정 가능: POST {ticker: "NVDA"}  → 해당 종목만
    """
    import glob as _glob
    from backend.config import CACHE_DIR
    data = request.json or {}
    ticker = (data.get("ticker") or "").upper().strip()

    deleted = []

    if ticker:
        # 특정 종목 yfinance 캐시만
        price_file = os.path.join(os.path.dirname(__file__), f"../../data/cache/price/{ticker}.json")
        price_file = os.path.normpath(price_file)
        if os.path.exists(price_file):
            os.remove(price_file)
            deleted.append(price_file)
    else:
        # 전체 yfinance 가격 캐시
        price_dir = os.path.normpath(os.path.join(os.path.dirname(__file__), "../../data/cache/price"))
        for f in _glob.glob(os.path.join(price_dir, "*.json")):
            os.remove(f)
            deleted.append(os.path.basename(f))

    # MD5 해시 Finnhub 캐시 전체 삭제 (ticker 무관)
    fh_pattern = os.path.normpath(os.path.join(os.path.dirname(__file__), "../../data/cache/*.json"))
    for f in _glob.glob(fh_pattern):
        if os.path.basename(f).replace(".json", "").replace("_", "").replace("-", "").isalnum():
            bn = os.path.basename(f)
            # 32자 hex만 삭제 (agent_results_ 등 보존)
            if len(bn) == 37 and bn[:32].replace("", "").isalnum():
                os.remove(f)
                deleted.append(bn)

    return jsonify({"cleared": len(deleted), "files": deleted[:20]})


@bp.route("/api/backtest-advice", methods=["POST"])
def backtest_advice():
    """
    조언 이후 실제 가격 흐름 백테스트.
    POST body: {ticker, advice_date, signal, target_price}
    """
    data = request.json or {}
    ticker       = data.get("ticker", "").upper()
    advice_date  = data.get("advice_date", "")
    signal       = data.get("signal", "HOLD")
    target_price = data.get("target_price")

    if not ticker or not advice_date:
        return jsonify({"error": "ticker, advice_date required"}), 400

    result = calc_backtest_after_advice(ticker, advice_date, target_price, signal)
    return jsonify(result)
