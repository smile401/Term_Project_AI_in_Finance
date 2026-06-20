"""
단순 long-only 포트폴리오 트래커.
BUY=100% 투자, HOLD=현 포지션 유지, SELL=전량 현금화.
"""


class PortfolioTracker:
    def __init__(self, initial_capital: float = 10000.0):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.shares = 0.0
        self.daily_values: list[dict] = []
        self.trade_log: list[dict] = []

    def update(self, signal: str, date: str, price: float):
        """신호에 따라 포트폴리오 업데이트."""
        signal = str(signal).upper()

        if signal == "BUY" and self.cash > 0 and price > 0:
            self.shares = self.cash / price
            self.trade_log.append({"date": date, "action": "BUY", "price": price, "shares": self.shares})
            self.cash = 0.0

        elif signal == "SELL" and self.shares > 0:
            self.cash = self.shares * price
            self.trade_log.append({"date": date, "action": "SELL", "price": price, "shares": self.shares})
            self.shares = 0.0

        # HOLD: 아무것도 안 함

        total = self.cash + self.shares * price
        self.daily_values.append({"date": date, "value": round(total, 2)})

    def get_current_value(self, current_price: float) -> float:
        return self.cash + self.shares * current_price

    def summary(self) -> dict:
        if not self.daily_values:
            return {}
        return {
            "initial_capital": self.initial_capital,
            "final_value": self.daily_values[-1]["value"],
            "daily_values": self.daily_values,
            "trade_log": self.trade_log,
        }
