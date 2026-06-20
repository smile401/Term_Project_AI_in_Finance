from flask import Blueprint, request, jsonify
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.graph.trading_graph import run_pipeline
from backend.memory.rag_retriever import retrieve_similar_memories, build_market_context_text
from backend.memory.memory_store import insert_consultation, get_consultations
from backend.tools.price_history import calc_backtest_after_advice

bp = Blueprint("analysis", __name__)


@bp.route("/api/analyze", methods=["POST"])
def analyze():
    """5-Phase 멀티에이전트 파이프라인 실행."""
    data = request.json or {}
    ticker        = data.get("ticker", "").upper().strip()
    analysis_date = data.get("analysis_date", "")
    user_id       = data.get("user_id", "default")
    query_txt     = data.get("query", "")

    if not ticker or not analysis_date:
        return jsonify({"error": "ticker and analysis_date required"}), 400

    try:
        print(f"\n{'='*55}", flush=True)
        print(f"  [분석 시작] {ticker} / {analysis_date}", flush=True)
        print(f"  [사용자 질문] {query_txt[:80]}", flush=True)

        # ── RAG: 과거 유사 거래 검색 (파이프라인 전에 수행) ──────────────
        query_context = f"{ticker} {analysis_date} {query_txt}"
        past_trades = retrieve_similar_memories(user_id, query_context, top_k=3)
        print(f"  [RAG] 유사 과거 거래 {len(past_trades)}건 검색됨", flush=True)

        # ── 5-Phase 파이프라인 실행 ───────────────────────────────────────
        state = run_pipeline(
            ticker, analysis_date, user_id,
            past_trades=past_trades
        )

        # ── persona는 파이프라인이 이미 처리함 ───────────────────────────
        persona = state.get("persona_output") or {}

        # 과거 거래 없을 때 기본 메시지
        if not persona.get("has_history"):
            final_sig_tmp = (state.get("final_signal") or {})
            sig_tmp = final_sig_tmp.get("final_signal") or final_sig_tmp.get("signal") or "HOLD"
            persona = {
                "has_history": False,
                "no_trade_history": True,
                "investor_style_summary": "거래 기록 없음 — 에이전트 분석 기반 조언",
                "style_description": (
                    f"아직 {ticker} 관련 과거 거래 기록이 없어 패턴 분석이 불가합니다. "
                    "거래를 기록하면 다음 분석부터 개인화된 패턴 비교가 가능합니다."
                ),
                "predicted_action": sig_tmp,
                "agent_vs_persona_divergence": False,
                "retrieved_memories": [],
                "simulation_narrative": (
                    f"과거 {ticker} 거래 기록이 없어 패턴 예측은 생략합니다. "
                    f"에이전트 분석 결과만으로 판단하면 현재 신호는 {sig_tmp}입니다."
                ),
                "integrated_advice": (
                    f"에이전트 분석 결과 {sig_tmp} 신호가 나왔습니다. "
                    + (final_sig_tmp.get("advice_summary") or final_sig_tmp.get("risk_notes") or "")
                ),
                "reflection_prompt": (
                    f"이번 {ticker} 분석 결과를 보고 어떤 결정을 하실 건가요? "
                    "거래 후 기록을 남겨두면 다음에 더 개인화된 분석이 가능합니다."
                ),
                "past_trade_assessments": [],
            }
        else:
            persona["no_trade_history"] = False

        state["persona_output"] = persona

        # ── 상담 로그 저장 ────────────────────────────────────────────────
        final = state.get("final_signal") or {}
        signal_str = final.get("final_signal") or final.get("signal") or "HOLD"

        # persona에 가격 목표 저장 (백테스트용)
        persona["target_entry_price"] = final.get("target_entry_price")
        persona["stop_loss"]          = final.get("stop_loss")
        persona["take_profit"]        = final.get("take_profit")
        persona["advice_summary"]     = final.get("advice_summary")
        persona["hold_days_estimate"] = final.get("hold_days_estimate")

        # 백테스트
        _tp = final.get("target_entry_price") or final.get("take_profit")
        try:
            target_price = float(_tp) if _tp is not None else None
        except (ValueError, TypeError):
            target_price = None

        backtest = calc_backtest_after_advice(ticker, analysis_date, target_price, signal_str)
        persona["backtest"] = backtest

        insert_consultation({
            "user_id":       user_id,
            "ticker":        ticker,
            "analysis_date": analysis_date,
            "query":         query_txt,
            "final_signal":  signal_str,
            "signal_summary": (final.get("risk_notes") or final.get("reasoning") or "")[:120],
            "full_reasoning": state.get("agent_logs"),
            "persona_output": persona,
        })

        print(f"  [분석 완료] 최종신호={signal_str}", flush=True)

        return jsonify({
            "ticker":           ticker,
            "analysis_date":    analysis_date,
            "final_signal":     final,
            "trader_signal":    state.get("trader_signal"),
            "mediation_report": state.get("mediation_report"),
            "agent_reports": {
                "fundamentals": state.get("fundamentals_report"),
                "sentiment":    state.get("sentiment_report"),
                "technical":    state.get("technical_report"),
                "bull_case":    state.get("bull_case"),
                "bear_case":    state.get("bear_case"),
                "mediation":    state.get("mediation_report"),
            },
            "technical_summary": state.get("technical_summary"),
            "persona":  persona,
            "backtest": backtest,
            "advice": {
                "signal":             signal_str,
                "summary":            final.get("advice_summary", ""),
                "stop_loss":          final.get("stop_loss"),
                "take_profit":        final.get("take_profit"),
                "target_entry_price": final.get("target_entry_price"),
                "hold_days_estimate": final.get("hold_days_estimate"),
                "risk_notes":         final.get("risk_notes", ""),
            },
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e), "traceback": traceback.format_exc()}), 500


@bp.route("/api/consultations", methods=["GET"])
def consultations():
    user_id = request.args.get("user_id", "default")
    logs = get_consultations(user_id)
    return jsonify({"consultations": logs})


@bp.route("/api/simulate", methods=["POST"])
def simulate():
    """자기 모사 시뮬레이션만 단독 실행."""
    data = request.json or {}
    ticker        = data.get("ticker", "").upper()
    analysis_date = data.get("analysis_date", "")
    user_id       = data.get("user_id", "default")
    current_context = data.get("current_context", {})

    similar_trades = retrieve_similar_memories(
        user_id, f"{ticker} {current_context}", top_k=3
    )

    from backend.agents.risk_mgmt.final_advisor_agent import FinalAdvisorAgent
    from backend.config import DEMO_MODEL
    agent = FinalAdvisorAgent(model=DEMO_MODEL)
    result = agent.advise(ticker, analysis_date, current_context, similar_trades)
    return jsonify(result)
