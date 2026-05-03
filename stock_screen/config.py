from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import yaml


@dataclass(frozen=True)
class KiwoomConfig:
    mode: str
    appkey: str
    secretkey: str
    real_base_url: str
    mock_base_url: str
    token_cache_path: str
    timeout_sec: int = 20

    @property
    def base_url(self) -> str:
        return self.mock_base_url if self.mode.lower() == "mock" else self.real_base_url


@dataclass(frozen=True)
class MarketConfig:
    base_date: str
    adjusted_price: str
    default_days: int


@dataclass(frozen=True)
class SafetyConfig:
    enable_order: bool = False


@dataclass(frozen=True)
class AppConfig:
    kiwoom: KiwoomConfig
    market: MarketConfig
    safety: SafetyConfig


def load_config(path: str | Path = "config.yaml") -> AppConfig:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"config.yaml 파일이 없습니다. `cp config.example.yaml config.yaml` 후 appkey/secretkey를 입력하세요. path={path}"
        )
    with path.open("r", encoding="utf-8") as f:
        data: dict[str, Any] = yaml.safe_load(f) or {}

    k = data.get("kiwoom", {})
    m = data.get("market", {})
    s = data.get("safety", {})

    appkey = str(k.get("appkey", "")).strip()
    secretkey = str(k.get("secretkey", "")).strip()
    if not appkey or appkey == "YOUR_APP_KEY" or not secretkey or secretkey == "YOUR_SECRET_KEY":
        raise ValueError("config.yaml의 kiwoom.appkey / kiwoom.secretkey를 실제 값으로 입력하세요.")

    return AppConfig(
        kiwoom=KiwoomConfig(
            mode=str(k.get("mode", "real")),
            appkey=appkey,
            secretkey=secretkey,
            real_base_url=str(k.get("real_base_url", "https://api.kiwoom.com")).rstrip("/"),
            mock_base_url=str(k.get("mock_base_url", "https://mockapi.kiwoom.com")).rstrip("/"),
            token_cache_path=str(k.get("token_cache_path", "./data/kiwoom_token.json")),
            timeout_sec=int(k.get("timeout_sec", 20)),
        ),
        market=MarketConfig(
            base_date=str(m.get("base_date", "") or ""),
            adjusted_price=str(m.get("adjusted_price", "1")),
            default_days=int(m.get("default_days", 260)),
        ),
        safety=SafetyConfig(enable_order=bool(s.get("enable_order", False))),
    )
