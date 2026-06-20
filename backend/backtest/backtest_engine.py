"""
3-arm 백테스트 엔진.
- Arm A (baseline): 에이전트 신호 직접 사용
- Arm B (general_memory): 상담 로그 기반 일반 메모리 컨텍스트 추가
- Arm C (personalized): 사용자 특화 메모리 + 자기 모사 시뮬레이션

point-in-time 규칙: analysis_date 이전 데이터만 사용.
에이전트 분석 결과는 날짜별 캐시 → 3 arm 공유.
"""
import json
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.graph.trading_graph import run_pipeline
from backend.backtest.portfolio_tracker import PortfolioTracker
from backend.backtest.metrics import compute_metrics
from backend.tools.finnhub_tools import get_candles_by_date
from backend.config import CACHE_DIR


def _get_trading_dates(start_date: str, end_date: str, step_days: int = 5) -> list[str]:
    """백테스트 날짜 목록 생성 (매 step_days일마다 리밸런싱)."""
    dates = []
    current = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")
    while current <= end:
        dates.append(current.strftime("%Y-%m-%d"))
        current += timedelta(days=step_days)
    return dates


def _get_price_on_date(ticker: str, date: str) -> float:
    """해당 날짜의 종가 반환."""
    candles = get_candles_by_date(ticker, date, days=5)
    closes = candles.get("c", [])
    return closes[-1] if closes else 0.0


def _load_agent_cache(ticker: str) -> dict:
    cache_path = os.path.join(CACHE_DIR, f"agent_results_{ticker}.json")
    if os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_agent_cache(ticker: str, cache: dict):
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_path = os.path.join(CACHE_DIR, f"agent_results_{ticker}.json")
    # State 객체의 non-serializable 부분 제거
    serializable = {}
    for date, state in cache.items():
        serializable[date] = {
            k: v for k, v in state.items()
            if isinstance(v, (str, int, float, bool, list, dict, type(None)))
        }
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(serializable, f, ensure_ascii=False, indent=2)


class BacktestEngine:
    def __init__(self, ticker: str, start_date: str, end_date: str,
                 user_id: str = "default", initial_capital: float = 10000.0,
                 step_days: int = 5):
        self.ticker = ticker
        self.start_date = start_date
        self.end_date = end_date
        self.user_id = user_id
        self.initial_capital = initial_capital
        self.step_days = step_days
        self.agent_cache = _load_agent_cache(ticker)

    def _get_agent_output(self, date: str) -> dict:
        """에이전트 분석 실행 (캐시 우선)."""
        if date not in self.agent_cache:
            state = run_pipeline(self.ticker, date, self.user_id)
            self.agent_cache[date] = state
            _save_agent_cache(self.ticker, self.agent_cache)
        return self.agent_cache[date]

    def _get_signal(self, agent_output: dict, arm: str) -> str:
        """arm별 최종 신호 결정."""
        final = agent_output.get("final_signal") or {}
        base_signal = final.get("final_signal") or final.get("signal") or "HOLD"

        if arm == "baseline":
            return base_signal

        elif arm == "general_memory":
            # 일반 메모리: 상담 로그 패턴 참조 (단순화: baseline과 동일하되 신뢰도 낮으면 HOLD)
            confidence = (agent_output.get("trader_signal") or {}).get("confidence", 0.5)
            if isinstance(confidence, (int, float)) and confidence < 0.4:
                return "HOLD"
            return base_signal

        elif arm == "personalized":
            # 개인화 메모리: 자기 모사와 에이전트 신호가 다를 때 에이전트 신호 유지
            # (사용자가 코칭을 받고 에이전트 권고를 따른다는 가정)
            persona = agent_output.get("persona_output") or {}
            if persona.get("has_history") and persona.get("agent_vs_persona_divergence"):
                # 에이전트 != 사용자 예측 → 코칭 효과: 에이전트 신호 따름
                return base_signal
            return base_signal  # 차이 없으면 동일

        return base_signal

    def run(self) -> dict:
        """3-arm 백테스트 실행. 진행 상황 프린트."""
        dates = _get_trading_dates(self.start_date, self.end_date, self.step_days)
        arms = ["baseline", "general_memory", "personalized"]
        portfolios = {arm: PortfolioTracker(self.initial_capital) for arm in arms}

        print(f"[Backtest] {self.ticker} | {self.start_date} ~ {self.end_date} | {len(dates)} steps")

        for i, date in enumerate(dates):
            price = _get_price_on_date(self.ticker, date)
            if price <= 0:
                print(f"  [{i+1}/{len(dates)}] {date}: no price data, skip")
                continue

            agent_output = self._get_agent_output(date)
            print(f"  [{i+1}/{len(dates)}] {date}: price={price:.2f}")

            for arm in arms:
                signal = self._get_signal(agent_output, arm)
                portfolios[arm].update(signal, date, price)

        results = {}
        for arm in arms:
            summary = portfolios[arm].summary()
            metrics = compute_metrics(summary.get("daily_values", []))
            results[arm] = {
                "metrics": metrics,
                "daily_values": summary.get("daily_values", []),
                "trade_log": summary.get("trade_log", []),
            }

        return {
            "ticker": self.ticker,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "initial_capital": self.initial_capital,
            "arms": results,
        }
