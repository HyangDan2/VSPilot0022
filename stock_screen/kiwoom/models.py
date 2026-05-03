from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TokenInfo:
    token: str
    token_type: str = "bearer"
    expires_dt: str = ""

    @property
    def authorization(self) -> str:
        prefix = self.token_type or "bearer"
        if prefix.lower() == "bearer":
            prefix = "Bearer"
        return f"{prefix} {self.token}"
