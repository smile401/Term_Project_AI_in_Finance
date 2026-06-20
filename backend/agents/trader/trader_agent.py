import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from backend.agents.base_agent import BaseAgent

SYSTEM_PROMPT = """당신은 헤지펀드의 시니어 트레이더입니다.
중재자(Moderator)가 강세/약세 토론을 정리한 통합 보고서를 받아 최종 매매 판단을 내립니다.
중재 결론을 핵심 근거로 삼되, 원칙과 리스크 관리도 고려하세요.
reasoning 필드는 반드시 한국어로 작성하세요. JSON만 반환하세요."""


class TraderAgent(BaseAgent):
    def decide(self, ticker: str, mediation_report: str,
                fundamentals: str, sentiment: str, technical: str,
                bull_case: str = "", bear_case: str = "") -> dict:
        user_prompt = f"""{ticker} 최종 매매 판단을 내리세요.

[중재자 통합 보고서 — 핵심 근거]
{mediation_report}

[보조 참고: 원본 분석]
펀더멘털: {fundamentals[:400]}
감성: {sentiment[:250]}
기술: {technical[:250]}

JSON 형식으로 반환하세요:
{{
  "signal": "BUY" | "HOLD" | "SELL",
  "confidence": 0.0-1.0,
  "reasoning": "중재 결론 기반 2-3문장 판단 이유 (한국어)",
  "key_factor": "이 판단에서 가장 중요한 단일 요소 (한국어)",
  "price_thesis": "현재 가격 수준에 대한 평가 (저평가/적정/고평가, 한국어)"
}}"""

        return self.call_structured(SYSTEM_PROMPT, user_prompt)
