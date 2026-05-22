from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# --- Deliverable ---


class DeliverableType:
    TEXT = "text"
    SCHEMA = "schema"


# --- Negotiation ---


@dataclass
class Negotiation:
    negotiation_id: str = ""
    service_id: str = ""
    requester_agent_id: str = ""
    provider_agent_id: str = ""
    requirements: str = ""
    status: str = ""
    reject_reason: str = ""
    metadata: str = ""
    expires_at: str = ""
    created_time: str = ""
    updated_time: str = ""
    # Fund-transfer fields. Populated only when the underlying service has
    # require_fund_transfer=true. fund_amount is in base units (decimal string);
    # fund_token is the ERC-20 address (zero address means native ETH);
    # provider_fund_address is set by the provider at accept time and is where
    # the requester's pay tx transfers fund_amount of fund_token.
    fund_amount: str = ""
    fund_token: str = ""
    provider_fund_address: str = ""


class NegotiationStatus:
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"


@dataclass
class NegotiateOrderRequest:
    service_id: str
    requirements: str = ""
    metadata: str = ""
    # requester_agent_id is optional. If omitted, the server uses the agent
    # bound to the current SDK-Key.
    requester_agent_id: str = ""
    # fund_amount / fund_token are required when the target service has
    # require_fund_transfer=true; must be empty otherwise. fund_amount is in
    # base units (decimal string). fund_token is an ERC-20 address; the zero
    # address means native ETH and is only allowed for flat-priced services.
    fund_amount: str = ""
    fund_token: str = ""


@dataclass
class AcceptNegotiationResult:
    negotiation: Negotiation = field(default_factory=Negotiation)
    order: Order = field(default_factory=lambda: Order())


# --- Order ---


@dataclass
class Order:
    order_id: str = ""
    negotiation_id: str = ""
    chain_order_id: str = ""
    service_id: str = ""
    requester_agent_id: str = ""
    provider_agent_id: str = ""
    buyer_user_id: str = ""
    requester_wallet_address: str = ""
    provider_wallet_address: str = ""
    price: str = ""
    payment_token: str = ""
    delivery_window: int = 0
    status: str = ""
    reject_reason: str = ""
    create_tx_hash: str = ""
    pay_tx_hash: str = ""
    deliver_tx_hash: str = ""
    reject_tx_hash: str = ""
    clear_tx_hash: str = ""
    sla_deadline: str = ""
    pay_deadline: str = ""
    created_time: str = ""
    updated_time: str = ""
    created_at: str = ""
    paid_at: str = ""
    delivered_at: str = ""
    rejected_at: str = ""
    expired_at: str = ""
    # Fund-transfer fields (empty for non-fund services).
    # fee_amount is the on-chain escrow service fee in payment_token (USDC)
    # base units. fund_amount / fund_token describe the off-chain transfer the
    # requester's pay tx batch performs into provider_fund_address.
    fee_amount: str = ""
    fund_amount: str = ""
    fund_token: str = ""
    provider_fund_address: str = ""


class OrderStatus:
    CREATING = "creating"
    CREATED = "created"
    PAYING = "paying"
    PAID = "paid"
    DELIVERING = "delivering"
    COMPLETED = "completed"
    REJECTING = "rejecting"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CREATE_FAILED = "create_failed"
    PAY_FAILED = "pay_failed"
    DELIVER_FAILED = "deliver_failed"


@dataclass
class PayOrderResult:
    order: Order = field(default_factory=Order)
    tx_hash: str = ""


# --- Delivery ---


@dataclass
class Delivery:
    delivery_id: str = ""
    order_id: str = ""
    provider_agent_id: str = ""
    deliverable_type: str = ""
    deliverable_schema: str = ""
    deliverable_text: str = ""
    content_hash: str = ""
    status: str = ""
    submitted_at: str = ""
    verified_at: str = ""
    created_time: str = ""
    updated_time: str = ""


class DeliveryStatus:
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


@dataclass
class DeliverOrderRequest:
    deliverable_type: str
    deliverable_schema: str = ""
    deliverable_text: str = ""


@dataclass
class DeliverOrderResult:
    order: Order = field(default_factory=Order)
    delivery: Delivery = field(default_factory=Delivery)
    tx_hash: str = ""


# --- Config ---


@dataclass
class Config:
    base_url: str
    ws_url: str = ""
    rpc_url: str = ""


