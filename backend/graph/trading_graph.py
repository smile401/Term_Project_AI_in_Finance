"""
5-Phase 멀티에이전트 파이프라인.

Phase 1 (병렬): 펀더멘털 + 감성 + 기술분석
Phase 2 (병렬): 강세연구 + 약세연구
Phase 3 (순차): 토론 중재자 — 강세/약세 논거 통합 보고서 작성
Phase 4 (순차): 트레이더 — 중재 보고서 기반 1차 신호 결정
Phase 5 (순차): 최종 어드바이저 — 리스크 관리 + 과거 패턴 분석 + 설득
"""
import sys, os, time
from concurrent.futures import ThreadPoolExecutor, Future
from typing import TypedDict, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.agents.analysts.fundamentals_analyst import FundamentalsAnalyst
from backend.agents.analysts.sentiment_analyst import SentimentAnalyst
from backend.agents.analysts.technical_analyst import TechnicalAnalyst
from backend.agents.researchers.bull_researcher import BullResearcher
from backend.agents.researchers.bear_researcher import BearResearcher
from backend.agents.mediator.mediator_agent import MediatorAgent
from backend.agents.trader.trader_agent import TraderAgent
from backend.agents.risk_mgmt.final_advisor_agent import FinalAdvisorAgent
from backend.config import DEMO_MODEL


class AgentState(TypedDict):
    ticker: str
    analysis_date: str
    user_id: str
    fundamentals_report: Optional[str]
    sentiment_report: Optional[str]
    technical_report: Optional[str]
    technical_summary: Optional[dict]
    bull_case: Optional[str]
    bear_case: Optional[str]
    mediation_report: Optional[str]   # NEW: 중재자 통합 보고서
    trader_signal: Optional[dict]
    final_signal: Optional[dict]
    persona_output: Optional[dict]    # persona는 final_signal 안에 내장
    agent_logs: list


def _log(agent_name: str, ticker: str, msg: str = ""):
    print(f"  [{agent_name:18s}] {ticker} — {msg}", flush=True)


# ── Phase 1: 독립 분석 ────────────────────────────────────────────────────────

def _fetch_fundamentals(ticker: str, date: str) -> str:
    _log("펀더멘털", ticker, "재무·EPS·내부자거래 분석 시작")
    t0 = time.time()
    agent = FundamentalsAnalyst(model=DEMO_MODEL)
    report = agent.analyze(ticker, date)
    _log("펀더멘털", ticker, f"완료 ({len(report)}자, {time.time()-t0:.1f}s)")
    return report


def _fetch_sentiment(ticker: str, date: str) -> str:
    _log("감성분석", ticker, "뉴스·감성지수 분석 시작")
    t0 = time.time()
    agent = SentimentAnalyst(model=DEMO_MODEL)
    report = agent.analyze(ticker, date)
    _log("감성분석", ticker, f"완료 ({len(report)}자, {time.time()-t0:.1f}s)")
    return report


def _fetch_technical(ticker: str, date: str) -> tuple[str, dict]:
    _log("기술분석", ticker, "OHLCV·RSI·MACD·볼린저밴드 분석 시작")
    t0 = time.time()
    agent = TechnicalAnalyst(model=DEMO_MODEL)
    report, tech_summary = agent.analyze(ticker, date)
    rsi = tech_summary.get("rsi_14", "?")
    _log("기술분석", ticker, f"완료 — RSI={rsi}, {time.time()-t0:.1f}s")
    return report, tech_summary


# ── Phase 2: 강세/약세 연구 ───────────────────────────────────────────────────

def _fetch_bull(ticker: str, fund: str, sent: str, tech: str) -> str:
    _log("강세 전문가", ticker, "강세 논거 구성 시작")
    t0 = time.time()
    agent = BullResearcher(model=DEMO_MODEL)
    result = agent.research(ticker, fund, sent, tech)
    _log("강세 전문가", ticker, f"완료 ({len(result)}자, {time.time()-t0:.1f}s)")
    return result


