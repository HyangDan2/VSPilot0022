from __future__ import annotations

import json
from typing import Any

from stock_screen.config import KiwoomConfig
from stock_screen.kiwoom.client import KiwoomRestClient, KiwoomRestError


class KiwoomConditionService:
    """Kiwoom condition-search WebSocket helper.

    The uploaded document describes condition-search APIs (ka10171/ka10172)
    as WebSocket calls to /api/dostk/websocket on port 10000.
    """

    def __init__(self, config: KiwoomConfig, client: KiwoomRestClient) -> None:
        self.config = config
        self.client = client

    @property
    def websocket_url(self) -> str:
        host = "mockapi.kiwoom.com" if self.config.mode.lower() == "mock" else "api.kiwoom.com"
        return f"wss://{host}:10000/api/dostk/websocket"

    def _send_once(self, api_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            import websocket  # type: ignore
        except Exception as exc:
            raise KiwoomRestError("조건검색 API를 쓰려면 `pip install websocket-client`가 필요합니다.") from exc

        token = self.client.issue_token()
        headers = [
            f"api-id: {api_id}",
            f"authorization: {token.authorization}",
            "Content-Type: application/json;charset=UTF-8",
        ]
        ws = websocket.create_connection(self.websocket_url, header=headers, timeout=self.config.timeout_sec)
        try:
            ws.send(json.dumps(payload, ensure_ascii=False))
            raw = ws.recv()
            data = json.loads(raw)
            return data
        finally:
            ws.close()

    def list_conditions(self) -> dict[str, Any]:
        return self._send_once("ka10171", {"trnm": "CNSRLST"})

    def request_condition(self, seq: str, stex_tp: str = "K") -> dict[str, Any]:
        return self._send_once(
            "ka10172",
            {"trnm": "CNSRREQ", "seq": str(seq), "search_type": "0", "stex_tp": stex_tp, "cont_yn": "N", "next_key": ""},
        )
