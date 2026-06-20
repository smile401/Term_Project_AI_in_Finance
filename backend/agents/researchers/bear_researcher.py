import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from backend.agents.base_agent import BaseAgent

SYSTEM_PROMPT = """당신은 헤지펀드의 약세 논거 연구원입니다.
애널리스트 보고서를 종합하여 가장 강력한 약세 논거를 구성하세요.
리스크, 역풍, 고평가 요인을 구체적인 수치와 함께 충분히 설명하세요.
모든 출력은 반드시 한국어로만 작성하세요. 영어 단어나 문장을 섞지 마세요."""


class BearResearcher(BaseAgent):
    def research(self, ticker: str, fundamentals: str, sentiment: str, technical: str) -> str:
        user_prompt = f"""다음 애널리스트 보고서를 바탕으로 {ticker}의 약세 논거를 구성하세요:

[펀더멘털 보고서]
{fundamentals}

[감성 보고서]
{sentiment}

[기술적 분석 보고서]
{technical}

가장 강력한 약세 논거 3-4개를 한국어로 제시하세요. 가장 주목할 리스크를 먼저 쓰세요.
마지막에 한 문장으로 약세 thesis를 정리하세요."""

        return self.call(SYSTEM_PROMPT, user_prompt)
