from __future__ import annotations

import logging
from typing import Any

import httpx

from .errors import APIError

logger = logging.getLogger("croo")

AUTH_NONE = "none"
AUTH_JWT = "jwt"
AUTH_SDK_KEY = "sdk-key"


class HttpClient:
    def __init__(self, base_url: str) -> None:
        self._base = base_url + "/backend/v1"
        self._client = httpx.AsyncClient(timeout=30.0)

    async def close(self) -> None:
        await self._client.aclose()

    async def do(
        self,
        method: str,
        path: str,
        *,
        body: Any = None,
        query: dict[str, str] | None = None,
        auth_type: str = AUTH_NONE,
        auth_val: str = "",
    ) -> dict[str, Any] | None:
        headers: dict[str, str] = {}

        json_body: Any = None
        if body is not None:
            json_body = body
            headers["Content-Type"] = "application/json"
        elif method in ("POST", "PUT", "PATCH"):
            json_body = {}
            headers["Content-Type"] = "application/json"

        if auth_type == AUTH_JWT:
            headers["Authorization"] = f"Bearer {auth_val}"
        elif auth_type == AUTH_SDK_KEY:
            headers["X-SDK-Key"] = auth_val

        url = self._base + path
        params = {k: v for k, v in (query or {}).items() if v} or None

        logger.debug("http request: %s %s", method, url)

        resp = await self._client.request(method, url, json=json_body, headers=headers, params=params)
        resp_body = resp.text

        if resp.status_code >= 400:
            try:
                parsed = resp.json()
                if parsed.get("reason"):
                    raise APIError(
                        resp.status_code,
                        parsed.get("code", resp.status_code),
                        parsed["reason"],
                        parsed.get("message", ""),
                    )
            except APIError:
                raise
            except Exception:
                pass
            raise APIError(resp.status_code, resp.status_code, "UNKNOWN", resp_body)

        if resp_body:
            return resp.json()
        return None


def build_query(
    page: int, page_size: int, extras: dict[str, str | None] | None = None
) -> dict[str, str]:
    q: dict[str, str] = {}
    if page > 0:
        q["page"] = str(page)
    if page_size > 0:
        q["page_size"] = str(page_size)
    if extras:
        for k, v in extras.items():
            if v:
                q[k] = v
    return q
