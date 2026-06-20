"""
Finnhub API 래퍼. 모든 함수는 @cached 데코레이터로 JSON 파일에 캐시된다.
각 에이전트가 직접 import해서 필요한 함수만 호출한다.
"""
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from backend.config import FINNHUB_API_KEY, MOCK_MODE
from backend.tools.cache_manager import cached

import finnhub

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = finnhub.Client(api_key=FINNHUB_API_KEY)
    return _client


# ─── MOCK 응답 (MOCK_MODE=true 시 사용) ───────────────────────────────────────

MOCK_RESPONSES = {
    "get_company_profile": {
        "country": "US", "currency": "USD", "exchange": "NASDAQ",
        "name": "Apple Inc", "ticker": "AAPL", "ipo": "1980-12-12",
        "marketCapitalization": 2800000, "shareOutstanding": 15500,
        "logo": "", "phone": "14089961010", "weburl": "https://www.apple.com/",
        "finnhubIndustry": "Technology"
    },
    "get_basic_financials": {
        "metric": {
            "peNormalizedAnnual": 28.5, "pbAnnual": 45.2, "epsNormalizedAnnual": 6.08,
            "52WeekHigh": 198.23, "52WeekLow": 124.17, "revenueGrowthTTMYoy": 0.048,
            "grossMarginTTM": 0.442, "returnOnEquityAnnual": 1.60,
        }
    },
    "get_earnings": [
        {"actual": 2.18, "estimate": 2.10, "period": "2024-03-31", "surprise": 0.08, "surprisePercent": 3.8},
        {"actual": 2.46, "estimate": 2.36, "period": "2023-12-31", "surprise": 0.10, "surprisePercent": 4.2},
        {"actual": 1.46, "estimate": 1.39, "period": "2023-09-30", "surprise": 0.07, "surprisePercent": 5.0},
        {"actual": 1.53, "estimate": 1.48, "period": "2023-06-30", "surprise": 0.05, "surprisePercent": 3.4},
    ],
    "get_insider_transactions": {
        "data": [
            {"name": "Tim Cook", "share": -50000, "transactionDate": "2024-03-01", "transactionPrice": 180.5},
            {"name": "Luca Maestri", "share": -20000, "transactionDate": "2024-02-15", "transactionPrice": 182.3},
        ]
    },
    "get_company_news": [
        {"datetime": 1710000000, "headline": "Apple reports strong iPhone sales in emerging markets", "source": "Reuters", "summary": "..."},
        {"datetime": 1709900000, "headline": "Apple Vision Pro production ramp slower than expected", "source": "Bloomberg", "summary": "..."},
        {"datetime": 1709800000, "headline": "Apple faces antitrust scrutiny in EU over App Store policies", "source": "WSJ", "summary": "..."},
    ],
    "get_news_sentiment": {
        "buzz": {"articlesInLastWeek": 47, "weeklyAverage": 42.3, "buzz": 1.11},
        "companyNewsScore": 0.72,
        "sectorAverageBullishPercent": 0.60,
        "sectorAverageNewsScore": 0.65,
        "sentiment": {"bearishPercent": 0.32, "bullishPercent": 0.68},
        "symbol": "AAPL"
    },
    "get_candles": {
        "c": [170.2, 172.1, 171.5, 173.8, 175.2, 174.0, 176.3, 177.8, 176.5, 178.1,
               179.0, 178.5, 177.2, 176.8, 178.3, 179.5, 180.1, 179.8, 181.2, 182.0,
               181.5, 180.8, 179.3, 178.6, 179.9, 181.0, 182.3, 183.1, 182.7, 184.0],
        "h": [173.0, 174.2, 173.5, 175.8, 176.2, 175.0, 177.3, 178.8, 177.5, 179.1,
               180.0, 179.5, 178.2, 177.8, 179.3, 180.5, 181.1, 180.8, 182.2, 183.0,
               182.5, 181.8, 180.3, 179.6, 180.9, 182.0, 183.3, 184.1, 183.7, 185.0],
        "l": [169.0, 171.0, 170.5, 172.8, 174.2, 173.0, 175.3, 176.8, 175.5, 177.1,
               178.0, 177.5, 176.2, 175.8, 177.3, 178.5, 179.1, 178.8, 180.2, 181.0,
               180.5, 179.8, 178.3, 177.6, 178.9, 180.0, 181.3, 182.1, 181.7, 183.0],
        "o": [170.5, 171.8, 172.0, 172.5, 174.5, 174.5, 175.5, 177.0, 177.0, 177.5,
               178.5, 179.2, 178.8, 177.5, 177.0, 178.5, 179.8, 180.5, 180.0, 181.5,
               182.0, 181.5, 181.2, 179.5, 179.0, 180.5, 181.0, 182.5, 183.0, 182.5],
        "v": [80000000, 85000000, 75000000, 90000000, 95000000, 70000000, 88000000,
               92000000, 78000000, 85000000, 82000000, 79000000, 84000000, 88000000,
               76000000, 81000000, 87000000, 83000000, 91000000, 86000000, 80000000,
               77000000, 89000000, 93000000, 84000000, 78000000, 85000000, 90000000,
               82000000, 88000000],
        "t": list(range(1704067200, 1704067200 + 30 * 86400, 86400)),
        "s": "ok"
    },
}


