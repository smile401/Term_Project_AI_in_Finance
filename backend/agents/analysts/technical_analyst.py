import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from backend.agents.base_agent import BaseAgent
from backend.tools.finnhub_tools import get_candles_by_date
from backend.tools.technical_tools import build_technical_summary

SYSTEM_PROMPT = """당신은 헤지펀드의 기술적 분석 애널리스트입니다.
가격 움직임, 거래량, 기술 지표를 분석하여 매매 패턴을 파악하세요.
각 지표의 수치와 의미, 투자 시사점을 충분히 상세하게 설명하세요.
모든 출력은 반드시 한국어로만 작성하세요. 영어 단어나 문장을 섞지 마세요."""


class TechnicalAnalyst(BaseAgent):
    def analyze(self, ticker: str, analysis_date: str):
        """(report_str, tech_summary_dict) 튜플 반환."""
        candles = get_candles_by_date(ticker, analysis_date, days=60)
        tech = build_technical_summary(candles)

        if "error" in tech:
            return f"Technical analysis unavailable: {tech['error']}", tech

        price_5d = tech.get('price_change_5d', 0)
        price_5d_str = f"{price_5d:.1%}" if isinstance(price_5d, float) else str(price_5d)

        user_prompt = f"""{ticker} 기술적 분석 ({analysis_date} 기준)

사전 계산된 기술 지표 (최근 60일):
{tech}

한국어로 충분히 상세한 기술적 분석 보고서를 작성하세요:
1. 추세 방향 (5일/20일 가격 변화 의미 설명)
2. RSI={tech.get('rsi_14')} — 과매수/과매도 해석 및 시사점
3. MACD 시그널 및 방향성
4. 볼린저 밴드 %B 위치와 의미
5. 거래량 비율 (5일/20일): {tech.get('volume_ratio_5_20')} — 해석
6. 지지/저항선 (SMA20, SMA50) 현재 위치
7. 종합 시그널: 매수 / 홀드 / 매도 (신뢰도 0.0-1.0 포함, 근거 포함)"""

        report = self.call(SYSTEM_PROMPT, user_prompt)
        return report, tech
