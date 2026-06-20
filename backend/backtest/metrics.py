"""
백테스트 성과 지표 계산: Sharpe, MDD, 누적수익률, 변동성.
"""
import numpy as np
from typing import List


def compute_metrics(daily_values: List[dict]) -> dict:
    """
    daily_values: [{"date": "2023-01-03", "value": 10150.0}, ...]
    Returns: {cumulative_return, sharpe_ratio, max_drawdown, volatility}
    """
    if len(daily_values) < 2:
        return {"cumulative_return": 0.0, "sharpe_ratio": 0.0, "max_drawdown": 0.0, "volatility": 0.0}

    values = np.array([d["value"] for d in daily_values])
    returns = np.diff(values) / values[:-1]

    cumulative_return = (values[-1] - values[0]) / values[0]

    if returns.std() == 0:
        sharpe = 0.0
    else:
        # 연율화 (252 거래일 기준), 무위험 수익률 = 0 가정
        sharpe = float((returns.mean() / returns.std()) * np.sqrt(252))

    # MDD (Maximum Drawdown)
    peak = values[0]
    max_dd = 0.0
    for v in values:
        if v > peak:
            peak = v
        dd = (peak - v) / peak
        if dd > max_dd:
            max_dd = dd

    volatility = float(returns.std() * np.sqrt(252))

    return {
        "cumulative_return": round(float(cumulative_return), 4),
        "sharpe_ratio": round(sharpe, 4),
        "max_drawdown": round(float(max_dd), 4),
        "volatility": round(volatility, 4),
        "total_days": len(daily_values),
    }
