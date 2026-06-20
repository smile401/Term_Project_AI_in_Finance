import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from backend.agents.base_agent import BaseAgent
from backend.config import USE_CLAUDE_CLI
from datetime import datetime, timedelta

SYSTEM_PROMPT = """당신은 헤지펀드의 시장 감성 애널리스트입니다.
제공된 뉴스와 감성 데이터를 분석하고 질적 시그널에 집중하여 충분히 상세하게 설명하세요.
모든 출력은 반드시 한국어로만 작성하세요. 영어 단어나 문장을 섞지 마세요."""

SYSTEM_PROMPT_SDK = """당신은 헤지펀드의 시장 감성 애널리스트입니다.
Finnhub 도구를 사용하여 뉴스와 감성 데이터를 직접 조회하세요.
각 항목을 충분히 상세하게 설명하세요.
모든 출력은 반드시 한국어로만 작성하세요. 영어 단어나 문장을 섞지 마세요."""


class SentimentAnalyst(BaseAgent):
    def analyze(self, ticker: str, analysis_date: str) -> str:
        end_date = analysis_date
        start_date = (datetime.strptime(analysis_date, "%Y-%m-%d") - timedelta(days=30)).strftime("%Y-%m-%d")

        user_prompt = f"""{ticker} 시장 감성 분석 ({analysis_date} 기준)
{analysis_date} 이전 데이터만 사용하세요.

한국어로 감성 분석 보고서를 작성하세요:
1. 최근 30일 주요 뉴스 테마 (긍정/부정/중립)
2. 감성 지수 해석 (강세%/약세%)
3. 뉴스에서 보이는 규제·거시경제·섹터 리스크
4. 종합 시그널: 강세 / 중립 / 약세 (한 줄 근거 포함)

평문 보고서 형식으로 작성하세요."""

        if USE_CLAUDE_CLI:
            prefetched = self._prefetch(ticker, start_date, end_date)
            return self.run_with_tools(SYSTEM_PROMPT, user_prompt, prefetched_data=prefetched)
        else:
            return self.run_with_tools(SYSTEM_PROMPT_SDK, user_prompt)

    def _prefetch(self, ticker: str, start_date: str, end_date: str) -> dict:
        from backend.tools.finnhub_tools import get_company_news, get_news_sentiment
        data = {}
        try:
            news = get_company_news(ticker, start_date, end_date)
            # 최신 10개만 (토큰 절약)
            data["recent_news"] = news[:10] if isinstance(news, list) else news
        except Exception as e:
            data["recent_news"] = {"error": str(e)}
        try:
            data["sentiment_score"] = get_news_sentiment(ticker)
        except Exception as e:
            data["sentiment_score"] = {"error": str(e)}
        return data
