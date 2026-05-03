from __future__ import annotations

import pandas as pd


def add_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if out.empty or "close" not in out.columns:
        return out
    out["ma5"] = out["close"].rolling(5).mean()
    out["ma20"] = out["close"].rolling(20).mean()
    out["ma60"] = out["close"].rolling(60).mean()
    out["ma120"] = out["close"].rolling(120).mean()
    out["ma224"] = out["close"].rolling(224).mean()
    out["high_52w_price"] = out["high"].rolling(252, min_periods=20).max() if "high" in out.columns else out["close"].rolling(252, min_periods=20).max()
    out["high_52w"] = out["close"] >= out["high_52w_price"]
    if "volume" in out.columns:
        out["volume_ma20"] = out["volume"].rolling(20).mean()
        out["volume_ratio_20"] = out["volume"] / out["volume_ma20"]
    out["return_20d"] = out["close"].pct_change(20) * 100
    out["return_60d"] = out["close"].pct_change(60) * 100
    out["return_120d"] = out["close"].pct_change(120) * 100
    return out


def latest_row_with_indicators(df: pd.DataFrame) -> dict:
    tech = add_technical_indicators(df)
    if tech.empty:
        return {}
    row = tech.iloc[-1].to_dict()
    # Python bool for query/result display
    if "high_52w" in row:
        row["high_52w"] = bool(row["high_52w"])
    return row