def _fetch_bear(ticker: str, fund: str, sent: str, tech: str) -> str:
    _log("약세 전문가", ticker, "약세 논거 구성 시작")
    t0 = time.time()
    agent = BearResearcher(model=DEMO_MODEL)
    result = agent.research(ticker, fund, sent, tech)
    _log("약세 전문가", ticker, f"완료 ({len(result)}자, {time.time()-t0:.1f}s)")
    return result


# ── Phase 3: 토론 중재 ────────────────────────────────────────────────────────

def _run_mediator(ticker: str, bull: str, bear: str,
                  fund: str, sent: str, tech: str) -> str:
    _log("토론 중재자", ticker, "강세/약세 토론 중재 시작")
    t0 = time.time()
    agent = MediatorAgent(model=DEMO_MODEL)
    result = agent.mediate(ticker, bull, bear, fund, sent, tech)
    _log("토론 중재자", ticker, f"완료 ({len(result)}자, {time.time()-t0:.1f}s)")
    return result


# ── Phase 4: 트레이더 판단 ────────────────────────────────────────────────────

def _run_trader(ticker: str, mediation: str,
                fund: str, sent: str, tech: str,
                bull: str, bear: str) -> dict:
    _log("트레이더", ticker, "중재 보고서 기반 1차 신호 결정")
    t0 = time.time()
    agent = TraderAgent(model=DEMO_MODEL)
    result = agent.decide(ticker, mediation, fund, sent, tech, bull, bear)
    sig = result.get("signal") or "?"
    conf = result.get("confidence", "?")
    _log("트레이더", ticker, f"완료 — 신호={sig}, 확신={conf}, {time.time()-t0:.1f}s")
    return result


# ── Phase 5: 최종 어드바이저 (리스크 + 패턴 + 설득) ──────────────────────────

def _run_final_advisor(ticker: str, trader_signal: dict,
                       tech_summary: dict, past_trades: list,
                       mediation: str) -> dict:
    _log("최종 어드바이저", ticker, "리스크 + 과거 패턴 분석 + 설득 시작")
    t0 = time.time()
    agent = FinalAdvisorAgent(model=DEMO_MODEL, max_tokens=4096)
    result = agent.advise(ticker, trader_signal, tech_summary, past_trades, mediation)
    final = result.get("final_signal") or result.get("signal") or "?"
    has_pattern = "있음" if result.get("persona", {}).get("has_history") else "없음"
    _log("최종 어드바이저", ticker,
         f"최종신호={final}, 과거패턴={has_pattern}, {time.time()-t0:.1f}s")
    return result


# ── 메인 파이프라인 ───────────────────────────────────────────────────────────

