from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
import pandas as pd

from stock_screen.config import load_config
from stock_screen.kiwoom.client import KiwoomRestClient, KiwoomRestError
from stock_screen.kiwoom.market import KiwoomMarketDataService
from stock_screen.kiwoom.conditions import KiwoomConditionService
from stock_screen.indicators.technical import add_technical_indicators, latest_row_with_indicators
from stock_screen.engine.screener import StockScreener


def _make_services(config_path: str):
    cfg = load_config(config_path)
    client = KiwoomRestClient(cfg.kiwoom)
    market = KiwoomMarketDataService(client)
    return cfg, client, market


def _print_df(df: pd.DataFrame, cols: list[str] | None = None) -> None:
    if df.empty:
        print("No rows.")
        return
    if cols:
        cols = [c for c in cols if c in df.columns]
        if cols:
            df = df[cols]
    with pd.option_context("display.max_rows", 200, "display.max_columns", 30, "display.width", 160):
        print(df.to_string(index=False))


def cmd_auth(args: argparse.Namespace) -> int:
    cfg, client, _ = _make_services(args.config)
    token = client.issue_token(force=args.force)
    print("Token issued/cached")
    print(f"mode: {cfg.kiwoom.mode}")
    print(f"expires_dt: {token.expires_dt}")
    print(f"token_cache_path: {cfg.kiwoom.token_cache_path}")
    return 0


def cmd_daily(args: argparse.Namespace) -> int:
    cfg, _, market = _make_services(args.config)
    base_dt = args.base_date or cfg.market.base_date
    df = market.get_daily_chart(args.code, base_dt=base_dt, adjusted_price=args.adjusted_price or cfg.market.adjusted_price, days=args.days)
    if args.indicators:
        df = add_technical_indicators(df)
    _print_df(df.tail(args.tail), ["date", "open", "high", "low", "close", "volume", "ma20", "ma224", "high_52w", "return_20d"])
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(args.out, index=False, encoding="utf-8-sig")
        print(f"saved: {args.out}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    cfg, _, market = _make_services(args.config)
    screener = StockScreener(market)
    res = screener.check_code(args.code, args.where, base_dt=args.base_date or cfg.market.base_date, adjusted_price=args.adjusted_price or cfg.market.adjusted_price, days=args.days)
    print(f"code: {res.code}")
    print(f"passed: {res.passed}")
    if res.error:
        print(f"error: {res.error}")
    else:
        keys = ["date", "close", "ma20", "ma224", "high_52w", "high_52w_price", "volume", "volume_ratio_20", "return_20d", "return_60d"]
        for k in keys:
            if k in res.values:
                print(f"{k}: {res.values[k]}")
    return 0 if res.passed else 1


def cmd_screen(args: argparse.Namespace) -> int:
    cfg, _, market = _make_services(args.config)
    if args.codes:
        codes = [x.strip() for x in args.codes.split(",") if x.strip()]
    elif args.codes_file:
        codes = [x.strip() for x in Path(args.codes_file).read_text(encoding="utf-8").splitlines() if x.strip() and not x.strip().startswith("#")]
    else:
        raise SystemExit("--codes 또는 --codes-file 중 하나가 필요합니다.")
    screener = StockScreener(market)
    df = screener.screen(codes, args.where, base_dt=args.base_date or cfg.market.base_date, adjusted_price=args.adjusted_price or cfg.market.adjusted_price, days=args.days, limit=args.limit)
    _print_df(df, ["code", "date", "close", "ma20", "ma224", "high_52w", "high_52w_price", "volume_ratio_20", "return_20d", "return_60d"])
    if args.out and not df.empty:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(args.out, index=False, encoding="utf-8-sig")
        print(f"saved: {args.out}")
    return 0


def cmd_conditions(args: argparse.Namespace) -> int:
    cfg, client, _ = _make_services(args.config)
    svc = KiwoomConditionService(cfg.kiwoom, client)
    data = svc.list_conditions()
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


def cmd_condition_run(args: argparse.Namespace) -> int:
    cfg, client, _ = _make_services(args.config)
    svc = KiwoomConditionService(cfg.kiwoom, client)
    data = svc.request_condition(args.seq, stex_tp=args.stex_tp)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="stock_screen", description="Kiwoom REST 조회 전용 스크리너 MVP")
    p.add_argument("--config", default="config.yaml", help="config.yaml path")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("auth", help="접근토큰 발급/cache")
    a.add_argument("--force", action="store_true", help="캐시 무시하고 새 토큰 발급")
    a.set_defaults(func=cmd_auth)

    d = sub.add_parser("daily", help="ka10081 일봉 조회")
    d.add_argument("--code", required=True)
    d.add_argument("--base-date", default="")
    d.add_argument("--adjusted-price", default="")
    d.add_argument("--days", type=int, default=260)
    d.add_argument("--tail", type=int, default=20)
    d.add_argument("--indicators", action="store_true")
    d.add_argument("--out", default="")
    d.set_defaults(func=cmd_daily)

    c = sub.add_parser("check", help="단일 종목 조건식 검사")
    c.add_argument("--code", required=True)
    c.add_argument("--where", required=True)
    c.add_argument("--base-date", default="")
    c.add_argument("--adjusted-price", default="")
    c.add_argument("--days", type=int, default=300)
    c.set_defaults(func=cmd_check)

    s = sub.add_parser("screen", help="여러 종목 조건식 스크리닝")
    s.add_argument("--codes", default="", help="쉼표 구분 종목코드: 005930,000660")
    s.add_argument("--codes-file", default="", help="줄 단위 종목코드 파일")
    s.add_argument("--where", required=True)
    s.add_argument("--base-date", default="")
    s.add_argument("--adjusted-price", default="")
    s.add_argument("--days", type=int, default=300)
    s.add_argument("--limit", type=int, default=30)
    s.add_argument("--out", default="")
    s.set_defaults(func=cmd_screen)

    cl = sub.add_parser("conditions", help="조건검색 목록조회 ka10171")
    cl.set_defaults(func=cmd_conditions)

    cr = sub.add_parser("condition-run", help="조건검색 요청 일반 ka10172")
    cr.add_argument("--seq", required=True)
    cr.add_argument("--stex-tp", default="K")
    cr.set_defaults(func=cmd_condition_run)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (FileNotFoundError, ValueError, KiwoomRestError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
