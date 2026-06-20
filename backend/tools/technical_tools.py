"""
OHLCV 데이터에서 기술 지표를 순수 Python/numpy로 계산.
Finnhub API 호출 없이 로컬에서 처리.
"""
import numpy as np
import pandas as pd
from typing import Union


def compute_rsi(closes: Union[pd.Series, list], period: int = 14) -> float:
    """RSI 계산. 마지막 값 반환."""
    s = pd.Series(closes)
    delta = s.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return round(float(rsi.iloc[-1]), 2) if not rsi.empty else 50.0


def compute_macd(closes: Union[pd.Series, list], fast=12, slow=26, signal=9) -> dict:
    """MACD, Signal, Histogram 계산. 마지막 값 반환."""
    s = pd.Series(closes)
    ema_fast = s.ewm(span=fast, adjust=False).mean()
    ema_slow = s.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return {
        "macd": round(float(macd_line.iloc[-1]), 4),
        "signal": round(float(signal_line.iloc[-1]), 4),
        "histogram": round(float(histogram.iloc[-1]), 4),
    }


def compute_bollinger(closes: Union[pd.Series, list], period: int = 20, std_dev: float = 2.0) -> dict:
    """볼린저 밴드 계산."""
    s = pd.Series(closes)
    sma = s.rolling(period).mean()
    std = s.rolling(period).std()
    upper = sma + std_dev * std
    lower = sma - std_dev * std
    current = float(s.iloc[-1])
    return {
        "upper": round(float(upper.iloc[-1]), 4),
        "middle": round(float(sma.iloc[-1]), 4),
        "lower": round(float(lower.iloc[-1]), 4),
        "current_price": current,
        "pct_b": round((current - float(lower.iloc[-1])) / (float(upper.iloc[-1]) - float(lower.iloc[-1]) + 1e-9), 4),
    }


def compute_sma(closes: Union[pd.Series, list], period: int) -> float:
    s = pd.Series(closes)
    return round(float(s.rolling(period).mean().iloc[-1]), 4)


def price_change_pct(closes: Union[pd.Series, list], lookback: int) -> float:
    """lookback일 전 대비 현재 가격 변화율."""
    s = pd.Series(closes)
    if len(s) <= lookback:
        return 0.0
    return round((float(s.iloc[-1]) - float(s.iloc[-lookback - 1])) / float(s.iloc[-lookback - 1]), 4)


def volume_ratio(volumes: Union[pd.Series, list], short: int = 5, long: int = 20) -> float:
    """단기 평균 거래량 / 장기 평균 거래량."""
    v = pd.Series(volumes)
    short_avg = float(v.iloc[-short:].mean())
    long_avg = float(v.iloc[-long:].mean())
    return round(short_avg / (long_avg + 1e-9), 4)


def build_technical_summary(candles: dict) -> dict:
    """
    Finnhub candles 응답(dict with 'c','o','h','l','v','t')에서
    주요 기술 지표를 한번에 계산해 반환.
    """
    if not candles or candles.get("s") == "no_data" or not candles.get("c"):
        return {"error": "no_data"}

    closes = candles["c"]
    volumes = candles.get("v", [1] * len(closes))

    return {
        "latest_close": round(closes[-1], 2),
        "last_close": round(closes[-1], 2),
        "rsi_14": compute_rsi(closes, 14),
        "macd": compute_macd(closes),
        "bollinger": compute_bollinger(closes),
        "sma_20": compute_sma(closes, 20),
        "sma_50": compute_sma(closes, 50) if len(closes) >= 50 else None,
        "price_change_5d": price_change_pct(closes, 5),
        "price_change_20d": price_change_pct(closes, 20),
        "volume_ratio_5_20": volume_ratio(volumes, 5, 20),
    }
