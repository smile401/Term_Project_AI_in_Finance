from flask import Blueprint, request, jsonify
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.backtest.backtest_engine import BacktestEngine
from backend.memory.memory_store import insert_backtest_result, get_backtest_results

bp = Blueprint("backtest", __name__)


@bp.route("/api/backtest", methods=["POST"])
def run_backtest():
    data = request.json or {}
    ticker = data.get("ticker", "").upper().strip()
    start_date = data.get("start_date", "")
    end_date = data.get("end_date", "")
    user_id = data.get("user_id", "default")
    initial_capital = float(data.get("initial_capital", 10000))
    step_days = int(data.get("step_days", 5))

    if not ticker or not start_date or not end_date:
        return jsonify({"error": "ticker, start_date, end_date required"}), 400

    try:
        engine = BacktestEngine(
            ticker=ticker, start_date=start_date, end_date=end_date,
            user_id=user_id, initial_capital=initial_capital, step_days=step_days
        )
        results = engine.run()

        # DB에 저장
        for arm, arm_data in results["arms"].items():
            insert_backtest_result({
                "user_id": user_id,
                "ticker": ticker,
                "start_date": start_date,
                "end_date": end_date,
                "arm": arm,
                "metrics": arm_data["metrics"],
                "daily_values": arm_data["daily_values"],
                "trade_log": arm_data["trade_log"],
            })

        return jsonify(results)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@bp.route("/api/backtest/results", methods=["GET"])
def get_results():
    user_id = request.args.get("user_id", "default")
    ticker = request.args.get("ticker")
    results = get_backtest_results(user_id, ticker)
    return jsonify({"results": results, "count": len(results)})
