from __future__ import annotations

from pathlib import Path
from typing import Any
import json
import time
import requests

from stock_screen.config import KiwoomConfig
from stock_screen.kiwoom.models import TokenInfo


class KiwoomRestError(RuntimeError):
    pass


class KiwoomRestClient:
    """Small Kiwoom REST adapter.

    Implemented from the uploaded Kiwoom REST API document:
    - au10001: POST /oauth2/token
    - ka10081: POST /api/dostk/chart
    """

    def __init__(self, config: KiwoomConfig) -> None:
        self.config = config
        self.session = requests.Session()
        self._token: TokenInfo | None = None

    def issue_token(self, force: bool = False) -> TokenInfo:
        if not force:
            cached = self._load_cached_token()
            if cached:
                self._token = cached
                return cached

        url = f"{self.config.base_url}/oauth2/token"
        headers = {
            "Content-Type": "application/json;charset=UTF-8",
            "api-id": "au10001",
        }
        body = {
            "grant_type": "client_credentials",
            "appkey": self.config.appkey,
            "secretkey": self.config.secretkey,
        }
        resp = self.session.post(url, headers=headers, json=body, timeout=self.config.timeout_sec)
        data = self._parse_response(resp)
        self._raise_if_api_error(data)
        token = TokenInfo(
            token=str(data.get("token", "")),
            token_type=str(data.get("token_type", "bearer")),
            expires_dt=str(data.get("expires_dt", "")),
        )
        if not token.token:
            raise KiwoomRestError(f"Token response has no token: {data}")
        self._token = token
        self._save_cached_token(token)
        return token

    def post(self, api_id: str, path: str, body: dict[str, Any], *, cont_yn: str = "N", next_key: str = "") -> tuple[dict[str, Any], dict[str, str]]:
        token = self._token or self.issue_token()
        url = f"{self.config.base_url}{path}"
        headers = {
            "Content-Type": "application/json;charset=UTF-8",
            "api-id": api_id,
            "authorization": token.authorization,
        }
        if cont_yn:
            headers["cont-yn"] = cont_yn
        if next_key:
            headers["next-key"] = next_key
        resp = self.session.post(url, headers=headers, json=body, timeout=self.config.timeout_sec)
        data = self._parse_response(resp)
        self._raise_if_api_error(data)
        response_headers = {k.lower(): v for k, v in resp.headers.items()}
        return data, response_headers

    def post_all_pages(self, api_id: str, path: str, body: dict[str, Any], list_key: str, max_pages: int = 10) -> list[dict[str, Any]]:
        all_rows: list[dict[str, Any]] = []
        cont_yn = "N"
        next_key = ""
        for _ in range(max_pages):
            data, headers = self.post(api_id, path, body, cont_yn=cont_yn, next_key=next_key)
            rows = data.get(list_key, [])
            if isinstance(rows, list):
                all_rows.extend(rows)
            cont = headers.get("cont-yn") or data.get("cont_yn") or data.get("cont-yn") or "N"
            nxt = headers.get("next-key") or data.get("next_key") or data.get("next-key") or ""
            if str(cont).upper() != "Y" or not nxt:
                break
            cont_yn = "Y"
            next_key = str(nxt)
            time.sleep(0.15)
        return all_rows

    def _parse_response(self, resp: requests.Response) -> dict[str, Any]:
        try:
            resp.raise_for_status()
        except requests.HTTPError as exc:
            raise KiwoomRestError(f"HTTP error {resp.status_code}: {resp.text[:500]}") from exc
        try:
            data = resp.json()
        except Exception as exc:
            raise KiwoomRestError(f"JSON parse error: {resp.text[:500]}") from exc
        if not isinstance(data, dict):
            raise KiwoomRestError(f"Unexpected response type: {type(data)} {data}")
        return data

    def _raise_if_api_error(self, data: dict[str, Any]) -> None:
        code = data.get("return_code")
        if code is None:
            return
        try:
            code_int = int(str(code))
        except Exception:
            code_int = 0 if str(code) == "0" else -999
        if code_int != 0:
            raise KiwoomRestError(f"Kiwoom API error return_code={code}, return_msg={data.get('return_msg')}, body={data}")

    def _load_cached_token(self) -> TokenInfo | None:
        path = Path(self.config.token_cache_path)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            token = str(data.get("token", ""))
            if not token:
                return None
            return TokenInfo(token=token, token_type=str(data.get("token_type", "bearer")), expires_dt=str(data.get("expires_dt", "")))
        except Exception:
            return None

    def _save_cached_token(self, token: TokenInfo) -> None:
        path = Path(self.config.token_cache_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(token.__dict__, ensure_ascii=False, indent=2), encoding="utf-8")
