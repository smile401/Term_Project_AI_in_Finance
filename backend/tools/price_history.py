"""
종목별 실제 가격 히스토리 (yfinance 기반).
yfinance 실패 시 앵커 보간 모의 데이터로 폴백.
"""
import math
import random
import os
import json
from datetime import datetime, timedelta, date

# ── yfinance 캐시 경로 ──────────────────────────────────────────────────────
_CACHE_DIR = os.path.join(os.path.dirname(__file__), "../../data/cache/price")
os.makedirs(_CACHE_DIR, exist_ok=True)

_CACHE_TTL_HOURS = 6  # 6시간마다 갱신


def _cache_path(ticker: str) -> str:
    return os.path.join(_CACHE_DIR, f"{ticker.upper()}.json")


def _load_cache(ticker: str, end_date: str = None):
    path = _cache_path(ticker)
    if not os.path.exists(path):
        return None
    try:
        with open(path) as f:
            data = json.load(f)
        saved_at = datetime.fromisoformat(data.get("saved_at", "2000-01-01"))
        rows = data.get("rows", [])

        # TTL 만료 확인
        if (datetime.now() - saved_at).total_seconds() >= _CACHE_TTL_HOURS * 3600:
            return None

        # 데이터 신선도 확인: 요청 end_date 기준 3 영업일 이상 갭이면 강제 갱신
        if rows and end_date:
            latest = rows[-1]["date"]
            req_end = end_date
            # 주말 제외 대략 3일 = 5 calendar days 이내여야 함
            gap = (datetime.strptime(req_end, "%Y-%m-%d") - datetime.strptime(latest, "%Y-%m-%d")).days
            if gap > 5:
                print(f"[price] {ticker}: 캐시 신선도 부족 (마지막={latest}, 요청={req_end}) → 강제 갱신", flush=True)
                return None

        return rows
    except Exception:
        pass
    return None


def _save_cache(ticker: str, rows: list):
    try:
        with open(_cache_path(ticker), "w") as f:
            json.dump({"saved_at": datetime.now().isoformat(), "rows": rows}, f)
    except Exception:
        pass


def _fetch_yfinance(ticker: str, start: str, end: str) -> list[dict]:
    """yfinance로 일별 OHLCV 가져오기."""
    import yfinance as yf
    # DRAM 같이 실제 시장에 없는 티커는 yfinance가 빈 df 반환
    df = yf.download(ticker, start=start, end=end, progress=False, auto_adjust=True)
    if df is None or df.empty:
        return []
    rows = []
    def _val(v):
        import pandas as pd
        if isinstance(v, pd.Series):
            v = v.iloc[0]
        return v

    for idx, row in df.iterrows():
        dt = idx if isinstance(idx, str) else idx.strftime("%Y-%m-%d")
        try:
            rows.append({
                "date":   str(dt)[:10],
                "open":   round(float(_val(row["Open"])),   4),
                "high":   round(float(_val(row["High"])),   4),
                "low":    round(float(_val(row["Low"])),    4),
                "close":  round(float(_val(row["Close"])),  4),
                "volume": int(_val(row["Volume"])) if _val(row["Volume"]) == _val(row["Volume"]) else 0,
            })
        except Exception:
            continue
    return rows


