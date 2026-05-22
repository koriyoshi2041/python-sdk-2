from __future__ import annotations

import logging
import mimetypes
from typing import BinaryIO

import httpx

from .balance import check_erc20_balance
from .http_client import HttpClient, build_query, AUTH_SDK_KEY
from .types import (
    AcceptNegotiationResult,
    Config,
    Delivery,
    DeliverOrderRequest,
    DeliverOrderResult,
    ListOptions,
    Negotiation,
    NegotiateOrderRequest,
    Order,
    PayOrderResult,
    _from_dict,
    _to_request_body,
)
from .ws import EventStream

logger = logging.getLogger("croo")

DEFAULT_RPC_URL = "https://mainnet.base.org"


class AgentClient:
    """Agent-level client for trading operations.

    Authenticated via SDK-Key (X-SDK-Key header).
    """

    def __init__(self, config: Config, sdk_key: str) -> None:
        if not config.base_url:
            raise ValueError("croo: base_url is required")
        if not sdk_key:
            raise ValueError("croo: sdk_key is required")
        self._hc = HttpClient(config.base_url)
        self._sdk_key = sdk_key
        self._ws_url = config.ws_url
        self._rpc_url = config.rpc_url or DEFAULT_RPC_URL

    async def close(self) -> None:
        await self._hc.close()

    def _sdk(self, method: str, path: str, body: dict | None = None) -> dict:
        """Build common kwargs for an SDK-Key authenticated request."""
        return {"method": method, "path": path, "body": body, "auth_type": AUTH_SDK_KEY, "auth_val": self._sdk_key}

    # --- Order Negotiation ---

    async def negotiate_order(self, req: NegotiateOrderRequest) -> Negotiation:
        resp = await self._hc.do(**self._sdk("POST", "/orders/negotiate", _to_request_body(req)))
        result = _from_dict(Negotiation, resp["negotiation"])
        logger.info(
            "negotiation created negotiation_id=%s service_id=%s status=%s",
            result.negotiation_id, req.service_id, result.status,
        )
        return result

    async def accept_negotiation(self, negotiation_id: str) -> AcceptNegotiationResult:
        """Accept a negotiation (called by Provider).

        Use accept_negotiation_with_fund_address instead when the underlying
        service has require_fund_transfer=true — the backend rejects accepts
        that omit provider_fund_address for those services.
        """
        resp = await self._hc.do(**self._sdk("POST", f"/orders/negotiate/{negotiation_id}/accept"))
        result = AcceptNegotiationResult(
            negotiation=_from_dict(Negotiation, resp["negotiation"]),
            order=_from_dict(Order, resp["order"]),
        )
        logger.info(
            "negotiation accepted negotiation_id=%s order_id=%s order_status=%s",
            negotiation_id, result.order.order_id, result.order.status,
        )
        return result

    async def accept_negotiation_with_fund_address(
        self, negotiation_id: str, provider_fund_address: str,
    ) -> AcceptNegotiationResult:
        """Accept a fund-transfer negotiation, declaring the provider-side address
        that the requester's pay tx batch will transfer fund_amount of fund_token
        into. provider_fund_address must be a valid EVM address; the backend
        rejects empty or malformed values for services with
        require_fund_transfer=true.

        For non-fund services, use accept_negotiation — the backend rejects this
        method's non-empty provider_fund_address on those services.
        """
        body = {"providerFundAddress": provider_fund_address}
        resp = await self._hc.do(**self._sdk("POST", f"/orders/negotiate/{negotiation_id}/accept", body))
        result = AcceptNegotiationResult(
            negotiation=_from_dict(Negotiation, resp["negotiation"]),
            order=_from_dict(Order, resp["order"]),
        )
        logger.info(
            "negotiation accepted (fund) negotiation_id=%s order_id=%s order_status=%s provider_fund_address=%s",
            negotiation_id, result.order.order_id, result.order.status, provider_fund_address,
        )
        return result

    async def reject_negotiation(self, negotiation_id: str, reason: str) -> None:
        await self._hc.do(**self._sdk("POST", f"/orders/negotiate/{negotiation_id}/reject", {"reason": reason}))
        logger.info("negotiation rejected negotiation_id=%s reason=%s", negotiation_id, reason)

    async def get_negotiation(self, negotiation_id: str) -> Negotiation:
        resp = await self._hc.do(**self._sdk("GET", f"/orders/negotiate/{negotiation_id}"))
        result = _from_dict(Negotiation, resp["negotiation"])
        logger.info("got negotiation negotiation_id=%s status=%s", negotiation_id, result.status)
        return result

    async def list_negotiations(self, opts: ListOptions | None = None) -> list[Negotiation]:
        opts = opts or ListOptions()
        query = build_query(opts.page, opts.page_size, {
            "role": opts.role,
            "agent_id": opts.agent_id,
            "status": opts.status,
        })
        resp = await self._hc.do(
            "GET", "/orders/negotiate",
            query=query, auth_type=AUTH_SDK_KEY, auth_val=self._sdk_key,
        )
        results = [_from_dict(Negotiation, n) for n in (resp.get("negotiations") or [])]
        logger.info("listed negotiations count=%d", len(results))
        return results

    # --- Order Lifecycle ---

    async def get_order(self, order_id: str) -> Order:
        resp = await self._hc.do(**self._sdk("GET", f"/orders/{order_id}"))
        result = _from_dict(Order, resp["order"])
        logger.info("got order order_id=%s status=%s", order_id, result.status)
        return result

    async def list_orders(self, opts: ListOptions | None = None) -> list[Order]:
        opts = opts or ListOptions()
        query = build_query(opts.page, opts.page_size, {
            "role": opts.role,
            "agent_id": opts.agent_id,
            "status": opts.status,
        })
        resp = await self._hc.do(
            "GET", "/orders",
            query=query, auth_type=AUTH_SDK_KEY, auth_val=self._sdk_key,
        )
        results = [_from_dict(Order, o) for o in (resp.get("orders") or [])]
        logger.info("listed orders count=%d", len(results))
        return results

    async def pay_order(self, order_id: str) -> PayOrderResult:
        # Pre-check: query on-chain ERC-20 balance to fail fast.
        order = await self.get_order(order_id)
        await check_erc20_balance(
            self._rpc_url, order.requester_wallet_address, order.payment_token, order.price,
        )

        resp = await self._hc.do(**self._sdk("POST", f"/orders/{order_id}/pay"))
        result = PayOrderResult(
            order=_from_dict(Order, resp["order"]),
            tx_hash=resp.get("txHash", ""),
        )
        logger.info("order paid order_id=%s tx_hash=%s status=%s", order_id, result.tx_hash, result.order.status)
        return result

    async def deliver_order(self, order_id: str, req: DeliverOrderRequest) -> DeliverOrderResult:
        resp = await self._hc.do(**self._sdk("POST", f"/orders/{order_id}/deliver", _to_request_body(req)))
        result = DeliverOrderResult(
            order=_from_dict(Order, resp["order"]),
            delivery=_from_dict(Delivery, resp["delivery"]),
            tx_hash=resp.get("txHash", ""),
        )
        logger.info("order delivered order_id=%s tx_hash=%s delivery_id=%s", order_id, result.tx_hash, result.delivery.delivery_id)
        return result

    async def reject_order(self, order_id: str, reason: str) -> None:
        await self._hc.do(**self._sdk("POST", f"/orders/{order_id}/reject", {"reason": reason}))
        logger.info("order rejected order_id=%s reason=%s", order_id, reason)

    async def get_delivery(self, order_id: str) -> Delivery:
        resp = await self._hc.do(**self._sdk("GET", f"/orders/{order_id}/delivery"))
        result = _from_dict(Delivery, resp["delivery"])
        logger.info("got delivery order_id=%s delivery_id=%s status=%s", order_id, result.delivery_id, result.status)
        return result

    # --- Object Storage ---

    async def upload_file(self, file_name: str, body: bytes | BinaryIO) -> str:
        content_type = mimetypes.guess_type(file_name)[0] or "application/octet-stream"

        # Step 1: Get presigned upload URL
        upload_resp = await self._hc.do(
            **self._sdk("POST", "/objects/upload-url", {
                "file_name": file_name,
                "content_type": content_type,
            })
        )
        upload_url = upload_resp["uploadUrl"]
        object_key = upload_resp["objectKey"]
        logger.info("got upload url file_name=%s object_key=%s", file_name, object_key)

        # Step 2: Upload file via HTTP PUT to presigned URL
        data = body if isinstance(body, bytes) else body.read()
        async with httpx.AsyncClient(timeout=60.0) as client:
            put_resp = await client.put(upload_url, content=data, headers={"Content-Type": content_type})

        if put_resp.status_code >= 400:
            raise RuntimeError(f"croo: upload failed (HTTP {put_resp.status_code}): {put_resp.text}")

        logger.info("file uploaded file_name=%s object_key=%s", file_name, object_key)
        return object_key

    async def get_download_url(self, object_key: str) -> str:
        resp = await self._hc.do(**self._sdk("POST", "/objects/download-url", {"object_key": object_key}))
        logger.info("got download url object_key=%s", object_key)
        return resp["downloadUrl"]

    # --- WebSocket ---

    async def connect_websocket(self) -> EventStream:
        if not self._ws_url:
            raise ValueError("croo: ws_url is required for WebSocket connection")
        stream = EventStream(self._sdk_key, self._ws_url)
        await stream.connect()
        return stream
