import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from backend.agents.base_agent import BaseAgent

SYSTEM_PROMPT = """당신은 투자 토론 중재자(Moderator)입니다.
강세 전문가와 약세 전문가의 논거를 모두 검토한 뒤,
어느 쪽 논거가 더 설득력 있는지 공정하게 평가하고 통합 보고서를 작성합니다.

보고서 작성 원칙:
- 양측 핵심 논거를 3줄 이내로 요약
- 어느 논거가 현재 더 강력한지 판정하고 이유 설명
- 양측 공통으로 동의하는 사실(합의점) 명시
- 가장 중요한 판단 기준 1가지 제시
- 이 종합 결론을 트레이더가 바로 활용할 수 있도록 작성

모든 내용은 한국어로 작성하세요."""


class MediatorAgent(BaseAgent):
    def mediate(self, ticker: str, bull_case: str, bear_case: str,
                fundamentals: str, sentiment: str, technical: str) -> str:
        user_prompt = f"""{ticker} 강세/약세 토론 중재 요청.

[강세 전문가 논거]
{bull_case}

[약세 전문가 논거]
{bear_case}

[참고: 기초 분석 요약]
펀더멘털: {fundamentals[:400]}
감성: {sentiment[:300]}
기술: {technical[:300]}

다음 구조로 중재 보고서를 작성하세요:

1. 강세 측 핵심 논거 요약 (2-3줄)
2. 약세 측 핵심 논거 요약 (2-3줄)
3. 토론 판정: 어느 쪽이 현재 더 설득력이 있는가? 왜?
4. 양측 공통 합의점 (모두 동의하는 사실)
5. 트레이더에게 전달할 핵심 판단 기준: 이 종목의 향방을 결정하는 단 하나의 요소는?
6. 중재 결론 (한 문장): 현재 시장 상황에서 더 합리적인 방향은?"""

        return self.call(SYSTEM_PROMPT, user_prompt)
