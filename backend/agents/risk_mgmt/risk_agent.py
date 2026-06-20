import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from backend.agents.base_agent import BaseAgent

SYSTEM_PROMPT = """당신은 헤지펀드의 리스크 매니저입니다.
트레이더의 초기 판단을 검토하고 리스크 관리를 적용합니다.
조언이 실행 가능하도록 구체적인 가격 목표를 반드시 제시하세요.
risk_notes와 advice_summary는 반드시 한국어로 작성하세요. JSON만 반환하세요."""


class RiskAgent(BaseAgent):
    def review(self, ticker: str, trader_signal: dict, technical_summary: dict) -> dict:
        volatility_note = ""
        current_price_hint = ""
        if technical_summary and not technical_summary.get("error"):
            rsi = technical_summary.get("rsi_14", 50)
            price_5d = technical_summary.get("price_change_5d", 0)
            sma20 = technical_summary.get("sma_20")
            sma50 = technical_summary.get("sma_50")
            last_close = technical_summary.get("last_close")
            if last_close:
                current_price_hint = f"Current price: ${last_close:.2f}."
            if sma20:
                current_price_hint += f" SMA20: ${sma20:.2f}."
            if sma50:
                current_price_hint += f" SMA50: ${sma50:.2f}."
            if rsi > 75:
                volatility_note = f"RSI={rsi} — overbought territory."
            elif rsi < 25:
                volatility_note = f"RSI={rsi} — oversold territory."
            if isinstance(price_5d, float) and abs(price_5d) > 0.08:
                volatility_note += f" Price moved {price_5d:.1%} in 5 days — high volatility."

        signal = trader_signal.get("signal", "HOLD")

        user_prompt = f"""{ticker} 매매 결정 리스크 검토.

트레이더 판단: {trader_signal}
{current_price_hint}
리스크 컨텍스트: {volatility_note or "특이 리스크 없음."}

현재 가격 및 기술적 레벨을 바탕으로 구체적인 가격 목표치를 포함한 실행 가능한 조언을 제시하세요.

JSON 형식으로 반환하세요:
{{
  "final_signal": "BUY" | "HOLD" | "SELL",
  "confidence": 0.0-1.0,
  "position_size_pct": 25-100,
  "risk_notes": "구체적 근거를 포함한 2-3문장 리스크 평가 (한국어)",
  "signal_changed": true/false,
  "change_reason": "신호 변경 이유 (변경 없으면 null, 한국어)",
  "stop_loss": <손절가 — BUY 신호 시 필수 제시>,
  "take_profit": <목표 매도가 — BUY 신호 시 필수 제시>,
  "target_entry_price": <SELL 신호 시 재매수 목표가 — 이 가격대에서 재진입 고려>,
  "advice_summary": "한 문장 구체적 조언 (예: '$270 이하에서 분할 재매수 고려')",
  "hold_days_estimate": <보유 또는 대기 예상 일수, 정수>
}}"""

        return self.call_structured(SYSTEM_PROMPT, user_prompt)