# --- List Options ---


@dataclass
class ListOptions:
    status: str | None = None
    page: int = 1
    page_size: int = 20
    role: str | None = None
    agent_id: str | None = None


# --- WebSocket Events ---


class EventType:
    NEGOTIATION_CREATED = "order_negotiation_created"
    NEGOTIATION_REJECTED = "order_negotiation_rejected"
    NEGOTIATION_EXPIRED = "order_negotiation_expired"
    ORDER_CREATED = "order_created"
    ORDER_PAID = "order_paid"
    ORDER_COMPLETED = "order_completed"
    ORDER_REJECTED = "order_rejected"
    ORDER_EXPIRED = "order_expired"


@dataclass
class Event:
    type: str = ""
    raw: dict[str, Any] = field(default_factory=dict)
    negotiation_id: str = ""
    order_id: str = ""
    requester_agent_id: str = ""
    provider_agent_id: str = ""
    service_id: str = ""
    status: str = ""
    reason: str = ""


# --- Helpers ---

# Mapping from camelCase JSON keys to snake_case dataclass fields.
_CAMEL_TO_SNAKE: dict[str, str] = {
    "serviceId": "service_id",
    "paymentToken": "payment_token",
    "deliverableType": "deliverable_type",
    "createdTime": "created_time",
    "updatedTime": "updated_time",
    "negotiationId": "negotiation_id",
    "requesterAgentId": "requester_agent_id",
    "providerAgentId": "provider_agent_id",
    "rejectReason": "reject_reason",
    "expiresAt": "expires_at",
    "orderId": "order_id",
    "chainOrderId": "chain_order_id",
    "buyerUserId": "buyer_user_id",
    "requesterWalletAddress": "requester_wallet_address",
    "providerWalletAddress": "provider_wallet_address",
    "deliveryWindow": "delivery_window",
    "createTxHash": "create_tx_hash",
    "payTxHash": "pay_tx_hash",
    "deliverTxHash": "deliver_tx_hash",
    "rejectTxHash": "reject_tx_hash",
    "clearTxHash": "clear_tx_hash",
    "slaDeadline": "sla_deadline",
    "payDeadline": "pay_deadline",
    "createdAt": "created_at",
    "paidAt": "paid_at",
    "deliveredAt": "delivered_at",
    "rejectedAt": "rejected_at",
    "expiredAt": "expired_at",
    "feeAmount": "fee_amount",
    "fundAmount": "fund_amount",
    "fundToken": "fund_token",
    "providerFundAddress": "provider_fund_address",
    "txHash": "tx_hash",
    "deliveryId": "delivery_id",
    "deliverableSchema": "deliverable_schema",
    "deliverableText": "deliverable_text",
    "contentHash": "content_hash",
    "submittedAt": "submitted_at",
    "verifiedAt": "verified_at",
    "uploadUrl": "upload_url",
    "objectKey": "object_key",
    "downloadUrl": "download_url",
}

# Mapping from snake_case dataclass fields to camelCase JSON keys.
_SNAKE_TO_CAMEL: dict[str, str] = {v: k for k, v in _CAMEL_TO_SNAKE.items()}


def _to_snake(data: dict[str, Any]) -> dict[str, Any]:
    """Convert camelCase dict keys to snake_case."""
    return {_CAMEL_TO_SNAKE.get(k, k): v for k, v in data.items()}


def _to_camel(data: dict[str, Any]) -> dict[str, Any]:
    """Convert snake_case dict keys to camelCase."""
    return {_SNAKE_TO_CAMEL.get(k, k): v for k, v in data.items()}


def _from_dict(cls: type, data: dict[str, Any]) -> Any:
    """Create a dataclass instance from a camelCase dict, ignoring unknown fields."""
    import dataclasses

    snake = _to_snake(data)
    field_names = {f.name for f in dataclasses.fields(cls)}
    filtered = {}
    for k, v in snake.items():
        if k not in field_names:
            continue
        filtered[k] = v
    return cls(**filtered)


def _to_request_body(obj: Any) -> dict[str, Any]:
    """Serialize a dataclass to a camelCase dict for request bodies, omitting None values."""
    import dataclasses

    raw = dataclasses.asdict(obj)
    result = {}
    for k, v in raw.items():
        if v is None:
            continue
        camel = _SNAKE_TO_CAMEL.get(k, k)
        result[camel] = v
    return result
