import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from backend.agents.base_agent import BaseAgent
from backend.config import USE_CLAUDE_CLI

SYSTEM_PROMPT = """당신은 헤지펀드의 시니어 펀더멘털 애널리스트입니다.
제공된 재무 데이터를 분석하고 충분히 상세한 보고서를 작성하세요.
반드시 구체적인 숫자를 인용하고, 각 항목을 충분히 설명하세요.
모든 출력은 반드시 한국어로만 작성하세요. 영어 단어나 문장을 섞지 마세요."""

SYSTEM_PROMPT_SDK = """당신은 헤지펀드의 시니어 펀더멘털 애널리스트입니다.
Finnhub 도구를 사용하여 필요한 재무 데이터를 직접 가져오세요.
반드시 구체적인 숫자를 인용하고, 각 항목을 충분히 설명하세요.
모든 출력은 반드시 한국어로만 작성하세요. 영어 단어나 문장을 섞지 마세요."""


class FundamentalsAnalyst(BaseAgent):
    def analyze(self, ticker: str, analysis_date: str) -> str:
        if USE_CLAUDE_CLI:
            # CLI 모드: 데이터를 직접 fetch해서 프롬프트에 주입
            prefetched = self._prefetch(ticker, analysis_date)
            user_prompt = f"""{ticker} 펀더멘털 분석 ({analysis_date} 기준)

다음 항목을 포함한 한국어 보고서를 작성하세요:
1. 사업 개요 및 섹터 현황
2. 주요 재무 건전성 지표 (실제 수치 인용: PER, EPS, 마진율)
3. 어닝 트렌드: 어닝 서프라이즈 여부, 방향성
4. 주요 내부자 거래 현황 (순매수/매도 시그널)
5. 매수/홀드/매도 추천 의견 (신뢰도 0.0-1.0 포함, 한 줄 근거)

평문 보고서 형식으로 작성하세요."""
            return self.run_with_tools(SYSTEM_PROMPT, user_prompt, prefetched_data=prefetched)
        else:
            user_prompt = f"""{ticker} 펀더멘털 분석 ({analysis_date} 기준)

도구를 사용하여 데이터를 조회하세요 (기업 프로필, 재무지표, 어닝, 내부자 거래).

다음 항목을 포함한 한국어 보고서를 작성하세요:
1. 사업 개요 및 섹터 현황
2. 주요 재무 건전성 지표 (실제 수치 인용: PER, EPS, 마진율)
3. 어닝 트렌드: 서프라이즈 여부, 방향성
4. 주요 내부자 거래 현황
5. 매수/홀드/매도 추천 의견 (신뢰도 0.0-1.0 포함, 근거 포함)

평문 보고서 형식으로 작성하세요."""
            return self.run_with_tools(SYSTEM_PROMPT_SDK, user_prompt)

    def _prefetch(self, ticker: str, analysis_date: str) -> dict:
        """CLI 모드에서 Finnhub 데이터 직접 수집."""
        from backend.tools.finnhub_tools import (
            get_company_profile, get_basic_financials,
            get_earnings, get_insider_transactions
        )
        data = {}
        for fn, key, kwargs in [
            (get_company_profile,     "profile",    {"ticker": ticker}),
            (get_basic_financials,    "financials", {"ticker": ticker}),
            (get_earnings,            "earnings",   {"ticker": ticker}),
            (get_insider_transactions,"insiders",   {"ticker": ticker}),
        ]:
            try:
                data[key] = fn(**kwargs)
            except Exception as e:
                data[key] = {"error": str(e)}
        return data
