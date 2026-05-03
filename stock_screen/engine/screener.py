from __future__ import annotations

from dataclasses import dataclass
import pandas as pd

from stock_screen.kiwoom.market import KiwoomMarketDataService
from stock_screen.indicators.technical import latest_row_with_indicators
from stock_screen.engine.expression import evaluate_expression


@dataclass
class ScreenResult:
    code: str
    passed: bool
    values: dict
    error: str = ""


class StockScreener:
    def __init__(self, market_data: KiwoomMarketDataService) -> None:
        self.market_data = market_data

    def check_code(self, code: str, where: str, *, base_dt: str = "", adjusted_price: str = "1", days: int = 300) -> ScreenResult:
        try:
            df = self.market_data.get_daily_chart(code, base_dt=base_dt, adjusted_price=adjusted_price, days=days)
            values = latest_row_with_indicators(df)
            if not values:
                return ScreenResult(code=code, passed=False, values={}, error="no daily rows")
            values["code"] = code
            passed = evaluate_expression(where, values)
            return ScreenResult(code=code, passed=passed, values=values)
        except Exception as exc:
            return ScreenResult(code=code, passed=False, values={}, error=str(exc))

    def screen(self, codes: list[str], where: str, *, base_dt: str = "", adjusted_price: str = "1", days: int = 300, limit: int = 30) -> pd.DataFrame:
        rows = []
        for code in codes:
            result = self.check_code(code.strip(), where, base_dt=base_dt, adjusted_price=adjusted_price, days=days)
            if result.passed:
                rows.append(result.values)
                if len(rows) >= limit:
                    break
        return pd.DataFrame(rows)