# ── 앵커 기반 모의 데이터 (yfinance 실패 시 폴백) ───────────────────────────
_ANCHORS = {
    "ETHD": [
        ("2025-11-05", 5.11), ("2025-11-07", 4.79), ("2025-11-12", 4.34),
        ("2025-11-14", 5.28), ("2025-11-20", 5.87),
        ("2025-12-02", 5.40), ("2025-12-03", 4.60), ("2025-12-18", 5.43),
        ("2025-12-23", 4.90), ("2025-12-30", 4.80),
        ("2026-01-03", 4.07), ("2026-01-05", 3.95),
    ],
    "NVDA": [
        ("2025-12-23", 183.39), ("2025-12-24", 187.72), ("2026-01-05", 191.05),
        ("2026-01-10", 195.00), ("2026-01-13", 128.00),
        ("2026-01-14", 184.84), ("2026-02-01", 195.00),
        ("2026-03-01", 205.00), ("2026-04-01", 215.00),
        ("2026-05-01", 225.00), ("2026-06-18", 135.00),
    ],
    "NKE": [
        ("2026-01-05", 63.42), ("2026-01-13", 66.87),
        ("2026-01-15", 67.50), ("2026-01-21", 63.41),
        ("2026-01-22", 63.09), ("2026-02-15", 64.00),
        ("2026-03-15", 65.50), ("2026-06-18", 68.00),
    ],
    "BITO": [
        ("2026-01-05", 12.96), ("2026-01-13", 12.88),
        ("2026-01-14", 12.92), ("2026-01-15", 13.57),
        ("2026-01-22", 12.38), ("2026-02-02", 10.72),
        ("2026-02-05", 9.88),  ("2026-02-06", 8.81),
        ("2026-03-01", 9.50),  ("2026-03-15", 10.20),
        ("2026-04-01", 10.50), ("2026-04-17", 10.70),
        ("2026-04-23", 10.88), ("2026-04-27", 10.85),
        ("2026-05-04", 11.01), ("2026-05-14", 10.82),
        ("2026-06-01", 11.50), ("2026-06-18", 12.00),
    ],
    "SBIT": [
        ("2026-02-06", 72.64), ("2026-02-09", 61.68),
        ("2026-02-10", 62.86), ("2026-02-13", 67.38),
        ("2026-02-19", 65.71), ("2026-02-27", 62.34),
        ("2026-03-04", 51.89), ("2026-03-20", 48.00),
        ("2026-06-18", 45.00),
    ],
    "GLDM": [
        ("2026-01-05", 87.80), ("2026-01-20", 90.00),
        ("2026-02-05", 96.57), ("2026-02-06", 95.28),
        ("2026-03-01", 98.00), ("2026-06-18", 105.00),
    ],
    "AAPL": [
        ("2026-03-01", 235.00), ("2026-03-15", 245.00),
        ("2026-04-01", 255.00), ("2026-04-10", 230.00),
        ("2026-04-17", 269.81), ("2026-05-01", 282.96),
        ("2026-05-10", 295.00), ("2026-05-23", 309.90),
        ("2026-06-05", 303.00), ("2026-06-18", 207.96),
    ],
    "TSLA": [
        ("2026-04-17", 406.35), ("2026-05-01", 420.00),
        ("2026-05-12", 440.59), ("2026-05-14", 450.70),
        ("2026-06-01", 460.00), ("2026-06-18", 475.00),
    ],
    "MSFT": [
        ("2026-03-01", 420.00), ("2026-04-01", 425.00),
        ("2026-04-17", 430.31), ("2026-05-01", 440.00),
        ("2026-05-12", 410.72), ("2026-05-20", 420.00),
        ("2026-06-01", 430.00), ("2026-06-18", 445.00),
    ],
    "DRAM": [
        ("2026-05-06", 46.81), ("2026-05-11", 54.72),
        ("2026-05-12", 55.82), ("2026-05-14", 54.41),
        ("2026-05-20", 56.00), ("2026-05-26", 58.92),
        ("2026-06-05", 61.05), ("2026-06-10", 68.00),
        ("2026-06-18", 74.74),
    ],
    "ORCL": [
        ("2025-12-23", 198.10), ("2025-12-24", 195.71),
        ("2026-01-01", 200.00), ("2026-06-18", 220.00),
    ],
}

_DEFAULT_ANCHORS = [("2026-01-01", 100.0), ("2026-06-18", 120.0)]


def _parse(d: str) -> datetime:
    return datetime.strptime(d, "%Y-%m-%d")


def _fmt(d: datetime) -> str:
    return d.strftime("%Y-%m-%d")


def _mock_history(ticker: str, start_date: str = None, end_date: str = None) -> list[dict]:
    """앵커 보간 모의 데이터 생성."""
    anchors = _ANCHORS.get(ticker.upper(), _DEFAULT_ANCHORS)
    anchors = sorted(anchors, key=lambda x: x[0])

    global_start = _parse(start_date) if start_date else _parse(anchors[0][0]) - timedelta(days=5)
    global_end   = _parse(end_date)   if end_date   else _parse(anchors[-1][0]) + timedelta(days=3)

    price_map: dict[str, float] = {}
    for i in range(len(anchors) - 1):
        d0, p0 = _parse(anchors[i][0]), anchors[i][1]
        d1, p1 = _parse(anchors[i + 1][0]), anchors[i + 1][1]
        days = (d1 - d0).days or 1
        cur = d0
        rng = random.Random(hash(f"{ticker}{i}"))
        while cur <= d1:
            frac = (cur - d0).days / days
            price = p0 + (p1 - p0) * frac
            noise = rng.uniform(-0.008, 0.008)
            price_map[_fmt(cur)] = round(price * (1 + noise), 4)
            cur += timedelta(days=1)

    last_d, last_p = _parse(anchors[-1][0]), anchors[-1][1]
    rng = random.Random(hash(f"{ticker}last"))
    cur = last_d + timedelta(days=1)
    while cur <= global_end:
        noise = rng.uniform(-0.006, 0.006)
        last_p = round(last_p * (1 + noise), 4)
        price_map[_fmt(cur)] = last_p
        cur += timedelta(days=1)

    result = []
    cur = global_start
    while cur <= global_end:
        if cur.weekday() < 5:
            date_str = _fmt(cur)
            close = price_map.get(date_str)
            if close:
                rng = random.Random(hash(f"{ticker}{date_str}"))
                high  = round(close * rng.uniform(1.002, 1.015), 4)
                low   = round(close * rng.uniform(0.985, 0.998), 4)
                open_ = round((high + low) / 2 * rng.uniform(0.997, 1.003), 4)
                result.append({"date": date_str, "open": open_, "high": high,
                                "low": low, "close": close, "volume": 0})
        cur += timedelta(days=1)
    return result