def _mock_or_call(fn_name: str, fn_callable, *args, **kwargs):
    if MOCK_MODE:
        return MOCK_RESPONSES.get(fn_name, {})
    try:
        result = fn_callable(*args, **kwargs)
        if result is None or result == {} or result == []:
            print(f"    [Finnhub] {fn_name} → 빈 응답, mock 폴백", flush=True)
            return MOCK_RESPONSES.get(fn_name, {})
        # 성공 시 간략 로그
        size = len(result) if isinstance(result, (list, dict)) else "?"
        print(f"    [Finnhub] {fn_name} → 실제 데이터 수신 ({size}항목)", flush=True)
        return result
    except Exception as e:
        err = str(e)
        if "403" in err or "401" in err or "access" in err.lower():
            print(f"    [Finnhub] {fn_name} → 403 무료티어 미지원, mock 사용", flush=True)
            return MOCK_RESPONSES.get(fn_name, {})
        raise


# ─── FundamentalsAnalyst 전용 ──────────────────────────────────────────────────

@cached
def get_company_profile(ticker: str) -> dict:
    """섹터, 시가총액, 거래소 등 기본 정보"""
    return _mock_or_call("get_company_profile",
                         lambda: _get_client().company_profile2(symbol=ticker))


@cached
def get_basic_financials(ticker: str) -> dict:
    """PER, PBR, EPS, 52주 고/저가 등 기초 재무 지표"""
    return _mock_or_call("get_basic_financials",
                         lambda: _get_client().company_basic_financials(ticker, "all"))


@cached
def get_earnings(ticker: str) -> list:
    """분기별 EPS 실제 vs 예측 (어닝서프라이즈 판단용)"""
    return _mock_or_call("get_earnings",
                         lambda: _get_client().company_earnings(ticker, limit=4))


@cached
def get_insider_transactions(ticker: str) -> dict:
    """임원 내부자 거래 (매수/매도 신호)"""
    return _mock_or_call("get_insider_transactions",
                         lambda: _get_client().stock_insider_transactions(ticker))


# ─── SentimentAnalyst 전용 ────────────────────────────────────────────────────

@cached
def get_company_news(ticker: str, start_date: str, end_date: str) -> list:
    """날짜 범위 내 뉴스 헤드라인 (point-in-time: end_date <= 분석일)"""
    return _mock_or_call("get_company_news",
                         lambda: _get_client().company_news(ticker, _from=start_date, to=end_date))


@cached
def get_news_sentiment(ticker: str) -> dict:
    """Finnhub 자체 감성 점수 (bearishPercent, bullishPercent)"""
    return _mock_or_call("get_news_sentiment",
                         lambda: _get_client().news_sentiment(ticker))


# ─── TechnicalAnalyst 전용 ────────────────────────────────────────────────────

@cached
def get_candles(ticker: str, resolution: str, start_ts: int, end_ts: int) -> dict:
    """OHLCV 캔들 데이터 (resolution: 'D'=일봉, 'W'=주봉)"""
    return _mock_or_call("get_candles",
                         lambda: _get_client().stock_candles(ticker, resolution, start_ts, end_ts))


# ─── 유틸리티 ─────────────────────────────────────────────────────────────────

def date_to_ts(date_str: str) -> int:
    """'YYYY-MM-DD' → Unix timestamp (UTC midnight)"""
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return int(dt.timestamp())


def get_candles_by_date(ticker: str, end_date: str, days: int = 60, resolution: str = "D") -> dict:
    """
    end_date 기준 days일치 캔들 데이터.
    yfinance 우선 → Finnhub 폴백 → mock 폴백.
    point-in-time 보장: end_date 이후 데이터 포함하지 않음.
    """
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")
    start_dt = end_dt - timedelta(days=days)
    start_str = start_dt.strftime("%Y-%m-%d")

    # ── yfinance 우선 시도 ────────────────────────────────────────────
    try:
        from backend.tools.price_history import get_price_history
        rows = get_price_history(ticker, start_date=start_str, end_date=end_date)
        if rows and len(rows) >= 5:
            # price_history rows → Finnhub candles 형식 변환
            rows_sorted = sorted(rows, key=lambda r: r["date"])
            candles = {
                "c": [r["close"]  for r in rows_sorted],
                "o": [r["open"]   for r in rows_sorted],
                "h": [r["high"]   for r in rows_sorted],
                "l": [r["low"]    for r in rows_sorted],
                "v": [r.get("volume", 0) for r in rows_sorted],
                "t": [int(datetime.strptime(r["date"], "%Y-%m-%d").timestamp()) for r in rows_sorted],
                "s": "ok",
            }
            print(f"    [Technical] {ticker}: yfinance {len(rows)}일 캔들 사용", flush=True)
            return candles
    except Exception as e:
        print(f"    [Technical] {ticker}: yfinance 캔들 실패 ({e}), Finnhub 시도", flush=True)

    # ── Finnhub 폴백 ──────────────────────────────────────────────────
    return get_candles(ticker, resolution, date_to_ts(start_str), date_to_ts(end_date))