def run_pipeline(ticker: str, analysis_date: str,
                 user_id: str = "default",
                 past_trades: list = None) -> AgentState:
    """
    5-phase 멀티에이전트 파이프라인.

    Phase 1 (병렬): 펀더멘털 + 감성 + 기술
    Phase 2 (병렬): 강세 + 약세
    Phase 3 (순차): 토론 중재자
    Phase 4 (순차): 트레이더
    Phase 5 (순차): 최종 어드바이저 (리스크 + 과거 패턴 + 설득)
    """
    past_trades = past_trades or []

    state: AgentState = {
        "ticker": ticker,
        "analysis_date": analysis_date,
        "user_id": user_id,
        "fundamentals_report": None,
        "sentiment_report": None,
        "technical_report": None,
        "technical_summary": None,
        "bull_case": None,
        "bear_case": None,
        "mediation_report": None,
        "trader_signal": None,
        "final_signal": None,
        "persona_output": None,
        "agent_logs": [],
    }

    t_total = time.time()

    # ── Phase 0: yfinance 선제 fetch — 전 파이프라인이 공유하는 실시간 가격 캐시 ──
    print(f"\n{'='*55}", flush=True)
    print(f"  [Phase 0] yfinance 실시간 가격 데이터 선제 fetch — {ticker}", flush=True)
    try:
        from backend.tools.price_history import get_price_history
        from datetime import date as _date
        today_str = _date.today().strftime("%Y-%m-%d")
        live_rows = get_price_history(ticker, end_date=today_str)
        if live_rows:
            latest = live_rows[-1]
            print(f"  [Phase 0] {ticker}: 최신 종가 ${latest['close']:.2f} ({latest['date']}), 총 {len(live_rows)}일 데이터", flush=True)
        else:
            print(f"  [Phase 0] {ticker}: yfinance 데이터 없음 → mock 폴백 예정", flush=True)
    except Exception as e:
        print(f"  [Phase 0] {ticker}: yfinance 선제 fetch 실패 ({e})", flush=True)

    # ── Phase 1: 병렬 ──────────────────────────────────────────
    print(f"  [Phase 1] 병렬 분석 시작 — {ticker} / {analysis_date}", flush=True)
    with ThreadPoolExecutor(max_workers=3) as ex:
        f_fut: Future = ex.submit(_fetch_fundamentals, ticker, analysis_date)
        s_fut: Future = ex.submit(_fetch_sentiment,    ticker, analysis_date)
        t_fut: Future = ex.submit(_fetch_technical,    ticker, analysis_date)

        fund_report = f_fut.result()
        sent_report = s_fut.result()
        tech_report, tech_summary = t_fut.result()

    state["fundamentals_report"] = fund_report
    state["sentiment_report"]    = sent_report
    state["technical_report"]    = tech_report
    state["technical_summary"]   = tech_summary
    state["agent_logs"].extend([
        {"agent": "fundamentals", "output": fund_report},
        {"agent": "sentiment",    "output": sent_report},
        {"agent": "technical",    "output": tech_report},
    ])

    # ── Phase 2: 병렬 ──────────────────────────────────────────
    print(f"  [Phase 2] 강세/약세 전문가 토론 시작", flush=True)
    with ThreadPoolExecutor(max_workers=2) as ex:
        bull_fut: Future = ex.submit(_fetch_bull, ticker, fund_report, sent_report, tech_report)
        bear_fut: Future = ex.submit(_fetch_bear, ticker, fund_report, sent_report, tech_report)

        bull_case = bull_fut.result()
        bear_case = bear_fut.result()

    state["bull_case"] = bull_case
    state["bear_case"] = bear_case
    state["agent_logs"].extend([
        {"agent": "bull_case", "output": bull_case},
        {"agent": "bear_case", "output": bear_case},
    ])

    # ── Phase 3: 토론 중재 ─────────────────────────────────────
    print(f"  [Phase 3] 토론 중재자 시작", flush=True)
    mediation = _run_mediator(ticker, bull_case, bear_case,
                               fund_report, sent_report, tech_report)
    state["mediation_report"] = mediation
    state["agent_logs"].append({"agent": "mediation", "output": mediation})

    # ── Phase 4: 트레이더 판단 ────────────────────────────────
    print(f"  [Phase 4] 트레이더 판단 시작", flush=True)
    trader_signal = _run_trader(
        ticker, mediation, fund_report, sent_report, tech_report,
        bull_case, bear_case
    )
    state["trader_signal"] = trader_signal
    state["agent_logs"].append({"agent": "trader", "output": trader_signal})

    # ── Phase 5: 최종 어드바이저 ──────────────────────────────
    print(f"  [Phase 5] 최종 어드바이저 시작 (과거거래={len(past_trades)}건)", flush=True)
    final_result = _run_final_advisor(
        ticker, trader_signal, tech_summary, past_trades, mediation
    )

    # final_signal에 순수 리스크 필드만, persona는 별도 보관
    persona_out = final_result.pop("persona", None) or {}
    state["final_signal"]   = final_result
    state["persona_output"] = persona_out
    state["agent_logs"].append({"agent": "final_advisor", "output": final_result})

    print(f"  [파이프라인 완료] {time.time()-t_total:.1f}s", flush=True)
    print(f"{'='*55}\n", flush=True)
    return state


def build_graph():
    return None
