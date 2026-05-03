from __future__ import annotations

from datetime import datetime
from typing import Any
import re
import pandas as pd

from stock_screen.kiwoom.client import KiwoomRestClient


def _to_number(value: Any) -> float | None:
    if value is None:
        return None
    s = str(value).strip().replace(",", "")
    if not s:
        return None
    sign = -1 if s.startswith("-") else 1
    s = s.lstrip("+-")
    if not re.fullmatch(r"\d+(\.\d+)?", s):
        return None
    return sign * float(s)


class KiwoomMarketDataService:
    def __init__(self, client: KiwoomRestClient) -> None:
        self.client = client

    def get_daily_chart(self, code: str, base_dt: str = "", adjusted_price: str = "1", days: int = 260) -> pd.DataFrame:
        code = code.strip()
        if not base_dt:
            base_dt = datetime.today().strftime("%Y%m%d")
        body = {"stk_cd": code, "base_dt": base_dt, "upd_stkpc_tp": str(adjusted_price)}
        rows = self.client.post_all_pages("ka10081", "/api/dostk/chart", body, "stk_dt_pole_chart_qry", max_pages=10)
        parsed = []
        for r in rows:
            parsed.append({
                "date": str(r.get("dt", "")),
                "open": _to_number(r.get("open_pric")),
                "high": _to_number(r.get("high_pric")),
                "low": _to_number(r.get("low_pric")),
                "close": _to_number(r.get("cur_prc")),
                "volume": _to_number(r.get("trde_qty")),
                "value": _to_number(r.get("trde_prica")),
                "pred_pre": _to_number(r.get("pred_pre")),
                "pred_pre_sig": str(r.get("pred_pre_sig", "")),
                "turnover_rate": _to_number(r.get("trde_tern_rt")),
            })
        df = pd.DataFrame(parsed)
        if df.empty:
            return pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume", "value"])
        df = df.dropna(subset=["date"]).sort_values("date").tail(days).reset_index(drop=True)
        return df