# ── 가상(mock-only) 티커 목록 — yfinance 조회 생략 ──────────────────────────
# DRAM(Roundhill Memory ETF), SBIT(ProShares Short Bitcoin), ETHD(2x Ether ETF) 모두 실제 티커
_MOCK_ONLY_TICKERS: set = set()


def get_price_history(ticker: str, start_date: str = None, end_date: str = None) -> list[dict]:
    """
    실제 yfinance 데이터를 우선 반환. 실패하거나 가상 티커면 앵커 모의 데이터 사용.
    """
    t = ticker.upper()

    # 가상 티커는 바로 모의 데이터
    if t in _MOCK_ONLY_TICKERS:
        rows = _mock_history(t, start_date, end_date)
        return _filter_date(rows, start_date, end_date)

    # 캐시 확인 (신선도 검사 포함)
    cached = _load_cache(t, end_date)
    if cached:
        return _filter_date(cached, start_date, end_date)

    # yfinance 조회 — 항상 1년치 전체를 가져와 캐시
    try:
        yfend    = date.today().strftime("%Y-%m-%d")  # 항상 오늘까지 조회
        yfend_dt = (datetime.strptime(yfend, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
        yfstart  = (datetime.strptime(yfend, "%Y-%m-%d") - timedelta(days=400)).strftime("%Y-%m-%d")

        rows = _fetch_yfinance(t, yfstart, yfend_dt)
        if rows:
            print(f"[price] {t}: yfinance {len(rows)}일 데이터 로드", flush=True)
            _save_cache(t, rows)
            return _filter_date(rows, start_date, end_date)
        else:
            print(f"[price] {t}: yfinance 빈 결과 → 모의 데이터 사용", flush=True)
    except Exception as e:
        print(f"[price] {t}: yfinance 오류 ({e}) → 모의 데이터 사용", flush=True)

    # 폴백: 앵커 모의 데이터
    rows = _mock_history(t, start_date, end_date)
    return _filter_date(rows, start_date, end_date)


def _filter_date(rows: list, start_date: str, end_date: str) -> list:
    if start_date:
        rows = [r for r in rows if r["date"] >= start_date]
    if end_date:
        rows = [r for r in rows if r["date"] <= end_date]
    return rows


def get_price_on(ticker: str, target_date: str) -> float | None:
    """특정 날짜 종가 조회 (없으면 가장 가까운 날짜)."""
    history = get_price_history(ticker)
    price_map = {r["date"]: r["close"] for r in history}
    if target_date in price_map:
        return price_map[target_date]
    dates = sorted(price_map.keys())
    for d in dates:
        if d >= target_date:
            return price_map[d]
    return price_map[dates[-1]] if dates else None


def calc_backtest_after_advice(ticker: str, advice_date: str,
                                target_price, signal: str) -> dict:
    if target_price is not None:
        try:
            target_price = float(target_price)
        except (ValueError, TypeError):
            target_price = None

    history = get_price_history(ticker)
    after = [r for r in history if r["date"] > advice_date]
    if not after:
        return {}

    price_at_advice = get_price_on(ticker, advice_date)
    price_7d  = after[6]["close"]  if len(after) > 6  else after[-1]["close"]
    price_14d = after[13]["close"] if len(after) > 13 else after[-1]["close"]
    price_30d = after[29]["close"] if len(after) > 29 else after[-1]["close"]
    price_now = after[-1]["close"]

    result = {
        "price_at_advice": price_at_advice,
        "price_7d":   price_7d,
        "price_14d":  price_14d,
        "price_30d":  price_30d,
        "price_now":  price_now,
        "return_7d":  round((price_7d  - price_at_advice) / price_at_advice * 100, 2) if price_at_advice else None,
        "return_14d": round((price_14d - price_at_advice) / price_at_advice * 100, 2) if price_at_advice else None,
        "return_30d": round((price_30d - price_at_advice) / price_at_advice * 100, 2) if price_at_advice else None,
        "target_price": target_price,
        "target_reached": False,
        "days_to_target": None,
    }

    if target_price:
        for i, row in enumerate(after):
            if signal == "SELL" and row["low"] <= target_price:
                result["target_reached"] = True
                result["days_to_target"] = i + 1
                result["target_reach_price"] = row["close"]
                break
            elif signal == "BUY" and row["high"] >= target_price:
                result["target_reached"] = True
                result["days_to_target"] = i + 1
                result["target_reach_price"] = row["close"]
                break

    return result
